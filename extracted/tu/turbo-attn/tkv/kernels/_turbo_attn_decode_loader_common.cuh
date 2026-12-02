// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Staging mechanism shared by the decode Loaders of the unified split-K
// kernel, and the taxonomy that places them.
//
// Two INDEPENDENT axes pick a Loader. Neither implies the other, and the
// contract members below say which axis each one expresses:
//
//   GEOMETRY — per-head K and V, or one shared latent that is both.
//     `v_aliases_k`      false: two packed slices, two SMEM tiles.
//                        true:  the latent IS the value; one tile, aliased.
//     `apply_q_scale`    the Q prologue hook.
//     `folds_q_scale`    whether that hook applies the softmax scale.
//                        The scale is applied EXACTLY once: a Loader that
//                        folds it carries `LoaderTensors::q_scale` and its
//                        host wrapper hands Q over raw; one that does not
//                        has no such field and its wrapper pre-scales Q.
//
//   CODEC — our trained-quant centroids, or bypass: the model's own bytes,
//   stored and read unchanged. "Bypass" names the model's format, not one
//   format: it is bf16 per-head and FP8 E4M3 under E8M0 group exponents
//   over a latent, so the two bypass points share no fill body.
//     `codec_smem_floats()` / `load_codec_smem()`
//                        nonzero + a real body for a codec that needs a
//                        table staged per CTA; zero + an empty body for
//                        bypass, which carries its scale in the payload.
//     `SmemDtype`        fp32 where a dequant would otherwise round-trip
//                        and clip; bf16 where the staged value already is.
//     `has_raw_prefetch` / `raw_prefetch_ok()`
//                        whether the fill splits into a register FETCH and
//                        a STORE so the kernel can overlap the gmem latency
//                        with compute — worth its registers only where the
//                        dequant is heavy enough to hide behind. Setting it
//                        obliges the `RawKV` / `fetch_kv_raw` /
//                        `store_kv_smem_from_raw` trio.
//     `tile_softmax`     per-tile online softmax instead of per-token —
//                        trades softmax ALU for a live tile mask, which
//                        pays only on an ALU-bound arm.
//
// The BAKE POINT, not the geometry axis, picks which fill form a Loader
// owes: `TQ_VEC_SIZE_R > 0` calls `fill_k_smem`, because the score-only
// tail lands in its own SMEM region; `TQ_VEC_SIZE_R == 0` calls
// `fill_kv_smem_pair`. So a latent Loader takes the tail form only where
// its slot carries a tail.
//
// The four shipped Loaders take one point of that product each:
// TkvDecodeLoader (per-head, codec), BypassDecodeLoader (per-head, bypass),
// MlaDecodeLoader (latent, codec), BypassLatentMqaDecodeLoader (latent,
// bypass). The helpers below are the geometry-side mechanism all of them
// stage through, so a Loader body states only its codec.
//
// `_turbo_attn_decode_loader_contract.cuh` holds every Loader to the surface above,
// in every translation unit — including the ones a bake point compiles
// but never launches, which the kernel's own instantiation leaves
// unproved.

#pragma once

#include "_turbo_attn_decode_core.cuh"


// Stage one lane's VEC 16-bit channels of a token slot into an SMEM tile
// row of the same type. The widths that cover a full lane slice take one
// wide LDG; any other takes the element loop, which zeroes the lanes past
// `logical_dim` rather than reading the next head's bytes — the tile is
// VEC * 32 wide and the dot spans all of it.
//
// `Elem` is deduced from the slab and the tile TOGETHER, so a caller
// cannot pair an fp16 source with a bf16 destination: a paged slab carries
// no dtype tag and both types are 16 bits wide, so a mismatch here would
// reinterpret the bytes instead of failing.
template <int VEC, typename Elem>
__device__ __forceinline__ void tq_stage_elem_slice(
    Elem* smem_row, int tx,
    const Elem* __restrict__ src, int logical_dim)
{
    Elem local[VEC];
    if constexpr (VEC == 4 || VEC == 8 || VEC == 16) {
        tq_copy_elem_vec<VEC>(local, src + tx * VEC);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            const int d = tx * VEC + i;
            local[i] = d < logical_dim ? src[d] : tq_float2elem<Elem>(0.0f);
        }
    }
    tq_store_smem_elem_row<VEC>(smem_row, tx, local);
}

// Stage one lane's slice of a score-only tail row. The source is bf16 in
// the slot and the read is per-element because the slot base is at best
// 2-byte aligned; the SMEM destination is wider-aligned, so the store
// vectorises. D_R is the tail width the slot actually carries and
// VEC * 32 rounds it up to the lane grid, so at D_R < VEC * 32 the
// trailing lanes hold a partial slice: past D_R the lane stages a zero
// rather than reading the next slot's bytes, because the tile is
// VEC * 32 wide and the score dot spans all of it.
template <int VEC, int D_R>
__device__ __forceinline__ void tq_stage_bf16_tail(
    __nv_bfloat16* tail_row, int tx, const __nv_bfloat16* __restrict__ src)
{
    __nv_bfloat16 tail[VEC];
    if constexpr (D_R == VEC * 32) {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) tail[i] = src[tx * VEC + i];
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            const int d = tx * VEC + i;
            tail[i] = (d < D_R) ? src[d] : __float2bfloat16(0.0f);
        }
    }
    tq_copy_elem_vec<VEC>(tail_row + tx * VEC, tail);
}
