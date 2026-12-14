// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Shared device helpers for the TQ paged decode kernels.
//
// This header is `#include`d by:
//   - `_turbo_attn_decode.cu` (single-token + MTP split-K,
//     FullAttn + SWA, OutputPolicy ∈ {SingleToken, MTP<M>}).
//
// MTP is an OutputPolicy_MTP<M> instantiation of the unified kernel, not
// a separate translation unit.
//
// Factoring prevents drift — a bug fix here lands in every variant.
// Every helper below is `__device__ __forceinline__` so the compiler
// always inlines at the call site; there is no function-call overhead.
//
// The callers must define, before `#include "_turbo_attn_decode_core.cuh"`:
//   BDX        (warp size, 32)
//   BDY        (Q heads per KV head)
//   BLOCK_SIZE (BDX * BDY * BDZ)
//   VEC_SIZE   (head_dim / BDX)
//   TILE_TOKENS
//   (bit widths are template parameters — no macro required)
//
// The codec decode stages K/V in smem as fp16 in the default build
// (TQ_SMEM_HALF=1) and as float (2x footprint) when TQ_SMEM_HALF=0; dequant
// math is fp32 either way. Bypass loaders stage their source's own 16-bit
// type.

#pragma once

#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>
#include <cmath>
#include <cfloat>
#include <type_traits>

// ────────────────────────────────────────────────────────────────────
// Generic TQ unpack — single canonical implementation lives in
// ``cuda/include/tkv/tq_unpack.cuh::tkv::tq_unpack<BW>``. Re-exported
// here as an unqualified name so the existing decode-side call sites
// (``tq_unpack<BW>(packed, dim)``) keep working untouched. Using a
// single implementation (rather than an inline copy) means a fix in
// one path can't silently miss the other.
// ────────────────────────────────────────────────────────────────────
#include "cuda/include/tkv/tq_unpack.cuh"
#include "_turbo_attn_score_mod.cuh"
using tkv::tq_unpack;

// ────────────────────────────────────────────────────────────────────
// The kernel's 16-bit I/O element type.
//
// Every decode kernel below carries its arithmetic in fp32 registers and
// touches a 16-bit type only where it reads Q / the raw KV slab and where
// it writes O. bf16 and fp16 differ there in ONE thing — the convert
// instruction — so the element type is a compile-time choice rather than
// a property of the kernel, and `TQ_IO_FP16` is that choice. Leaving it 0
// resolves every use below to `__nv_bfloat16` textually, which is what
// makes the bf16 arm the same program it was before this axis existed.
//
// It matters because a paged slab is bytes: it carries no dtype tag, and
// the two types are the same width, so a kernel that assumed one while the
// engine stored the other would reinterpret rather than convert and return
// plausible wrong numbers. The Loader's `SmemDtype`, the Q pointer and the
// O pointer are therefore all named off this alias, and the host wrappers
// check the tensors they are handed against it.
// ────────────────────────────────────────────────────────────────────
#ifndef TQ_IO_FP16
#define TQ_IO_FP16 0
#endif
#if TQ_IO_FP16
using TqIoDtype = __half;
#else
using TqIoDtype = __nv_bfloat16;
#endif

// Convert-only traits, so a helper templated on the element type does not
// have to branch on it. Nothing else differs between the two.
template <typename T> struct TqElemTraits;
template <> struct TqElemTraits<__nv_bfloat16> {
    __device__ __forceinline__ static float to_float(__nv_bfloat16 x) { return __bfloat162float(x); }
    __device__ __forceinline__ static __nv_bfloat16 from_float(float x) { return __float2bfloat16(x); }
};
template <> struct TqElemTraits<__half> {
    __device__ __forceinline__ static float to_float(__half x) { return __half2float(x); }
    __device__ __forceinline__ static __half from_float(float x) { return __float2half(x); }
};
template <typename T>
__device__ __forceinline__ float tq_elem2float(T x) { return TqElemTraits<T>::to_float(x); }
template <typename T>
__device__ __forceinline__ T tq_float2elem(float x) { return TqElemTraits<T>::from_float(x); }

// Per-side group-2 VQ compile flags. VQ_MODE_K / VQ_MODE_V independently
// select that side's 4**BW-entry VQ table (vs the scalar Lloyd table) for the K
// and V dequant. Default 0 (scalar) so translation units that don't set them
// (MTP, SWA when not VQ) compile unchanged. An ASYMMETRIC config sets exactly
// one of them, or both at DIFFERENT widths.
#ifndef VQ_MODE_K
#define VQ_MODE_K 0
#endif
#ifndef VQ_MODE_V
#define VQ_MODE_V 0
#endif

// ────────────────────────────────────────────────────────────────────
// vq2 pair index for group ``g`` out of a packed slice.
//
// A vq2 pair index is the 2*BW-bit field at bit offset ``g * 2 * BW`` —
// i.e. the two adjacent BW-bit scalar fields at elements 2g and 2g+1,
// low element first. That equivalence is what keeps a vq2 slot exactly
// ``packed_dim(BW, head_dim)`` bytes wide (see tkv.core's vq2 index-layout
// contract), so nothing about the slot geometry depends on the codebook
// size.
//
// Three arms, by how the 2*BW-bit field sits relative to a byte:
//
//   BW == 4 — the whole-byte case ``packed[g]``. Its own arm because it is
//     the production rung and lowers to a single LDG.E.U8.
//   BW == 2 — a nibble, two pairs per byte, so also a single byte load.
//   BW == 3 — a 6-bit field straddling a byte boundary. Assembled from
//     EXACTLY the two bytes it touches rather than from one wide container
//     load: ``packed`` is not always a cache slot — the prefetch path
//     passes a register-staged container sized to a lane's payload, where a
//     wide load would read past the array. Per-byte assembly is in bounds
//     for every buffer a vq2 pair index is read out of.
// ────────────────────────────────────────────────────────────────────
template <int BW>
__device__ __forceinline__ uint32_t tq_vq_pair_index(const uint8_t* packed, int g)
{
    static_assert(BW >= 2 && BW <= 4, "vq2 pair index must fit one byte");
    if constexpr (BW == 4) {
        return (uint32_t)packed[g];
    } else if constexpr (BW == 2) {
        return ((uint32_t)packed[g >> 1] >> ((g & 1) * 4)) & 0xFu;
    } else {
        constexpr uint32_t PAIR_MASK = (1u << (2 * BW)) - 1u;
        const int bit_start = g * 2 * BW;
        const uint8_t* p = packed + (bit_start >> 3);
        uint32_t w = (uint32_t)p[0] | ((uint32_t)p[1] << 8);
        return (w >> (bit_start & 7)) & PAIR_MASK;
    }
}

// ────────────────────────────────────────────────────────────────────
// Aligned wide load out of the packed bitstream.
//
// ``__builtin_memcpy`` from a ``const uint8_t*`` carries alignment 1, so
// ptxas lowers an N-byte copy to N × ``LDG.E.U8`` — each byte pulling
// its own 32 B sector. Naming the container type emits one
// ``LDG.E.{16,32,64,128}``. Legal only where the byte offset is a
// multiple of ``sizeof(T)``: true for every BW ∈ {2,4,8} because a
// lane's slice starts at ``tx*VEC*BW/8`` and that stride EQUALS the
// container width. BW ∈ {3,5,6,7} pack a lane's slice narrower than its
// container, so those offsets are arbitrary and must keep the copy.
//
// The row base is container-aligned by the slot-layout contract, which
// ``require_codec_load_alignment`` (tkv/kernels/_turbo_attn_decode_common.py)
// checks host-side before launch.
// ────────────────────────────────────────────────────────────────────
template <typename T>
__device__ __forceinline__ T tq_ld_aligned(const uint8_t* p)
{
    return *reinterpret_cast<const T*>(p);
}

// ────────────────────────────────────────────────────────────────────
// Unified vectorised unpack — one templated entry point covering every
// supported bit width K ∈ {2..8}.
//
// Internal dispatch (compile-time, `if constexpr`):
//   - BW == 4   : 2-elements-per-byte byte-aligned. PRODUCTION HOT PATH.
//   - BW == 2   : 4-elements-per-byte byte-aligned.
//   - BW == 8   : 1-byte-per-element, no shift/mask.
//   - else      : generic sub-byte for K ∈ {3,5,6,7} — single wide
//                 ``__builtin_memcpy`` LDG + VEC compile-time-constant
//                 shift+mask dequants.
//
// One template covers all widths so there is no per-width helper to
// drift out of sync; the same single call is used inside
// `tq_load_tq_to_smem_vec`.
//
// Per-K shape:
//   BW==2 : 4 elements/byte, byte-aligned packing.
//   BW==4 : 2 elements/byte, byte-aligned packing.
//   BW==8 : 1 byte/element, no shift/mask, naturally VEC-byte aligned.
//   BW∈{3,5,6,7} : sub-byte, LSB-first per element ``e`` at bits
//                  [e*BW, e*BW+BW). ``__builtin_memcpy`` container load
//                  + VEC compile-time-const shift+mask dequants. memcpy
//                  is required because the per-thread byte offset can
//                  land 1-byte-unaligned for odd K — a typed
//                  ``*(uint64_t*)p`` would fault with
//                  cudaErrorMisalignedAddress. It does NOT lower to a
//                  single LDG.E: ptxas emits one LDG.E.U8 per byte,
//                  which is the price of serving an arbitrary offset.
//
// OOB safety (all K): the slot layout (see fused_cs_layout) packs
// [K_packed | K_meta | V_packed | V_meta] contiguously per (token).
// A wide load that runs 1-3 bytes past the last (kv_head)'s PKD-byte
// K-packed region lands inside the next head's bytes or K_meta
// padding — STILL inside the slot allocation. Verified by
// tests/test_cuda_compress_canonical_bitstream.py:289-295.
// ────────────────────────────────────────────────────────────────────
template <int BW, int VEC, bool VQ = false>
__device__ __forceinline__ void tq_unpack_vec(
    float (&out)[VEC], const uint8_t* packed, int dim_start,
    const float* centroids, float norm)
{
    static_assert(BW >= 2 && BW <= 8, "tq_unpack_vec covers K ∈ {2..8}");
    // VEC ∈ {2,4,8,16} only — every branch below is keyed to one of
    // these; anything else falls through to the VEC==16 arm and reads
    // 16 bytes for a smaller group (a silent over-read). The Python
    // launchers (resolve_vec_size in _turbo_attn_decode_common.py) gate this at
    // dispatch; this compile-time assert is the kernel-side backstop.
    static_assert(VEC == 2 || VEC == 4 || VEC == 8 || VEC == 16,
                  "tq_unpack_vec only supports VEC in {2,4,8,16}");

    if constexpr (VQ && BW != 4) {
        // Generic vq2 dequant. One uint32 container load per pair (see
        // tq_vq_pair_index) rather than the BW==4 arm's one wide load per
        // group — the field straddles bytes at these widths, so there is no
        // single container covering a whole group at every alignment.
        static_assert(VEC % 2 == 0, "VQ2 dequant needs an even VEC (pairs)");
        const __half2* cent2 = reinterpret_cast<const __half2*>(centroids);
        #pragma unroll
        for (int i = 0; i < VEC / 2; ++i) {
            float2 c = __half22float2(
                cent2[tq_vq_pair_index<BW>(packed, dim_start / 2 + i)]);
            out[2 * i]     = c.x * norm;
            out[2 * i + 1] = c.y * norm;
        }
        return;
    }

    if constexpr (VQ && BW == 4) {
        static_assert(VEC % 2 == 0, "VQ2 dequant needs an even VEC (pairs)");
        const uint8_t* p = packed + dim_start / 2;
        // Lookup-fusion: the group's two centroid components are one
        // SMEM entry, so the codebook lookup for a channel PAIR is a
        // single fetch rather than two independent scalar loads.
        //
        // The entry is a __half2 (4 B), not a float2 (8 B), and the
        // width is what makes the lookup cheap rather than merely
        // short. A vq2 pair index is DATA, so 32 lanes hit 32
        // unrelated table entries; a 4-byte entry is exactly one SMEM
        // bank word, so a whole-warp lookup can spread over all 32
        // banks, while an 8-byte-aligned entry can only begin at 16 of
        // them, halving the bins those 32 addresses fall into and
        // serialising the LDS. The scalar arm has no such cost at any
        // width because its (1<<BW)-entry fp32 table already holds one
        // word per bank.
        //
        // Codebook values round to fp16 on the way into SMEM. The
        // centroids describe an L2-normalised vector, so fp16's
        // 11-bit-mantissa relative step sits far below the codec's own
        // quantisation step, and both scale with `norm` so the ratio
        // is scale-free. The norm multiply still happens once per
        // component, in fp32, after the lookup. Both dequant arms are
        // driven over real vq2 cache bytes by
        // tests/test_decode_vq2_scalar_fallback_parity.py.
        const __half2* cent2 = reinterpret_cast<const __half2*>(centroids);
        #pragma unroll
        for (int i = 0; i < VEC / 2; ++i) {
            uint32_t idx = (uint32_t)p[i];
            float2 c = __half22float2(cent2[idx]);
            out[2 * i]     = c.x * norm;
            out[2 * i + 1] = c.y * norm;
        }
        return;
    }

    if constexpr (BW == 4) {
        // ── PRODUCTION HOT PATH. Every served K=4 decode runs this
        // arm, so an edit here is an edit to every shape at once:
        // re-gate on the end-to-end decode benchmarks and a SASS diff
        // before changing it. See header banner above.
        const uint8_t* p = packed + dim_start / 2;
        if constexpr (VEC == 2) {
            // Single packed byte = two 4-bit nibbles. Matches tq_unpack<4>:
            // low nibble = even dim (out[0]), high nibble = odd dim (out[1]).
            uint8_t b = *p;
            out[0] = centroids[b & 0xF] * norm;
            out[1] = centroids[(b >> 4) & 0xF] * norm;
        } else if constexpr (VEC == 4) {
            uint32_t w = (uint32_t)(*reinterpret_cast<const uint16_t*>(p));
            #pragma unroll
            for (int i = 0; i < 4; ++i)
                out[i] = centroids[(w >> (i * 4)) & 0xF] * norm;
        } else if constexpr (VEC == 8) {
            uint32_t w = *reinterpret_cast<const uint32_t*>(p);
            #pragma unroll
            for (int i = 0; i < 8; ++i)
                out[i] = centroids[(w >> (i * 4)) & 0xF] * norm;
        } else {
            uint32_t w0 = *reinterpret_cast<const uint32_t*>(p);
            uint32_t w1 = *reinterpret_cast<const uint32_t*>(p + 4);
            #pragma unroll
            for (int i = 0; i < 8; ++i)
                out[i]     = centroids[(w0 >> (i * 4)) & 0xF] * norm;
            #pragma unroll
            for (int i = 0; i < 8; ++i)
                out[8 + i] = centroids[(w1 >> (i * 4)) & 0xF] * norm;
        }
    } else if constexpr (BW == 2) {
        constexpr uint32_t MASK = 0x3u;
        if constexpr (VEC == 2) {
            // Two 2-bit fields in either the low half or high half of
            // one byte. head_dim=64 → dim_start ∈ {0, 2, 4, ...}; the
            // offset dim_start/4 picks the byte and the in-byte shift
            // is (dim_start & 3) * 2 ∈ {0, 4}.
            const uint8_t* p = packed + (dim_start >> 2);
            uint32_t b = (uint32_t)(*p);
            uint32_t sh = (uint32_t)((dim_start & 3) * 2);
            b >>= sh;
            out[0] = centroids[b & MASK] * norm;
            out[1] = centroids[(b >> 2) & MASK] * norm;
        } else if constexpr (VEC == 4) {
            // Exactly one packed byte = four 2-bit indices.
            const uint8_t* p = packed + (dim_start >> 2);
            uint32_t b = (uint32_t)(*p);
            #pragma unroll
            for (int i = 0; i < 4; ++i)
                out[i] = centroids[(b >> (i * 2)) & MASK] * norm;
        } else if constexpr (VEC == 8) {
            // Two packed bytes = 8 indices. uint16 load promoted to uint32.
            const uint8_t* p = packed + (dim_start >> 2);
            uint32_t w = (uint32_t)tq_ld_aligned<uint16_t>(p);
            #pragma unroll
            for (int i = 0; i < 8; ++i)
                out[i] = centroids[(w >> (i * 2)) & MASK] * norm;
        } else {
            // VEC == 16 → 4 packed bytes = 16 indices. uint32 load.
            const uint8_t* p = packed + (dim_start >> 2);
            uint32_t w = tq_ld_aligned<uint32_t>(p);
            #pragma unroll
            for (int i = 0; i < 16; ++i)
                out[i] = centroids[(w >> (i * 2)) & MASK] * norm;
        }
    } else if constexpr (BW == 8) {
        const uint8_t* p = packed + dim_start;
        if constexpr (VEC == 2) {
            uint16_t w16 = tq_ld_aligned<uint16_t>(p);
            out[0] = centroids[w16 & 0xFFu] * norm;
            out[1] = centroids[(w16 >> 8) & 0xFFu] * norm;
        } else if constexpr (VEC == 4) {
            uint32_t w = tq_ld_aligned<uint32_t>(p);
            #pragma unroll
            for (int i = 0; i < 4; ++i)
                out[i] = centroids[(w >> (i * 8)) & 0xFFu] * norm;
        } else if constexpr (VEC == 8) {
            uint64_t w = tq_ld_aligned<uint64_t>(p);
            #pragma unroll
            for (int i = 0; i < 8; ++i)
                out[i] = centroids[(uint32_t)((w >> (i * 8)) & 0xFFu)] * norm;
        } else {
            // VEC == 16 → 16 bytes = 2× uint64.
            uint64_t w0 = tq_ld_aligned<uint64_t>(p);
            uint64_t w1 = tq_ld_aligned<uint64_t>(p + 8);
            #pragma unroll
            for (int i = 0; i < 8; ++i)
                out[i]     = centroids[(uint32_t)((w0 >> (i * 8)) & 0xFFu)] * norm;
            #pragma unroll
            for (int i = 0; i < 8; ++i)
                out[8 + i] = centroids[(uint32_t)((w1 >> (i * 8)) & 0xFFu)] * norm;
        }
    } else {
        // Generic sub-byte for K ∈ {3,5,6,7}.
        static_assert(BW == 3 || BW == 5 || BW == 6 || BW == 7,
                      "tq_unpack_vec generic arm is K ∈ {3,5,6,7}-only");
        constexpr uint32_t MASK = (1u << BW) - 1u;
        const int bit_start = dim_start * BW;
        const int byte_off  = bit_start >> 3;
        const int head_sh   = bit_start & 7;
        const uint8_t* p = packed + byte_off;

        if constexpr (VEC == 2) {
            // K=3 fits in 8 bits worst-case; K=5/6 in 16; K=7 in 20 → u32.
            // Promoting K=3 to a uint16 load is a 2-byte read which is
            // still safe by the slot-padding OOB argument above.
            if constexpr (BW == 7) {
                uint32_t w;
                __builtin_memcpy(&w, p, sizeof(w));
                w >>= head_sh;
                out[0] = centroids[w & MASK] * norm;
                out[1] = centroids[(w >> BW) & MASK] * norm;
            } else {
                uint16_t w16;
                __builtin_memcpy(&w16, p, sizeof(w16));
                uint32_t w = (uint32_t)w16 >> head_sh;
                out[0] = centroids[w & MASK] * norm;
                out[1] = centroids[(w >> BW) & MASK] * norm;
            }
        } else if constexpr (VEC == 4) {
            // K=3 fits in a uint16 (16 bits after head shift); K=5/6/7
            // need uint32 (24/24/32 bits).
            if constexpr (BW == 3) {
                uint16_t w16;
                __builtin_memcpy(&w16, p, sizeof(w16));
                uint32_t w = (uint32_t)w16 >> head_sh;
                #pragma unroll
                for (int i = 0; i < 4; ++i)
                    out[i] = centroids[(w >> (i * BW)) & MASK] * norm;
            } else {
                uint32_t w;
                __builtin_memcpy(&w, p, sizeof(w));
                w >>= head_sh;
                #pragma unroll
                for (int i = 0; i < 4; ++i)
                    out[i] = centroids[(w >> (i * BW)) & MASK] * norm;
            }
        } else if constexpr (VEC == 8) {
            // head_sh == 0 (VEC*BW is multiple of 8 for K∈{3,5,6,7}).
            // K=3 → 24 bits → uint32 fits; K=5 → 40, K=6 → 48, K=7 → 56
            // → uint64. Reading uint64 unconditionally for K=3 still fits
            // the 8-byte container (head_sh=0 by alignment) and the slot
            // padding absorbs the trailing 5 bytes that aren't payload.
            if constexpr (BW == 3) {
                uint32_t w;
                __builtin_memcpy(&w, p, sizeof(w));
                #pragma unroll
                for (int i = 0; i < 8; ++i)
                    out[i] = centroids[(w >> (i * BW)) & MASK] * norm;
            } else {
                uint64_t w;
                __builtin_memcpy(&w, p, sizeof(w));
                #pragma unroll
                for (int i = 0; i < 8; ++i)
                    out[i] = centroids[(uint32_t)((w >> (i * BW)) & MASK)] * norm;
            }
        } else {
            // VEC == 16 → ≤112 bits → 2× uint64. Split at element 8.
            // head_sh == 0 (VEC*BW is multiple of 8 for K∈{3,5,6,7}).
            // K=3 → 48 bits total → fits in a single uint64, but we keep
            // the two-load shape for uniformity with K=5/6/7. The HI_BYTE
            // calculation lands at byte 3 for K=3 (8*3/8); the second
            // uint64 then covers elements 8..15 starting at the right bit.
            constexpr int LO_BITS = 8 * BW;
            constexpr int HI_BYTE = LO_BITS / 8;
            uint64_t w0, w1;
            __builtin_memcpy(&w0, p, sizeof(w0));
            __builtin_memcpy(&w1, p + HI_BYTE, sizeof(w1));
            #pragma unroll
            for (int i = 0; i < 8; ++i)
                out[i]     = centroids[(uint32_t)((w0 >> (i * BW)) & MASK)] * norm;
            #pragma unroll
            for (int i = 0; i < 8; ++i)
                out[8 + i] = centroids[(uint32_t)((w1 >> (i * BW)) & MASK)] * norm;
        }
    }
}

// ────────────────────────────────────────────────────────────────────
// Scalar unpack of one lane's VEC channels: one field read per channel,
// no wide container load. Two callers need it — the runtime
// TKV_VEC_DEQUANT=0 fallback, and the byte-wise Loader arms whose slice
// starts at an arbitrary byte of the slot — and they must agree
// bit-for-bit with tq_unpack_vec above on the same bytes, which is what
// keeps one implementation rather than one per caller.
//
// A vq2 side reads one 2*BW-bit field per channel PAIR indexing the flat
// (4**BW, 2) codebook, not one BW-bit field per channel — it extracts and
// interprets exactly like the VQ arms of tq_unpack_vec. Keyed on the
// side's own VQ flag, never on BW: under an asymmetric config the scalar
// side may share the VQ side's width.
// ────────────────────────────────────────────────────────────────────
template <int BW, int VEC, bool VQ = false>
__device__ __forceinline__ void tq_unpack_scalar_vec(
    float (&out)[VEC], const uint8_t* packed, int dim_start,
    const float* centroids, float norm)
{
    if constexpr (VQ) {
        const __half2* cent2 = reinterpret_cast<const __half2*>(centroids);
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            int d = dim_start + i;
            float2 c = __half22float2(cent2[tq_vq_pair_index<BW>(packed, d >> 1)]);
            out[i] = ((d & 1) ? c.y : c.x) * norm;
        }
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            int d = dim_start + i;
            int idx = tq_unpack<BW>(packed, d);
            out[i] = centroids[idx] * norm;
        }
    }
}

// Cooperative smem tile load — dequants VEC_SIZE contiguous floats into
// smem for one token. Each lane reads contiguous packed bytes from
// global (coalesced), dequants them, then emits a single vector STS
// (float4 / float2 / STS.64) to hit bank-row boundary alignment.
//
// SmemT = float or __half (TQ_SMEM_HALF=1). The fp16 tile halves SMEM
// footprint AND traffic and makes the per-lane transaction 16 B at
// VEC=8, so each 8-lane STS/LDS phase covers exactly 128 B and hits
// every bank once; the fp32 tile at VEC=8 is 32 B/lane, which spreads
// one phase over two wavefronts. Dequant math stays fp32; only the
// staged tile rounds through fp16, whose 11-bit mantissa sits below
// the codec's own quantisation step.
template <int BW, int VEC, bool VQ = false, typename SmemT>
__device__ __forceinline__ void tq_load_tq_to_smem_vec(
    SmemT* dst, const uint8_t* packed, float norm,
    const float* centroids, int dim_start, bool valid, int padded_dim,
    bool vec_dequant)
{
    if (!valid) {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            if constexpr (std::is_same_v<SmemT, float>) dst[i] = 0.0f;
            else dst[i] = __float2half(0.0f);
        }
        return;
    }
    float local[VEC];
    // Runtime flag (TKV_VEC_DEQUANT, threaded via LoaderTensors): when
    // false, every K falls back to the scalar tq_unpack<BW> path
    // uniformly. The branch is per-warp + nearly-constant per kernel
    // launch so the predictor locks immediately; cost is one register
    // and one compare per per-tile iter. Kept as a single switch (not
    // 7 per-width switches) per project deployment-safety design.
    if (vec_dequant) {
        // Unified vec dispatch: tq_unpack_vec<BW, VEC, VQ> selects the
        // per-K branch (and VQ-vs-scalar codebook) at compile time.
        tq_unpack_vec<BW, VEC, VQ>(local, packed, dim_start, centroids, norm);
    } else {
        // Scalar uniform fallback (TKV_VEC_DEQUANT=0). Same path for
        // every K — production deployment safety net per the project's
        // ON/OFF rollback design.
        tq_unpack_scalar_vec<BW, VEC, VQ>(local, packed, dim_start,
                                          centroids, norm);
    }
    // Vectorized store — force STS.128/STS.64.
    if constexpr (std::is_same_v<SmemT, float>) {
        if constexpr (VEC == 2) {
            *reinterpret_cast<float2*>(dst) =
                *reinterpret_cast<const float2*>(local);
        } else if constexpr (VEC == 4) {
            *reinterpret_cast<float4*>(dst) =
                *reinterpret_cast<const float4*>(local);
        } else if constexpr (VEC == 8) {
            *reinterpret_cast<float4*>(dst + 0) =
                *reinterpret_cast<const float4*>(local + 0);
            *reinterpret_cast<float4*>(dst + 4) =
                *reinterpret_cast<const float4*>(local + 4);
        } else {
            #pragma unroll
            for (int i = 0; i < VEC; ++i) dst[i] = local[i];
        }
    } else {
        // fp16 tile: convert once in registers, emit ONE 16 B STS at
        // VEC=8 (8 halfs) / one 8 B STS at VEC=4.
        __half local_h[VEC];
        #pragma unroll
        for (int i = 0; i < VEC; ++i) local_h[i] = __float2half(local[i]);
        if constexpr (VEC == 8) {
            *reinterpret_cast<uint4*>(dst) =
                *reinterpret_cast<const uint4*>(local_h);
        } else if constexpr (VEC == 4) {
            *reinterpret_cast<uint2*>(dst) =
                *reinterpret_cast<const uint2*>(local_h);
        } else if constexpr (VEC == 2) {
            *reinterpret_cast<uint32_t*>(dst) =
                *reinterpret_cast<const uint32_t*>(local_h);
        } else {
            #pragma unroll
            for (int i = 0; i < VEC; ++i) dst[i] = local_h[i];
        }
    }
}

// Vectorised SMEM store of one lane's VEC dequantised values —
// the store tail of tq_load_tq_to_smem_vec, extracted so the raw-
// prefetch path (TQ_PREFETCH) can dequant from register-staged bytes
// and reuse the identical STS pattern.
template <int VEC, typename SmemT>
__device__ __forceinline__ void tq_store_smem_vec(
    SmemT* dst, const float (&local)[VEC])
{
    if constexpr (std::is_same_v<SmemT, float>) {
        if constexpr (VEC == 2) {
            *reinterpret_cast<float2*>(dst) =
                *reinterpret_cast<const float2*>(local);
        } else if constexpr (VEC == 4) {
            *reinterpret_cast<float4*>(dst) =
                *reinterpret_cast<const float4*>(local);
        } else if constexpr (VEC == 8) {
            *reinterpret_cast<float4*>(dst + 0) =
                *reinterpret_cast<const float4*>(local + 0);
            *reinterpret_cast<float4*>(dst + 4) =
                *reinterpret_cast<const float4*>(local + 4);
        } else {
            #pragma unroll
            for (int i = 0; i < VEC; ++i) dst[i] = local[i];
        }
    } else {
        __half local_h[VEC];
        #pragma unroll
        for (int i = 0; i < VEC; ++i) local_h[i] = __float2half(local[i]);
        if constexpr (VEC == 8) {
            *reinterpret_cast<uint4*>(dst) =
                *reinterpret_cast<const uint4*>(local_h);
        } else if constexpr (VEC == 4) {
            *reinterpret_cast<uint2*>(dst) =
                *reinterpret_cast<const uint2*>(local_h);
        } else if constexpr (VEC == 2) {
            *reinterpret_cast<uint32_t*>(dst) =
                *reinterpret_cast<const uint32_t*>(local_h);
        } else {
            #pragma unroll
            for (int i = 0; i < VEC; ++i) dst[i] = __float2half(local[i]);
        }
    }
}

// Per-lane raw-container byte width for the register-prefetch path —
// matches the read width tq_unpack_vec issues at dim_start == 0 so the
// unpack of a register-staged container never reads past it.
template <int BW, int VEC>
__device__ __host__ constexpr int tq_raw_cont_bytes()
{
    if (BW == 2) return (VEC >= 4) ? VEC / 4 : 1;
    if (BW == 4) return (VEC >= 2) ? VEC / 2 : 1;
    if (BW == 8) return VEC;
    // sub-byte {3,5,6,7} — mirror tq_unpack_vec's container choices.
    if (VEC == 2) return (BW == 7) ? 4 : 2;
    if (VEC == 4) return (BW == 3) ? 2 : 4;
    if (VEC == 8) return (BW == 3) ? 4 : 8;
    return 16;  // VEC == 16 — not used by the prefetch path (NSMEM domain)
}

// Is a lane's raw container naturally aligned to its own width?
//
// A lane's slice starts at byte ``(tx * VEC * BW) / 8`` of the row. For
// the byte-aligned widths that stride is EXACTLY tq_raw_cont_bytes, so
// every lane's container is container-aligned relative to the row base
// (BW==2 → VEC/4, BW==4 → VEC/2, BW==8 → VEC; all equal VEC*BW/8). The
// sub-byte widths {3,5,6,7} read a container WIDER than their slice
// stride (e.g. BW=3,VEC=8 → stride 3, container 4), so a lane can start
// at any byte and only an unaligned copy is valid there.
//
// The row base itself is container-aligned by the slot-layout contract,
// which ``_alignment_floor`` / ``require_codec_load_alignment``
// (tkv/kernels/_turbo_attn_decode_common.py) enforce host-side before launch. The
// same contract already backs tq_unpack_vec's typed loads.
template <int BW, int VEC>
__device__ __host__ constexpr bool tq_raw_cont_aligned()
{
    return BW == 2 || BW == 4 || BW == 8;
}

// Copy one lane's raw container from global into a register-staged byte
// array with a single typed load. Only call when
// tq_raw_cont_aligned<BW,VEC>() — see tq_ld_aligned for why.
//
// STREAM loads with the evict-first cache policy (ld.global.cs): a decode
// step reads each cache byte once, and letting the cache stream evict ahead
// of the split partials keeps those in L2 for the reduce that follows.
template <int C, bool STREAM = false>
__device__ __forceinline__ void tq_load_raw_cont(
    uint8_t* __restrict__ dst, const uint8_t* __restrict__ src)
{
    static_assert(C == 1 || C == 2 || C == 4 || C == 8 || C == 16,
                  "raw container must be 1/2/4/8/16 bytes");
    if constexpr (STREAM && C == 1) {
        *dst = (uint8_t)__ldcs(reinterpret_cast<const unsigned char*>(src));
    } else if constexpr (STREAM && C == 2) {
        *reinterpret_cast<uint16_t*>(dst) = __ldcs(reinterpret_cast<const unsigned short*>(src));
    } else if constexpr (STREAM && C == 4) {
        *reinterpret_cast<uint32_t*>(dst) = __ldcs(reinterpret_cast<const unsigned int*>(src));
    } else if constexpr (STREAM && C == 8) {
        *reinterpret_cast<uint2*>(dst) = __ldcs(reinterpret_cast<const uint2*>(src));
    } else if constexpr (STREAM) {
        *reinterpret_cast<uint4*>(dst) = __ldcs(reinterpret_cast<const uint4*>(src));
    } else if constexpr (C == 1) {
        *dst = *src;
    } else if constexpr (C == 2) {
        *reinterpret_cast<uint16_t*>(dst) = tq_ld_aligned<uint16_t>(src);
    } else if constexpr (C == 4) {
        *reinterpret_cast<uint32_t*>(dst) = tq_ld_aligned<uint32_t>(src);
    } else if constexpr (C == 8) {
        *reinterpret_cast<uint2*>(dst) = tq_ld_aligned<uint2>(src);
    } else {
        *reinterpret_cast<uint4*>(dst) = tq_ld_aligned<uint4>(src);
    }
}

// Page-table walk for one token.
//
// ``page_size`` is a runtime kernel argument, so ``/`` and ``%`` lower to a
// full signed-division sequence sitting in the dependency chain ahead of the
// ``page_indices`` load. For a power of two a shift and a mask are exactly
// equivalent for non-negative operands, and ``__ffs`` is loop-invariant so it
// hoists out of the token loop.
//
// Both classes are real and supported. arbi-serve pages at a power of two;
// vLLM sizes the attention page to match the mamba page on hybrid models
// (544 on Qwen3.5-0.8B), which is not one. The selector is CTA-uniform and
// loop-invariant — every thread in the launch takes the same arm.
__device__ __forceinline__ void tq_compute_page_entry(
    int global_token, int p_start, int page_size,
    const int32_t* __restrict__ page_indices,
    int& pidx, int& entry)
{
    const unsigned ps = static_cast<unsigned>(page_size);
    const unsigned tok = static_cast<unsigned>(global_token);
    int quot;
    if ((ps & (ps - 1u)) == 0u) {
        quot = static_cast<int>(tok >> (__ffs(page_size) - 1));
        entry = static_cast<int>(tok & (ps - 1u));
    } else {
        quot = global_token / page_size;
        entry = global_token % page_size;
    }
    pidx = page_indices[p_start + quot];
}

// Byte offset of one token's slot from the cache base.
//
// int64 promotion on the stride math: a composite-spec page_stride times
// a large block index overflows int32, and the wrapped negative offset
// lands the `cache` pointer in unmapped GPU memory →
// cudaErrorIllegalAddress. Mirrors the int64 promotion in
// cuda_compress_store.py's store side.
//
// Returns an OFFSET rather than a based pointer so `cache` keeps its
// __restrict__ qualification at the call site.
__device__ __forceinline__ int64_t tq_slot_offset(
    int pidx, int64_t page_stride, int entry, int64_t token_stride)
{
    return (int64_t)pidx * page_stride + (int64_t)entry * token_stride;
}

// Cooperative dequant of one (token, kv_head) slice → float smem row.
// Caller supplies packed_off/norm_off (= k_* or v_* offsets), packed_dim,
// and the bit-width template param.
template <int BW, int VEC, bool VQ = false, typename SmemT>
__device__ __forceinline__ void tq_dequant_kv_token(
    SmemT* smem_row, int tx,
    const uint8_t* __restrict__ cache,
    int pidx, int64_t page_stride, int entry, int64_t token_stride,
    int packed_off, int norm_off, int kv_head_idx, int packed_dim,
    const float* cent_smem, int head_dim, bool vec_dequant)
{
    const int64_t slot = tq_slot_offset(pidx, page_stride, entry, token_stride);
    const uint8_t* pp = cache + slot + packed_off + kv_head_idx * packed_dim;
    __nv_bfloat16 nm_bf16 = *reinterpret_cast<const __nv_bfloat16*>(
        cache + slot + norm_off + kv_head_idx * 2);
    float nm = __bfloat162float(nm_bf16);
    tq_load_tq_to_smem_vec<BW, VEC, VQ>(
        smem_row + tx * VEC, pp, nm, cent_smem, tx * VEC, true, head_dim,
        vec_dequant);
}

// ────────────────────────────────────────────────────────────────────
// Combined K+V dequant for one (token, kv_head) slice.
//
// Shares the page walk and kv_head multiplies between K and V; only the
// packed/norm offsets, packed_dim, centroid table, and bit-width differ.
// Loads both bf16 norms in close succession (same cache line once
// page+token is resolved) and emits two dequant tiles into the K and
// V smem rows in one call. Saves the per-iter K->V handoff sync.
//
// TurboQuant codec: per-(token,head) codebook indices + bf16 per-vector
// L2 norm. Requires k/v centroid tables and packed_off / norm_off
// offsets in the slot.
// ────────────────────────────────────────────────────────────────────
template <int K_BW, int V_BW, int VEC, bool VQ_K = false, bool VQ_V = false, typename SmemT>
__device__ __forceinline__ void tq_dequant_kv_pair(
    SmemT* k_smem_row, SmemT* v_smem_row, int tx,
    const uint8_t* __restrict__ cache,
    int pidx, int64_t page_stride, int entry, int64_t token_stride,
    int k_packed_off, int k_norm_off,
    int v_packed_off, int v_norm_off,
    int kv_head_idx, int k_packed_dim, int v_packed_dim,
    const float* k_cent_smem, const float* v_cent_smem, int head_dim,
    bool vec_dequant)
{
    // Compute the per-token base address ONCE.
    const uint8_t* token_base =
        cache + tq_slot_offset(pidx, page_stride, entry, token_stride);

    // K-side packed + norm pointers.
    const uint8_t* k_pp = token_base + k_packed_off
                                     + kv_head_idx * k_packed_dim;
    const __nv_bfloat16* k_norm_ptr =
        reinterpret_cast<const __nv_bfloat16*>(
            token_base + k_norm_off + kv_head_idx * 2);

    // V-side packed + norm pointers.
    const uint8_t* v_pp = token_base + v_packed_off
                                     + kv_head_idx * v_packed_dim;
    const __nv_bfloat16* v_norm_ptr =
        reinterpret_cast<const __nv_bfloat16*>(
            token_base + v_norm_off + kv_head_idx * 2);

    // Issue both norm loads close together so the compiler can hoist
    // both LDG.E.U16 transactions before either dependent dequant. The
    // compiler already does this scheduling but expressing it
    // explicitly keeps the intent visible.
    float k_nm = __bfloat162float(*k_norm_ptr);
    float v_nm = __bfloat162float(*v_norm_ptr);

    // Dequant both tiles. Each call is templated on its own BW so the
    // compiler emits the optimal vectorized path independently.
    tq_load_tq_to_smem_vec<K_BW, VEC, VQ_K>(
        k_smem_row + tx * VEC, k_pp, k_nm, k_cent_smem,
        tx * VEC, true, head_dim, vec_dequant);
    tq_load_tq_to_smem_vec<V_BW, VEC, VQ_V>(
        v_smem_row + tx * VEC, v_pp, v_nm, v_cent_smem,
        tx * VEC, true, head_dim, vec_dequant);
}

// STS.128-pattern zero fill for an invalid (out-of-range) token slot.
template <int VEC>
__device__ __forceinline__ void tq_zero_smem_slice(
    float* smem_row, int tx)
{
    float zero[VEC] = {0.0f};
    if constexpr (VEC == 4) {
        *reinterpret_cast<float4*>(smem_row + tx * VEC) =
            *reinterpret_cast<const float4*>(zero);
    } else if constexpr (VEC == 8) {
        *reinterpret_cast<float4*>(smem_row + tx * VEC + 0) =
            *reinterpret_cast<const float4*>(zero + 0);
        *reinterpret_cast<float4*>(smem_row + tx * VEC + 4) =
            *reinterpret_cast<const float4*>(zero + 4);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i)
            smem_row[tx * VEC + i] = 0.0f;
    }
}

// bf16 overload for the SMEM-bf16 path (BypassDecodeLoader). Same
// vectorised STS pattern as the float version, half the bytes.
template <int VEC>
__device__ __forceinline__ void tq_zero_smem_slice(
    __nv_bfloat16* smem_row, int tx)
{
    __nv_bfloat16 zero[VEC];
    #pragma unroll
    for (int i = 0; i < VEC; ++i) zero[i] = __float2bfloat16(0.0f);
    if constexpr (VEC == 4) {
        // 4 * 2 bytes = 8B = uint2.
        *reinterpret_cast<uint2*>(smem_row + tx * VEC) =
            *reinterpret_cast<const uint2*>(zero);
    } else if constexpr (VEC == 8) {
        // 8 * 2 bytes = 16B = uint4.
        *reinterpret_cast<uint4*>(smem_row + tx * VEC) =
            *reinterpret_cast<const uint4*>(zero);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i)
            smem_row[tx * VEC + i] = __float2bfloat16(0.0f);
    }
}

// __half overload for the fp16-SMEM codec tile (TQ_SMEM_HALF=1). Same
// vectorised STS pattern as the float/bf16 versions, half the bytes.
template <int VEC>
__device__ __forceinline__ void tq_zero_smem_slice(
    __half* smem_row, int tx)
{
    __half zero[VEC];
    #pragma unroll
    for (int i = 0; i < VEC; ++i) zero[i] = __float2half(0.0f);
    if constexpr (VEC == 4) {
        *reinterpret_cast<uint2*>(smem_row + tx * VEC) =
            *reinterpret_cast<const uint2*>(zero);
    } else if constexpr (VEC == 8) {
        *reinterpret_cast<uint4*>(smem_row + tx * VEC) =
            *reinterpret_cast<const uint4*>(zero);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i)
            smem_row[tx * VEC + i] = __float2half(0.0f);
    }
}

// LDS.128-pattern read of one thread's VEC floats from a smem tile row.
template <int VEC>
__device__ __forceinline__ void tq_load_smem_vec(
    float (&dst)[VEC],
    const float* smem_row, int tx)
{
    if constexpr (VEC == 4) {
        *reinterpret_cast<float4*>(dst) =
            *reinterpret_cast<const float4*>(smem_row + tx * VEC);
    } else if constexpr (VEC == 8) {
        *reinterpret_cast<float4*>(dst + 0) =
            *reinterpret_cast<const float4*>(smem_row + tx * VEC + 0);
        *reinterpret_cast<float4*>(dst + 4) =
            *reinterpret_cast<const float4*>(smem_row + tx * VEC + 4);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i)
            dst[i] = smem_row[tx * VEC + i];
    }
}

// Element offset of lane `tx`'s `plane`-th 128-bit chunk inside a bf16
// tile row of width `VEC * 32`.
//
// A lane owns the VEC logical elements `[tx*VEC, tx*VEC + VEC)`, but at
// VEC == 16 that slice is 32 B, so a single LDS.128 addresses the warp at
// a 32 B lane stride: lanes 0 and 4 land on the same four banks, as do
// 1/5, 2/6 and 3/7, and every access costs two wavefronts instead of one.
// Splitting the row into `VEC*32 / kSmemPlanes` element planes puts each
// lane's chunk at a 16 B stride within a plane, so one warp access covers
// a contiguous 512 B span and hits all 32 banks exactly once.
//
// Layout only — the logical lane -> element map is unchanged, so the
// dot-product operand pairing and its summation order are identical.
template <int VEC>
__device__ __forceinline__ constexpr int tq_smem_plane_off(int tx, int plane)
{
    if constexpr (VEC == 16) {
        return plane * (VEC * 16) + tx * 8;
    } else {
        return tx * VEC + plane * 8;
    }
}

// bf16 overload: read VEC bf16 values from SMEM and convert to fp32 in
// registers. Used by Loaders whose `SmemDtype = __nv_bfloat16` (e.g.
// BypassDecodeLoader: source KV is already bf16, no fp32 round-trip
// is needed and the SMEM tile halves in size). Vectorised loads via
// LDS.64 / LDS.32 + per-element convert. The QK / softmax / V·acc
// math still runs in fp32 — only the SMEM tile dtype changes.
template <int VEC>
__device__ __forceinline__ void tq_load_smem_vec(
    float (&dst)[VEC],
    const __nv_bfloat16* smem_row, int tx)
{
    // bf16 lacks built-in vector loads matching float4; pull a 64-bit
    // chunk per LDS where possible (uint2 = 4 bf16 values, uint = 2
    // bf16 values), then convert per-element. The compiler folds the
    // reinterprets into the right LDS at -O3.
    const __nv_bfloat16* base = smem_row + tx * VEC;
    if constexpr (VEC == 4) {
        uint2 packed = *reinterpret_cast<const uint2*>(base);
        const __nv_bfloat16* p = reinterpret_cast<const __nv_bfloat16*>(&packed);
        #pragma unroll
        for (int i = 0; i < 4; ++i) dst[i] = __bfloat162float(p[i]);
    } else if constexpr (VEC == 8) {
        uint4 packed = *reinterpret_cast<const uint4*>(base);
        const __nv_bfloat16* p = reinterpret_cast<const __nv_bfloat16*>(&packed);
        #pragma unroll
        for (int i = 0; i < 8; ++i) dst[i] = __bfloat162float(p[i]);
    } else if constexpr (VEC == 16) {
        // 2x LDS.128, one per 16 B plane chunk; both are 16 B aligned.
        uint4 w0 = *reinterpret_cast<const uint4*>(
            smem_row + tq_smem_plane_off<VEC>(tx, 0));
        uint4 w1 = *reinterpret_cast<const uint4*>(
            smem_row + tq_smem_plane_off<VEC>(tx, 1));
        __nv_bfloat16 p[16];
        *reinterpret_cast<uint4*>(p + 0) = w0;
        *reinterpret_cast<uint4*>(p + 8) = w1;
        #pragma unroll
        for (int i = 0; i < 16; ++i) dst[i] = __bfloat162float(p[i]);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) dst[i] = __bfloat162float(base[i]);
    }
}

// Vectorised copy of VEC contiguous 16-bit values between two VEC*2-byte-
// aligned buffers — the widest typed move each width admits. Both
// directions a raw Loader needs are this one copy: the gmem->register
// staging read and the register->SMEM store. It moves BYTES, so it is the
// one helper on this path that is genuinely element-type agnostic; `Elem`
// rides along only so the destination keeps its type. Separate from
// `tq_store_smem_vec`, whose non-fp32 arm narrows to __half.
template <int VEC, typename Elem>
__device__ __forceinline__ void tq_copy_elem_vec(
    Elem* dst, const Elem* src)
{
    if constexpr (VEC == 16) {
        reinterpret_cast<uint4*>(dst)[0] = reinterpret_cast<const uint4*>(src)[0];
        reinterpret_cast<uint4*>(dst)[1] = reinterpret_cast<const uint4*>(src)[1];
    } else if constexpr (VEC == 8) {
        *reinterpret_cast<uint4*>(dst) = *reinterpret_cast<const uint4*>(src);
    } else if constexpr (VEC == 4) {
        *reinterpret_cast<uint2*>(dst) = *reinterpret_cast<const uint2*>(src);
    } else if constexpr (VEC == 2) {
        *reinterpret_cast<uint32_t*>(dst) = *reinterpret_cast<const uint32_t*>(src);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) dst[i] = src[i];
    }
}

// Vectorised 16-bit SMEM store into the tile row `tq_load_smem_vec` reads
// back. Takes the ROW base and the lane index rather than a precomputed
// pointer because the placement is `tq_smem_plane_off`, not `tx * VEC`.
template <int VEC, typename Elem>
__device__ __forceinline__ void tq_store_smem_elem_row(
    Elem* smem_row, int tx, const Elem (&src)[VEC])
{
    if constexpr (VEC == 16) {
        tq_copy_elem_vec<8>(smem_row + tq_smem_plane_off<VEC>(tx, 0), src);
        tq_copy_elem_vec<8>(smem_row + tq_smem_plane_off<VEC>(tx, 1), src + 8);
    } else {
        tq_copy_elem_vec<VEC>(smem_row + tx * VEC, src);
    }
}

// ────────────────────────────────────────────────────────────────────
// Vectorised GMEM read of VEC contiguous 16-bit values, converted to
// fp32 registers. Mirrors the `tq_load_smem_vec` overloads above
// (same LDG.{128,64} + per-element-convert shape) but for a GLOBAL
// pointer.
//
// Callers: the per-launch Q-row load in `_turbo_attn_decode.cu`
// (single-token and MTP paths). Lane tx's byte offset is `tx * VEC * 2`
// from the row base, so consecutive lanes are exactly VEC*2 bytes
// apart and the whole warp's slice is one contiguous span: issuing it
// as a single coalesced LDG.{32,64,128} per lane rather than VEC
// 2-byte transactions is what keeps the Q read off the kernel's L2
// sector budget. Purely an instruction-shape change: the values are
// bit-identical (same bytes, same `__bfloat162float` conversion, just
// fetched together).
//
// Alignment: the row base (`q + batch*q_stride_n + head*q_stride_h`,
// or the MTP `q_stride_seq/q_stride_tok` equivalent) is VEC*2-byte
// aligned for every supported head_dim (64/128/256/512) because
// q_stride_h / q_stride_n are whole multiples of head_dim*2 bytes and
// VEC == head_dim/32 — the same contract `tq_raw_cont_aligned`
// documents for the codec's typed loads.
//
// ALIGNED=false forces the scalar arm: a caller whose row stride is not a
// whole multiple of VEC (an MLA Q row [nope | rope] whose rope dim is not
// a multiple of VEC) cannot satisfy the container alignment above.
template <int VEC, bool ALIGNED = true, typename Elem>
__device__ __forceinline__ void tq_load_gmem_elem_vec(
    float (&dst)[VEC],
    const Elem* __restrict__ base)
{
    if constexpr (ALIGNED && VEC == 2) {
        uint32_t packed = *reinterpret_cast<const uint32_t*>(base);
        const Elem* p = reinterpret_cast<const Elem*>(&packed);
        #pragma unroll
        for (int i = 0; i < 2; ++i) dst[i] = tq_elem2float(p[i]);
    } else if constexpr (ALIGNED && VEC == 4) {
        uint2 packed = *reinterpret_cast<const uint2*>(base);
        const Elem* p = reinterpret_cast<const Elem*>(&packed);
        #pragma unroll
        for (int i = 0; i < 4; ++i) dst[i] = tq_elem2float(p[i]);
    } else if constexpr (ALIGNED && VEC == 8) {
        uint4 packed = *reinterpret_cast<const uint4*>(base);
        const Elem* p = reinterpret_cast<const Elem*>(&packed);
        #pragma unroll
        for (int i = 0; i < 8; ++i) dst[i] = tq_elem2float(p[i]);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) dst[i] = tq_elem2float(base[i]);
    }
}

// __half overload: read VEC fp16 values from SMEM and convert to fp32
// in registers (TQ_SMEM_HALF codec tile). At VEC=8 this is ONE LDS.128
// per row read — 16 B/lane → every 8-lane phase covers 128 B, zero
// bank conflicts. QK / softmax / V·acc math stays fp32.
template <int VEC>
__device__ __forceinline__ void tq_load_smem_vec(
    float (&dst)[VEC],
    const __half* smem_row, int tx)
{
    const __half* base = smem_row + tx * VEC;
    if constexpr (VEC == 8) {
        uint4 packed = *reinterpret_cast<const uint4*>(base);
        const __half2* p = reinterpret_cast<const __half2*>(&packed);
        #pragma unroll
        for (int i = 0; i < 4; ++i) {
            float2 f = __half22float2(p[i]);
            dst[2 * i + 0] = f.x;
            dst[2 * i + 1] = f.y;
        }
    } else if constexpr (VEC == 4) {
        uint2 packed = *reinterpret_cast<const uint2*>(base);
        const __half2* p = reinterpret_cast<const __half2*>(&packed);
        #pragma unroll
        for (int i = 0; i < 2; ++i) {
            float2 f = __half22float2(p[i]);
            dst[2 * i + 0] = f.x;
            dst[2 * i + 1] = f.y;
        }
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) dst[i] = __half2float(base[i]);
    }
}

// VEC-wide dot product with warp-shuffle reduction. Returns reduced
// scalar (same value on all lanes of the warp).
// This lane's VEC-wide partial of a dot product, before any cross-lane
// reduction. The one expression every score path starts from, so a path
// that reduces the lanes differently still sums the same partials.
template <int VEC>
__device__ __forceinline__ float tq_dot_lane(
    const float (&q_reg)[VEC],
    const float (&kvals)[VEC])
{
    float dot = 0.0f;
    #pragma unroll
    for (int i = 0; i < VEC; ++i)
        dot += q_reg[i] * kvals[i];
    return dot;
}

template <int VEC>
__device__ __forceinline__ float tq_dot_warp_reduce(
    const float (&q_reg)[VEC],
    const float (&kvals)[VEC])
{
    float dot = tq_dot_lane<VEC>(q_reg, kvals);
    #pragma unroll
    for (int off = 16; off > 0; off >>= 1)
        dot += __shfl_xor_sync(0xffffffff, dot, off);
    return dot;
}

// One halving level of `tq_dot_reduce_scatter`, and the levels after it.
// A template per level, not a loop over levels, so a level's pair count is
// a compile-time constant before any unrolling decision: an inner loop whose
// trip count depends on an outer counter can be left rolled when several
// reductions inline into one tile (several query heads per warp), and its
// runtime index moves `part` to local memory.
template <int TT, int LVL>
__device__ __forceinline__ void tq_dot_reduce_scatter_level(float (&part)[TT], int tx, int& own)
{
    constexpr int kHalving = (TT >= 32) ? 5 : (TT >= 16) ? 4 : (TT >= 8) ? 3
                           : (TT >= 4) ? 2 : (TT >= 2) ? 1 : 0;
    if constexpr (LVL < kHalving) {
        constexpr int off = 16 >> LVL;
        constexpr int h = TT >> (LVL + 1);
        const bool hi = (tx & off) != 0;
        #pragma unroll
        for (int j = 0; j < h; ++j) {
            // A value select, not `hi ? part[j] : part[j + h]`: at 16 pairs
            // NVVM turns that into a select of addresses, which moves the
            // whole array to local memory.
            float send, keep;
            asm("{\n\t.reg .pred p;\n\tsetp.ne.s32 p, %3, 0;\n\tselp.f32 %0, %1, %2, p;\n\t}"
                : "=f"(send) : "f"(part[j]), "f"(part[j + h]), "r"((int)hi));
            asm("{\n\t.reg .pred p;\n\tsetp.ne.s32 p, %3, 0;\n\tselp.f32 %0, %1, %2, p;\n\t}"
                : "=f"(keep) : "f"(part[j + h]), "f"(part[j]), "r"((int)hi));
            part[j] = keep + __shfl_xor_sync(0xffffffff, send, off);
        }
        if (hi) own += h;
        tq_dot_reduce_scatter_level<TT, LVL + 1>(part, tx, own);
    }
}

// Reduce-scatter of TT per-lane dot partials across the warp.
//
// `tq_dot_warp_reduce` costs five shuffles per token and leaves every lane
// holding the same sum. A tile of TT tokens only needs each sum once, so
// here the lanes split the tokens between them at each butterfly level
// instead of all carrying every token: level `off` exchanges the half of
// the remaining tokens the partner keeps. That is TT - 1 shuffles for the
// halving levels plus one per level left once a lane holds one token.
//
// The sum is bit-identical to `tq_dot_warp_reduce`'s. Each level adds the
// same two operands, own partial plus the partner-at-`off` partial, in the
// same level order (16, 8, 4, 2, 1); only which lanes keep the result
// changes. Returns this lane's token's full sum and its index `own` in the
// tile; token t is held by lanes t * (32 / TT) .. + (32 / TT) - 1.
template <int TT>
__device__ __forceinline__ float tq_dot_reduce_scatter(float (&part)[TT], int tx, int& own)
{
    static_assert(TT >= 1 && TT <= 32 && (TT & (TT - 1)) == 0,
                  "reduce-scatter needs a power-of-two tile of at most 32 tokens");
    constexpr int kHalving = (TT >= 32) ? 5 : (TT >= 16) ? 4 : (TT >= 8) ? 3
                           : (TT >= 4) ? 2 : (TT >= 2) ? 1 : 0;
    own = 0;
    tq_dot_reduce_scatter_level<TT, 0>(part, tx, own);
    float dot = part[0];
    #pragma unroll
    for (int lvl = kHalving; lvl < 5; ++lvl)
        dot += __shfl_xor_sync(0xffffffff, dot, 16 >> lvl);
    return dot;
}

// Online softmax update + V accumulation for one
// (m_state, d_state, o_reg). Single-row and multi-row callers invoke
// this once per row.
//
// Uses ``__expf`` (natural-log base): ``exp2f(log2(e) * x)`` is
// bit-different from ``__expf(x)`` under ``--use_fast_math`` on some
// GPUs, so standardising on ``__expf`` keeps the codepath stable
// across variants.
template <int VEC>
__device__ __forceinline__ void tq_softmax_update(
    float& m_state, float& d_state,
    float (&o_reg)[VEC],
    const float (&vvals)[VEC],
    float score)
{
    float m_prev = m_state;
    m_state = fmaxf(m_state, score);
    float scale_prev = __expf(m_prev - m_state);
    float scale_new  = __expf(score - m_state);
    d_state = d_state * scale_prev + scale_new;
    #pragma unroll
    for (int i = 0; i < VEC; ++i)
        o_reg[i] = o_reg[i] * scale_prev + scale_new * vvals[i];
}

// ────────────────────────────────────────────────────────────────────
// Per-TILE online softmax — the same update grouped over a whole tile.
// `tq_softmax_update` rescales (d_state, o_reg) once per TOKEN; these
// two rescale once per TILE and then only accumulate per token, so a
// TT-token tile costs `TT + 1` __expf and one o_reg rescale instead of
// `2*TT` and TT.
//
// Algebraically identical to the per-token walk, but the float
// reduction order now depends on the tile grouping. Callers that must
// stay bit-identical to one another (single-token decode vs MTP
// verify, under ``TKV_ACCEPT_INVARIANT``) must therefore walk the SAME
// absolute tile boundaries: every tiled loop anchors `loop_start` at a
// multiple of TILE_TOKENS, so matching TILE_TOKENS is sufficient. A
// tile with no in-range token must be skipped entirely — see the
// `mask == 0` guards at the call sites — or the extra all-masked tiles
// a wider verify scan range walks would perturb the running max.
//
// `__expf` for the same reason `tq_softmax_update` uses it.
// ────────────────────────────────────────────────────────────────────

// Fold a tile's max into the running max and rescale (d_state, o_reg)
// once. `m_tile` is the max over the tile's IN-RANGE scores only.
template <int VEC>
__device__ __forceinline__ void tq_softmax_tile_rescale(
    float& m_state, float& d_state,
    float (&o_reg)[VEC],
    float m_tile)
{
    float m_prev = m_state;
    m_state = fmaxf(m_state, m_tile);
    float scale_prev = __expf(m_prev - m_state);
    d_state *= scale_prev;
    #pragma unroll
    for (int i = 0; i < VEC; ++i)
        o_reg[i] *= scale_prev;
}

// The accumulate of `tq_softmax_tile_accum` for a weight `p` already
// computed as `__expf(score - m_state)`, by this lane or another.
template <int VEC>
__device__ __forceinline__ void tq_softmax_tile_accum_p(
    float& d_state,
    float (&o_reg)[VEC],
    const float (&vvals)[VEC],
    float p)
{
    d_state += p;
    #pragma unroll
    for (int i = 0; i < VEC; ++i)
        o_reg[i] = fmaf(p, vvals[i], o_reg[i]);
}

// Accumulate one token's softmax weight and weighted V against the
// tile's already-final `m_state`.
template <int VEC>
__device__ __forceinline__ void tq_softmax_tile_accum(
    float& d_state,
    float (&o_reg)[VEC],
    const float (&vvals)[VEC],
    float score, float m_state)
{
    tq_softmax_tile_accum_p<VEC>(d_state, o_reg, vvals, __expf(score - m_state));
}

// ────────────────────────────────────────────────────────────────────
// Attention-sink contribution to the softmax denominator.
//
// Per-head scalar (learned during training, e.g. gpt-oss
// ``model.layers.N.self_attn.sinks[h]``) is added into the softmax
// denominator:
//
//     d_state += __expf(sink[h] - m_state)
//
// ``acc_o`` is unchanged — the sink is a virtual key with zero V, so
// it contributes nothing to the weighted-V numerator. Apply once at
// the softmax tail (decode) / once at phase-2 merge (split-K). In
// per-split contexts DO NOT call this: it would overcount by
// num_splits.
//
// Callers pass ``attn_sink = nullptr`` when the model has no sink;
// this function is then a no-op. The nullptr check executes once per
// (batch, head) at the softmax tail — not per-token — so the runtime
// cost on the no-sink path is one compare-and-branch per kernel
// invocation, which the compiler's branch predictor can hoist out.
//
// ``head_idx`` is the local Q head index within the kernel's
// (batch, kv_head) tile (= ``qo_head_idx`` at the callsite).
//
// The sink is the static per-head vector ``[Hq]`` (``row_stride`` 0: every
// row reads the same values) or the per-token matrix ``[T, Hq]`` of a model
// whose sink depends on the token (``row_stride`` Hq), indexed by the output
// row ``row`` the call finishes, in the packed token order of ``q``.
// ────────────────────────────────────────────────────────────────────
struct TqSink {
    const float* ptr;
    int row_stride;
};

// The value rotation and output gate of a visit whose cache stores V rotated, folded into the reduce's
// finish (tq_splitk_reduce_rot_kernel): y = (o @ rot) * sigmoid(gate) per head, rounded once into `o`.
// `rot` is the [HEAD_DIM, HEAD_DIM] matrix in the io dtype or fp32 (rot_fp32), or with rot_head_stride != 0 one
// such matrix per KV head (a per-head basis: query head h reads matrix h / rot_gqa); `gate` is [rows, heads * HEAD_DIM]
// in the io dtype, or null for no gate.
struct TqRotGate {
    const void* rot;
    const TqIoDtype* gate;
    int gate_stride;
    int rot_fp32;
    long long rot_head_stride;
    int rot_gqa;
};

__device__ __forceinline__ void tq_apply_attn_sink(
    float& d_state, float m_state, const TqSink& attn_sink, int row, int head_idx)
{
    if (attn_sink.ptr != nullptr) {
        d_state += __expf(attn_sink.ptr[row * attn_sink.row_stride + head_idx] - m_state);
    }
}

// What a single-token attend kernel takes beyond its walk, as ONE by-value argument: where a
// one-split launch (or the last CTA of a planned one) writes the normalized output and LSE itself,
// the sink it folds, and the length-balanced work list. Every host that launches the kernel builds it
// through the same host mirror (TqHostFinal, _turbo_attn_decode_meta.h), so a field added here is a
// field added for every launcher, and a launcher with none passes a zero-initialised one.
struct TqFinal {
    TqIoDtype* o;       // nullptr: partials only, reduced by the host
    int o_stride_n;
    int o_stride_h;
    TqSink sink;
    float* lse;
    int lse_stride_n;
    const int4* plan;   // nullptr: num_splits CTAs per sequence
    int plan_rows;      // batch x KV heads the split sizing fills for (0, unplanned: the grid's)
    int* plan_counter;  // a planned or unplanned in-kernel merge counter; nullptr: host reduce
    int o_float;        // the stream-K body: `o` is fp32, holding bf16-rounded values
    const TqIoDtype* out_gate;  // nullptr: no output sigmoid gate; else [B, Hq*D]
    int out_gate_stride;        // stride between batch rows in elements
};

// Cooperative centroid-table load into smem. Every thread in the CTA
// participates — no serial thread-0 stall.
__device__ __forceinline__ void tq_load_centroids_smem(
    float* cent_smem, const float* __restrict__ centroids,
    int n_cent, int tid, int block_size)
{
    #pragma unroll 1
    for (int i = tid; i < n_cent; i += block_size)
        cent_smem[i] = centroids[i];
}

// Stage one vq2 side's group-2 codebook as `n_entries` __half2 entries,
// one per SMEM word. The gmem source stays the flat (4**BW, 2) fp32
// table every producer writes — the fp16 packing is a decode-side SMEM
// representation, not a change to the bundle or the on-cache bitstream.
__device__ __forceinline__ void tq_load_vq_centroids_smem(
    float* cent_smem, const float* __restrict__ centroids,
    int n_entries, int tid, int block_size)
{
    __half2* dst = reinterpret_cast<__half2*>(cent_smem);
    #pragma unroll 1
    for (int i = tid; i < n_entries; i += block_size)
        dst[i] = __floats2half2_rn(centroids[2 * i], centroids[2 * i + 1]);
}

// Both vq2 sides at once (K's NK entries, then V's NV): every load a thread
// makes is issued before its first store, so the tables cost the prologue
// one gmem round trip, not one per entry and side as the loop above does.
// The same conversions of the same values, so the same SMEM words.
// The pair's loads and its stores are separate calls so a body can issue the
// loads ahead of other dependent reads and store once they have landed.
template <int NK, int NV>
struct TqVqCentPair {
    // Entries per thread at the narrowest CTA, one warp.
    static constexpr int kMaxK = (NK + 31) / 32, kMaxV = (NV + 31) / 32;
    float ck[kMaxK][2], cv[kMaxV][2];
};

template <int NK, int NV>
__device__ __forceinline__ void tq_load_vq_centroid_pair_regs(
    TqVqCentPair<NK, NV>& c, const float* __restrict__ k_cent,
    const float* __restrict__ v_cent, int tid, int block_size)
{
    #pragma unroll
    for (int j = 0; j < TqVqCentPair<NK, NV>::kMaxK; ++j) {
        const int i = tid + j * block_size;
        if (i < NK) {
            c.ck[j][0] = __ldg(k_cent + 2 * i);
            c.ck[j][1] = __ldg(k_cent + 2 * i + 1);
        }
    }
    #pragma unroll
    for (int j = 0; j < TqVqCentPair<NK, NV>::kMaxV; ++j) {
        const int i = tid + j * block_size;
        if (i < NV) {
            c.cv[j][0] = __ldg(v_cent + 2 * i);
            c.cv[j][1] = __ldg(v_cent + 2 * i + 1);
        }
    }
}

template <int NK, int NV>
__device__ __forceinline__ void tq_store_vq_centroid_pair_smem(
    float* cent_smem, const TqVqCentPair<NK, NV>& c, int tid, int block_size)
{
    __half2* dk = reinterpret_cast<__half2*>(cent_smem);
    __half2* dv = reinterpret_cast<__half2*>(cent_smem + NK);
    #pragma unroll
    for (int j = 0; j < TqVqCentPair<NK, NV>::kMaxK; ++j) {
        const int i = tid + j * block_size;
        if (i < NK) dk[i] = __floats2half2_rn(c.ck[j][0], c.ck[j][1]);
    }
    #pragma unroll
    for (int j = 0; j < TqVqCentPair<NK, NV>::kMaxV; ++j) {
        const int i = tid + j * block_size;
        if (i < NV) dv[i] = __floats2half2_rn(c.cv[j][0], c.cv[j][1]);
    }
}

template <int NK, int NV>
__device__ __forceinline__ void tq_load_vq_centroid_pair_smem(
    float* cent_smem, const float* __restrict__ k_cent,
    const float* __restrict__ v_cent, int tid, int block_size)
{
    TqVqCentPair<NK, NV> c;
    tq_load_vq_centroid_pair_regs<NK, NV>(c, k_cent, v_cent, tid, block_size);
    tq_store_vq_centroid_pair_smem<NK, NV>(cent_smem, c, tid, block_size);
}

// ────────────────────────────────────────────────────────────────────
// Fused Q-rotation prologue.
//
// Applies the Q rotation in-kernel from raw Q:
//   q_rot = (q * scale * s_k) @ R_fwd
// with R_fwd collapsing to ``(1/sqrt(D_PAD)) · H`` once the sign-flip
// vectors are identically one (see ``tkv.core::generate_wht_signs``).
// The in-kernel rotation is then:
//   1. q[i] <- q[i] * prescale[i]   (prescale = scale * s_k, uploaded
//      to ``__constant__`` memory once per layer)
//   2. WHT butterfly (5 cross-warp stages + LOG_D-5 thread-local stages)
//   3. q[i] *= INV_SQRT_D
//
// Register layout: q_reg[VEC] where q_reg[e] owns element (tx*VEC + e),
// matching the compress-side WHT in cuda_compress_store.py.
// HEAD_DIM is assumed to equal D_PAD (power of two) on the decode path.
// ────────────────────────────────────────────────────────────────────
template <int VEC, int LOG_D>
__device__ __forceinline__ void tq_q_wht_butterfly(
    float (&q)[VEC])
{
    // Cross-warp butterfly — lane strides 1,2,4,8,16.
    #pragma unroll
    for (int s = 0; s < 5; ++s) {
        int po = 1 << s;
        int lane = threadIdx.x;
        #pragma unroll
        for (int e = 0; e < VEC; ++e) {
            float p = __shfl_xor_sync(0xffffffff, q[e], po);
            q[e] = (lane & po) ? (p - q[e]) : (q[e] + p);
        }
    }
    // Thread-local butterfly — only runs when VEC > 1.
    #pragma unroll
    for (int s = 0; s < (LOG_D - 5); ++s) {
        int half = 1 << s;
        #pragma unroll
        for (int j = 0; j < VEC; j += (half << 1)) {
            #pragma unroll
            for (int k = 0; k < half; ++k) {
                float a = q[j + k], b = q[j + k + half];
                q[j + k] = a + b;
                q[j + k + half] = a - b;
            }
        }
    }
}



