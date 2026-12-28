// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// TkvDecodeLoader — our-codec SMEM-fill Loader for the split-K decode
// kernel. A stateless C++ functor holding the centroid-table SMEM +
// per-token dequant, so the kernel is templated on `<typename Loader>`
// and a sibling drops in alongside without touching the mainloop.
//
// Two independent axes place it (see `_turbo_attn_decode_loader_common.cuh`).
// GEOMETRY: per-head K and V, two packed slices, two SMEM tiles. CODEC:
// the trained-quant centroid table, staged per CTA. BypassDecodeLoader is
// this geometry over the model's own bytes; MlaDecodeLoader is this codec
// over one shared latent.
//
// Compile-time specialisation
// ---------------------------
// The Loader is a TYPE PARAMETER on the kernel template. Every method
// below is `__device__ __forceinline__ static` and templated on K_BW /
// V_BW / VEC where it matters, so the compiler sees a fully-resolved
// dequant body per (Loader, K_BW, V_BW, VEC) instantiation. There is NO
// runtime dispatch through this struct.
//
// SMEM layout choice for K/V tiles
// --------------------------------
// TkvDecodeLoader's `SmemDtype` is chosen by TQ_SMEM_HALF (below): fp16 in
// the default build (the launcher passes TQ_SMEM_HALF=1 unless
// TKV_DECODE_SMEM_HALF=0), fp32 when it is 0. Dequant math is fp32 either
// way: the codec dequants centroid * norm in fp32, and the fp16 tile only
// rounds the staged value. A bf16 tile is not offered: it would clip the
// tail of the centroid distribution. A bypass Loader stages bf16 or fp16
// instead, because its source already is; the kernel template carries
// the choice through `Loader::SmemDtype`.
//
// LoaderTensors
// -------------
// Per-CTA Loader inputs that don't change across the tile loop are
// bundled in `Loader::LoaderTensors` (a POD struct of
// pointers/scalars). The kernel signature takes ONE LoaderTensors
// argument; new Loaders with different metadata (per-tensor scales,
// scale tensors, zero points, ...) just thread additional fields in.

#pragma once

#include "_turbo_attn_decode_loader_common.cuh"
#include "_turbo_attn_mma_core.cuh"

// SMEM words one side's centroid table occupies. A scalar side stores
// (1<<BW) fp32 Lloyd centroids, one per word. A vq2 side stores its
// 4**BW group-2 entries as one __half2 per word — also one word each,
// so the table is 16 words at BW=2, 64 at 3, 256 at 4. A half-width
// entry is exactly one SMEM bank word, which is what keeps the
// data-indexed lookup off half the banks; see the VQ arm of
// tq_unpack_vec for the mechanism.
template <int BW, bool VQ>
__device__ __host__ static constexpr int tq_cent_smem_floats()
{
    return VQ ? (1 << (2 * BW)) : (1 << BW);
}


// Cooperative codec-table loader: thin wrapper around tq_load_centroids_smem
// to keep the Loader's __device__ surface uniform. Inlined out at -O3.
// TQ_SMEM_HALF selects the SMEM tile element type for the codec loader.
// The macro's fallback below is 0, but the launcher always passes the define
// (default 1, TKV_DECODE_SMEM_HALF), so the default build stages fp16.
// 0: fp32 — zero convert cost on the STS path, but at VEC=8 (D=256) the
// 32 B/lane STS/LDS pattern spreads one 8-lane phase over two
// wavefronts, and the wider tile caps occupancy.
// 1: fp16 — halves tile footprint + SMEM traffic and the 16 B/lane
// vector ops cover exactly 128 B per phase. Dequant math stays fp32;
// only the staged value rounds through fp16, whose 11-bit mantissa sits
// below the codec's own quantisation step. Autotune/launcher axis — see
// `_compile_unified_splitk(smem_half=...)`.
#ifndef TQ_SMEM_HALF
#define TQ_SMEM_HALF 0
#endif
#ifndef TQ_LOGICAL_HEAD_DIM
#define TQ_LOGICAL_HEAD_DIM (TQ_VEC_SIZE * 32)
#endif

struct TkvDecodeLoader {
#if TQ_SMEM_HALF
    using SmemDtype = __half;
#else
    using SmemDtype = float;
#endif

    // Per-CTA inputs that are stable across the per-tile loop.
    // Bundled into one struct so the kernel signature gains exactly ONE
    // Loader argument; sibling Loaders (BypassDecodeLoader, future
    // Fp8DecodeLoader, ...) bundle different metadata and the kernel
    // body never sees the difference because every access goes through
    // Loader::method(lt, ...).
    struct LoaderTensors {
        // Codec metadata (kept in __global__ memory; staged into SMEM
        // by `load_codec_smem` once at the top of the kernel).
        const float* k_centroids;  // (1<<K_BW,) fp32
        const float* v_centroids;  // (1<<V_BW,) fp32
        // Per-token packed-byte / norm offsets within the slot.
        int k_packed_off;
        int k_norm_off;
        int v_packed_off;
        int v_norm_off;
        int k_packed_dim;  // bytes per (token, kv_head) slice — K
        int v_packed_dim;  // bytes per (token, kv_head) slice — V
        // Page-tail slots (fused_cs_layout with a page size): a page holds
        // its tokens' code rows at token_stride, then every token's norms
        // at norm_stride from the page base plus *_norm_off. A token's norm
        // is at token_base + *_norm_off - entry * norm_pull, norm_pull =
        // token_stride - norm_stride; 0 for row slots (norms in the row).
        int norm_pull;
        // Runtime ON/OFF toggle for the vectorised dequant path.
        // Threaded as an int (not bool) so the host-side aggregate
        // initialiser stays a trivial POD (Loader::LoaderTensors is
        // passed by value into the kernel; alignment & layout must
        // match host expectations). 1 = vec ON (default, production);
        // 0 = scalar uniform fallback. Plumbed from
        // ``TKV_VEC_DEQUANT`` in
        // ``tkv/kernels/turbo_attn_decode.py::_VEC_DEQUANT_ENABLED``.
        int vec_dequant;
        // s8 ring (optional; ring_q == nullptr => off). A sequence's newest
        // ring_w positions, as the engine staged them, are read from an s8
        // copy (per-row scale) of the compress kernel's rotated output instead
        // of from their codes: attention leans hardest on the newest
        // positions, and there the 4-bit codes cost the most. Rows belong to
        // per-sequence lanes; a reader finds the row of PHYSICAL KV slot s
        // from s alone, through the chunk map stored after the tags:
        // loc = map[(s >> CHUNK_LOG2) % MAP], row = loc * CHUNK + s % CHUNK
        // (loc < 0: none), and ring_tag[row] = s + 1 says the row holds s.
        // Row and tag are written in the same step as the slot's codes, so a
        // tag match means the row is that slot's current content (the prefix
        // cache, a reused page and a rejected draft all resolve this way); a
        // miss reads the codes. Which positions are kept, and where, is
        // decided where they are staged (tkv.kernels.loaders.ring).
        const int8_t* ring_q;   // (2, rows, H_kv, D): K rows, then V rows
        const float* ring_s;    // (2, rows, H_kv) per-row scales
        const int32_t* ring_tag;  // (rows + TQ_RING_MAP,): tags, then the map
        int32_t* ring_mass;     // optional comb mass-emit tail in ring_tag (nullptr when off)
        int ring_w;
        int ring_entries;
    };

    // The ring row slot s maps to, whatever it holds, or -1 when its chunk
    // has no row. 32-bit: a tag is int32 (slot + 1), so every slot the ring
    // can name fits.
    __device__ __forceinline__ static int ring_row(const LoaderTensors& lt, int s)
    {
        const int loc = __ldg(lt.ring_tag + lt.ring_entries
                              + (int)(((uint32_t)s >> TQ_RING_CHUNK_LOG2) & (TQ_RING_MAP - 1)));
        return loc < 0 ? -1 : (loc << TQ_RING_CHUNK_LOG2) | (s & ((1 << TQ_RING_CHUNK_LOG2) - 1));
    }

    // Ring row holding physical slot s, or -1 when no row holds it.
    __device__ __forceinline__ static int64_t ring_entry(const LoaderTensors& lt, int64_t s)
    {
        if (lt.ring_q == nullptr) return -1;
        const int i = ring_row(lt, (int)s);
        return (i >= 0 && __ldg(lt.ring_tag + i) == (int32_t)(s + 1)) ? i : -1;
    }

    // 16-token chunk check (comb_c16_s, ring_w == -1): tests the 8 KB L1-resident
    // uint64 kept-bitmap (1 uint64 per 64 chunks = 1,024 tokens) first, skipping
    // the 256 KB ring_map + ring_tag loads on ~97% pure-code archival chunks.
    __device__ __forceinline__ static int ring_chunk_base(const LoaderTensors& lt, int64_t s0)
    {
        if (lt.ring_q == nullptr) return -1;
        const uint32_t h = ((uint32_t)s0 >> TQ_RING_CHUNK_LOG2) & (TQ_RING_MAP - 1);
        const uint64_t* bm = reinterpret_cast<const uint64_t*>(
            lt.ring_tag + lt.ring_entries + TQ_RING_MAP);
        if (((__ldg(bm + (h >> 6)) >> (h & 63)) & 1ULL) == 0ULL) return -1;
        const int loc = __ldg(lt.ring_tag + lt.ring_entries + (int)h);
        if (loc < 0) return -1;
        const int base = loc << TQ_RING_CHUNK_LOG2;
        return __ldg(lt.ring_tag + base) == (int32_t)(s0 + 1) ? base : -1;
    }

    // Overwrite a SMEM tile row with ring entry i. The ring holds the vector
    // the codes quantize (WHT(x / s) * bf16 norm) as s8 times a row scale,
    // so it drops into the same tile the dequant fills.
    template <int VEC, typename SmemT>
    __device__ __forceinline__ static void ring_fill(
        SmemT* k_smem_row, SmemT* v_smem_row, int tx, const LoaderTensors& lt,
        int64_t i, int kv_head_idx, int num_kv_heads, int head_dim)
    {
        const int64_t rows = lt.ring_entries;
        const int64_t rk = i * num_kv_heads + kv_head_idx;
        const int64_t rv = (rows + i) * num_kv_heads + kv_head_idx;
        const float ks = __ldg(lt.ring_s + rk), vs = __ldg(lt.ring_s + rv);
        const int8_t* kq = lt.ring_q + rk * head_dim + tx * VEC;
        const int8_t* vq = lt.ring_q + rv * head_dim + tx * VEC;
        float kv[VEC], vv[VEC];
        #pragma unroll
        for (int j = 0; j < VEC; ++j) {
            kv[j] = (float)kq[j] * ks;
            vv[j] = (float)vq[j] * vs;
        }
        tq_store_smem_vec<VEC>(k_smem_row + tx * VEC, kv);
        tq_store_smem_vec<VEC>(v_smem_row + tx * VEC, vv);
    }

#if TQ_RING
    // ── The ring outside the codec walk ─────────────────────────────
    // A CTA reads the ring only for the positions of its split among the
    // sequence's last ring_w. Its ZONE is that part of the split, widened down
    // to the tile boundary below the window's first position, so the codec
    // walk ends on a whole tile and no tile is computed by both. The codec
    // walk stops where the zone starts, and a short pass walks the zone's
    // tiles, each position from its ring row or from its codes. Nothing the
    // ring needs is live across the codec walk, so the walk keeps the
    // ring-free build's registers and occupancy.
    struct RingZone {
        int lo;  // the zone is [lo, lo + n): a tail of this split
        int n;
        int win;  // the window's first position; below it, codes
    };

    template <int TILE>
    __device__ __forceinline__ static RingZone ring_zone(
        const LoaderTensors& lt, int seq_len, int split_start, int split_end)
    {
        RingZone z{split_end, 0, seq_len};
        if (lt.ring_q == nullptr || split_end <= split_start) return z;
        z.win = lt.ring_w < 0 ? 0 : (seq_len - lt.ring_w);
        const int tile_lo = (z.win >= 0 ? z.win / TILE : -((-z.win + TILE - 1) / TILE)) * TILE;
        z.lo = max(tile_lo, split_start);
        z.n = max(0, split_end - z.lo);
        if (z.n == 0) z.lo = split_end;
        return z;
    }

    // One ring row in registers: the ring pass's prefetch container.
    template <int VEC>
    struct RingRaw {
        alignas(VEC >= 8 ? 8 : VEC) int8_t k[VEC];
        alignas(VEC >= 8 ? 8 : VEC) int8_t v[VEC];
        float ks, vs;
    };

    template <int VEC>
    __device__ __forceinline__ static void fetch_ring_raw(
        RingRaw<VEC>& raw, const LoaderTensors& lt, int i,
        int kv_head_idx, int num_kv_heads, int head_dim, int tx)
    {
        const int64_t rows = lt.ring_entries;
        const int64_t rk = (int64_t)i * num_kv_heads + kv_head_idx;
        const int64_t rv = (rows + i) * num_kv_heads + kv_head_idx;
        raw.ks = __ldg(lt.ring_s + rk);
        raw.vs = __ldg(lt.ring_s + rv);
        tq_load_raw_cont<VEC>(reinterpret_cast<uint8_t*>(raw.k),
            reinterpret_cast<const uint8_t*>(lt.ring_q + rk * head_dim + tx * VEC));
        tq_load_raw_cont<VEC>(reinterpret_cast<uint8_t*>(raw.v),
            reinterpret_cast<const uint8_t*>(lt.ring_q + rv * head_dim + tx * VEC));
    }

    // The same arithmetic as ring_fill, from registers.
    template <int VEC, typename SmemT>
    __device__ __forceinline__ static void store_ring_from_raw(
        SmemT* k_smem_row, SmemT* v_smem_row, int tx, const RingRaw<VEC>& raw)
    {
        float kv[VEC], vv[VEC];
        #pragma unroll
        for (int j = 0; j < VEC; ++j) {
            kv[j] = (float)raw.k[j] * raw.ks;
            vv[j] = (float)raw.v[j] * raw.vs;
        }
        tq_store_smem_vec<VEC>(k_smem_row + tx * VEC, kv);
        tq_store_smem_vec<VEC>(v_smem_row + tx * VEC, vv);
    }

    // One side of store_ring_from_raw, the same arithmetic.
    template <bool IS_V, int VEC, typename SmemT>
    __device__ __forceinline__ static void store_ring_side_from_raw(
        SmemT* smem_row, int tx, const RingRaw<VEC>& raw)
    {
        float x[VEC];
        #pragma unroll
        for (int j = 0; j < VEC; ++j)
            x[j] = IS_V ? (float)raw.v[j] * raw.vs : (float)raw.k[j] * raw.ks;
        tq_store_smem_vec<VEC>(smem_row + tx * VEC, x);
    }

#endif

    // ── Exact heads ──────────────────────────────────────────────────
    // A head the codec stores at a width that is not a power of two
    // (tkv.core.EXACT_HEAD_DIMS) occupies TQ_LOGICAL_HEAD_DIM of the
    // VEC * 32 lanes the kernel tiles, in whole lane slices. Its rows are
    // that many codes rounded up to whole u32 words (tkv.core.packed_dim).
    // Every read below stops at the row: a lane past it reads nothing and
    // stages zeros, and a staged copy of the row ends where the row does.
    // Q is zero past the stored width and the output stores stop there, so
    // nothing past it reaches a result.
    template <int VEC>
    __device__ __host__ static constexpr bool exact_head()
    {
        return TQ_LOGICAL_HEAD_DIM < VEC * 32;
    }

    // Bytes of one stored (token, head) code row at width BW.
    template <int BW, int VEC>
    __device__ __host__ static constexpr int row_bytes()
    {
        return exact_head<VEC>() ? (TQ_LOGICAL_HEAD_DIM * BW + 31) / 32 * 4 : 4 * VEC * BW;
    }

    // Whether lane tx's slice lies past an exact head's stored width.
    template <int VEC>
    __device__ __forceinline__ static bool lane_past_row(int tx)
    {
        return exact_head<VEC>() && tx * VEC >= TQ_LOGICAL_HEAD_DIM;
    }

    // Number of fp32 SMEM words needed for codec metadata, given
    // template constants. The kernel reserves
    // `Loader::codec_smem_floats<K_BW, V_BW>()` floats at the tail of
    // its SMEM allocation. For TKV: K_CENTROIDS + V_CENTROIDS.
    template <int K_BW, int V_BW>
    __device__ __host__ static constexpr int codec_smem_floats() {
        return tq_cent_smem_floats<K_BW, (VQ_MODE_K != 0)>()
             + tq_cent_smem_floats<V_BW, (VQ_MODE_V != 0)>();
    }

    // Stage codec metadata from gmem into SMEM, cooperatively across
    // all threads in the CTA. Must be followed by __syncthreads() in
    // the kernel before the first read.
    template <int K_BW, int V_BW>
    __device__ __forceinline__ static void load_codec_smem(
        float* codec_smem, const LoaderTensors& lt, int tid, int block_size)
    {
        constexpr int N_K_CENT = tq_cent_smem_floats<K_BW, (VQ_MODE_K != 0)>();
        constexpr int N_V_CENT = tq_cent_smem_floats<V_BW, (VQ_MODE_V != 0)>();
        // A vq2 side converts fp32 (x,y) pairs to one __half2 per entry
        // on the way in; a scalar side is a straight fp32 copy.
        if constexpr (VQ_MODE_K != 0 && VQ_MODE_V != 0) {
            tq_load_vq_centroid_pair_smem<N_K_CENT, N_V_CENT>(
                codec_smem, lt.k_centroids, lt.v_centroids, tid, block_size);
            return;
        }
        if constexpr (VQ_MODE_K != 0)
            tq_load_vq_centroids_smem(codec_smem, lt.k_centroids,
                                      N_K_CENT, tid, block_size);
        else
            tq_load_centroids_smem(codec_smem, lt.k_centroids,
                                   N_K_CENT, tid, block_size);
        if constexpr (VQ_MODE_V != 0)
            tq_load_vq_centroids_smem(codec_smem + N_K_CENT, lt.v_centroids,
                                      N_V_CENT, tid, block_size);
        else
            tq_load_centroids_smem(codec_smem + N_K_CENT, lt.v_centroids,
                                   N_V_CENT, tid, block_size);
    }

    // ── Register-prefetch path (TQ_PREFETCH) ────────────────────────
    // Splits fill_kv_smem_pair into FETCH (issue the per-lane gmem
    // loads into a register container) and STORE (dequant the
    // register bytes + STS). The kernel issues next tile's FETCH
    // before this tile's compute so the LDG latency overlaps compute.
    static constexpr bool has_raw_prefetch = true;

    // Per-TILE online softmax: fold a whole tile into (m, d, o) with one
    // rescale instead of one per token. The codec arm reads compressed
    // bytes and pays instructions to expand them, so it binds on ALU
    // rather than on the DRAM read and the softmax work this removes
    // comes off the binding resource.
    static constexpr bool tile_softmax = true;

    // K and V are distinct packed slices; the kernel stages two tiles.
    static constexpr bool v_aliases_k = false;

    // The host wrapper pre-scales Q, so the softmax scale is already in
    // the register file when the prologue runs and LoaderTensors carries
    // no q_scale. See MlaDecodeLoader for the arm that folds it instead.
    static constexpr bool folds_q_scale = false;

    template <int VEC>
    __device__ __forceinline__ static void apply_q_scale(
        float (&)[VEC], const LoaderTensors&) {}

    // The fast path requires each lane's slice to start byte-aligned
    // (bit offset tx*VEC*BW divisible by 8 for every lane).
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr bool raw_prefetch_ok()
    {
        return (VEC * K_BW) % 8 == 0 && (VEC * V_BW) % 8 == 0 && VEC <= 8;
    }

    template <int K_BW, int V_BW, int VEC>
    struct RawKV {
        alignas(16) uint8_t kb[tq_raw_cont_bytes<K_BW, VEC>()];
        alignas(16) uint8_t vb[tq_raw_cont_bytes<V_BW, VEC>()];
        float k_nm, v_nm;
    };

    template <int K_BW, int V_BW, int VEC>
    __device__ __forceinline__ static void fetch_kv_raw(
        RawKV<K_BW, V_BW, VEC>& raw,
        const uint8_t* __restrict__ cache,
        int pidx, int64_t page_stride, int entry, int64_t token_stride,
        int kv_head_idx, int tx, const LoaderTensors& lt)
    {
        if (lane_past_row<VEC>(tx)) return;  // stages zeros (store_kv_smem_from_raw)
        const uint8_t* token_base =
            cache + tq_slot_offset(pidx, page_stride, entry, token_stride);
        const int nrel = -entry * lt.norm_pull;
        const uint8_t* k_pp = token_base + lt.k_packed_off
                            + kv_head_idx * lt.k_packed_dim
                            + (tx * VEC * K_BW) / 8;
        const uint8_t* v_pp = token_base + lt.v_packed_off
                            + kv_head_idx * lt.v_packed_dim
                            + (tx * VEC * V_BW) / 8;
        raw.k_nm = __bfloat162float(__ldcs(reinterpret_cast<const __nv_bfloat16*>(
            token_base + lt.k_norm_off + nrel + kv_head_idx * 2)));
        raw.v_nm = __bfloat162float(__ldcs(reinterpret_cast<const __nv_bfloat16*>(
            token_base + lt.v_norm_off + nrel + kv_head_idx * 2)));
        // Byte-aligned widths take a single typed container load; the
        // sub-byte widths start at an arbitrary byte and must stay on the
        // alignment-free copy. See tq_raw_cont_aligned in _turbo_attn_decode_core.cuh.
        if constexpr (tq_raw_cont_aligned<K_BW, VEC>()) {
            tq_load_raw_cont<tq_raw_cont_bytes<K_BW, VEC>(), true>(raw.kb, k_pp);
        } else {
            __builtin_memcpy(raw.kb, k_pp, sizeof(raw.kb));
        }
        if constexpr (tq_raw_cont_aligned<V_BW, VEC>()) {
            tq_load_raw_cont<tq_raw_cont_bytes<V_BW, VEC>(), true>(raw.vb, v_pp);
        } else {
            __builtin_memcpy(raw.vb, v_pp, sizeof(raw.vb));
        }
    }

    template <int K_BW, int V_BW, int VEC, typename SmemT>
    __device__ __forceinline__ static void store_kv_smem_from_raw(
        SmemT* k_smem_row, SmemT* v_smem_row, int tx,
        const RawKV<K_BW, V_BW, VEC>& raw,
        const float* codec_smem, const LoaderTensors& lt)
    {
        if (lane_past_row<VEC>(tx)) {
            tq_zero_smem_slice<VEC>(k_smem_row, tx);
            tq_zero_smem_slice<VEC>(v_smem_row, tx);
            return;
        }
        constexpr int N_K_CENT = tq_cent_smem_floats<K_BW, (VQ_MODE_K != 0)>();
        const float* k_cent = codec_smem;
        const float* v_cent = codec_smem + N_K_CENT;
        float lk[VEC], lv[VEC];
        if (lt.vec_dequant != 0) {
            tq_unpack_vec<K_BW, VEC, (VQ_MODE_K != 0)>(lk, raw.kb, 0, k_cent, raw.k_nm);
            tq_unpack_vec<V_BW, VEC, (VQ_MODE_V != 0)>(lv, raw.vb, 0, v_cent, raw.v_nm);
        } else {
            // Scalar uniform fallback (TKV_VEC_DEQUANT=0). The register-
            // staged container starts at element 0 of the lane's slice.
            tq_unpack_scalar_vec<K_BW, VEC, (VQ_MODE_K != 0)>(
                lk, raw.kb, 0, k_cent, raw.k_nm);
            tq_unpack_scalar_vec<V_BW, VEC, (VQ_MODE_V != 0)>(
                lv, raw.vb, 0, v_cent, raw.v_nm);
        }
        tq_store_smem_vec<VEC>(k_smem_row + tx * VEC, lk);
        tq_store_smem_vec<VEC>(v_smem_row + tx * VEC, lv);
    }

    // One side of store_kv_smem_from_raw, the same arithmetic: the
    // tensor-core body (_turbo_attn_decode_mma.cuh) stages K and V of a
    // sub-tile through one buffer, V after Q.K^T has read K.
    template <bool IS_V, int K_BW, int V_BW, int VEC, typename SmemT>
    __device__ __forceinline__ static void store_side_smem_from_raw(
        SmemT* smem_row, int tx, const RawKV<K_BW, V_BW, VEC>& raw,
        const float* codec_smem, const LoaderTensors& lt)
    {
        if (lane_past_row<VEC>(tx)) {
            tq_zero_smem_slice<VEC>(smem_row, tx);
            return;
        }
        constexpr int N_K_CENT = tq_cent_smem_floats<K_BW, (VQ_MODE_K != 0)>();
        constexpr int BW = IS_V ? V_BW : K_BW;
        constexpr bool VQ = IS_V ? (VQ_MODE_V != 0) : (VQ_MODE_K != 0);
        const float* cent = IS_V ? codec_smem + N_K_CENT : codec_smem;
        const uint8_t* bytes = IS_V ? raw.vb : raw.kb;
        const float nm = IS_V ? raw.v_nm : raw.k_nm;
        float l[VEC];
        if (lt.vec_dequant != 0)
            tq_unpack_vec<BW, VEC, VQ>(l, bytes, 0, cent, nm);
        else
            tq_unpack_scalar_vec<BW, VEC, VQ>(l, bytes, 0, cent, nm);
        tq_store_smem_vec<VEC>(smem_row + tx * VEC, l);
    }

    // ── Asynchronous row staging ─────────────────────────────────────
    // A token's K and V code rows for one head and its two norm words,
    // copied into SMEM with cp.async, so a walk keeps several tiles of loads
    // in flight without holding them in registers: the bytes in flight, not
    // the instructions issued, set the decode's DRAM rate, and a register
    // prefetch buys depth only with registers, which cost resident warps.
    // The dequant reads the row back through store_side_smem_from_raw, the
    // same arithmetic on the same bytes as the register path.
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr int async_code_bytes(bool v)
    {
        // A staged row's span: 32 lanes x VEC codes of the side's width. An
        // exact head's copy fills its row_bytes of it; the rest is zero
        // (zero_async_row_tails).
        return 4 * VEC * (v ? V_BW : K_BW);
    }

    // Whether a lane's slice of a landed row reads as one typed container
    // (the register prefetch's layout, store_side_smem_from_raw); other
    // widths unpack the row by bit offset, as the SIMT path reads the cache.
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr bool async_lane_raw()
    {
        return raw_prefetch_ok<K_BW, V_BW, VEC>()
            && tq_raw_cont_aligned<K_BW, VEC>() && tq_raw_cont_aligned<V_BW, VEC>();
    }

    // Copy width of a row's code bytes: 16-byte chunks where both rows are
    // whole chunks, else 8 (head_dim 64 at an odd width: 24/40/56-byte
    // rows), else 4 (an exact head's u32-word rows), so any packed width
    // stages without padding the slot.
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr int async_chunk()
    {
        constexpr int kb = row_bytes<K_BW, VEC>(), vb = row_bytes<V_BW, VEC>();
        return kb % 16 == 0 && vb % 16 == 0 ? 16 : (kb % 8 == 0 && vb % 8 == 0 ? 8 : 4);
    }

    // Whether rows stage asynchronously. The launcher checks the cache
    // layout's alignment (offsets and rows on async_chunk) at run time.
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr bool async_row_ok()
    {
        return VEC <= 8
            && async_code_bytes<K_BW, V_BW, VEC>(false) % 8 == 0
            && async_code_bytes<K_BW, V_BW, VEC>(true) % 8 == 0;
    }

    // SMEM bytes of one staged row: K codes, V codes, K and V norm words,
    // rounded to 16 so the next row's chunks stay aligned.
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr int async_row_bytes()
    {
        return (async_code_bytes<K_BW, V_BW, VEC>(false)
                + async_code_bytes<K_BW, V_BW, VEC>(true) + 8 + 15) / 16 * 16;
    }

    // Code-chunk copies in a row; its K and V norm words are two more.
    template <int K_BW, int V_BW, int VEC>
    __device__ __host__ static constexpr int async_code_chunks()
    {
        return (row_bytes<K_BW, VEC>() + row_bytes<V_BW, VEC>()) / async_chunk<K_BW, V_BW, VEC>();
    }

    // Zero the parts of `rows` staged rows (async_row_bytes apart, from
    // `dst`) that an exact head's copies never write, spread over `n` lanes
    // of which this is `lane`; the caller orders it before the first read.
    // Rows reused for every sub-tile keep them zero, so it runs once.
    template <int K_BW, int V_BW, int VEC>
    __device__ __forceinline__ static void zero_async_row_tails(
        uint8_t* dst, int rows, int lane, int n)
    {
        if constexpr (exact_head<VEC>()) {
            constexpr int KB = async_code_bytes<K_BW, V_BW, VEC>(false);
            constexpr int VB = async_code_bytes<K_BW, V_BW, VEC>(true);
            constexpr int KT = (KB - row_bytes<K_BW, VEC>()) / 4;
            constexpr int VT = (VB - row_bytes<V_BW, VEC>()) / 4;
            constexpr int RB = async_row_bytes<K_BW, V_BW, VEC>();
            for (int i = lane; i < rows * (KT + VT); i += n) {
                const int r = i / (KT + VT), w = i % (KT + VT);
                const int off = w < KT ? row_bytes<K_BW, VEC>() + 4 * w
                                       : KB + row_bytes<V_BW, VEC>() + 4 * (w - KT);
                *reinterpret_cast<uint32_t*>(dst + r * RB + off) = 0u;
            }
        } else {
            (void)dst; (void)rows; (void)lane; (void)n;
        }
    }

    // Copy `i` of one token's row (async_code_chunks() code chunks, then the
    // K and V norm words). A norm word holds the bf16 norms of an even/odd
    // head pair; the stage below picks this head's half. `entry` is the
    // token's page entry (its norms' place in a page tail).
    template <int K_BW, int V_BW, int VEC>
    __device__ __forceinline__ static void issue_async_copy(
        uint8_t* dst, const uint8_t* token_base, int entry, int kv_head_idx, int i,
        const LoaderTensors& lt)
    {
        constexpr int CH = async_chunk<K_BW, V_BW, VEC>();
        constexpr int KB = async_code_bytes<K_BW, V_BW, VEC>(false);
        constexpr int VB = async_code_bytes<K_BW, V_BW, VEC>(true);
        constexpr int KC = row_bytes<K_BW, VEC>() / CH;
        constexpr int VC = row_bytes<V_BW, VEC>() / CH;
        if (i < KC)
            tq_mma::cp_async_bytes<CH>(dst + i * CH,
                          token_base + lt.k_packed_off + kv_head_idx * lt.k_packed_dim + i * CH);
        else if (i < KC + VC)
            tq_mma::cp_async_bytes<CH>(dst + KB + (i - KC) * CH,
                          token_base + lt.v_packed_off + kv_head_idx * lt.v_packed_dim
                              + (i - KC) * CH);
        else
            tq_mma::cp_async4(dst + KB + VB + (i - KC - VC) * 4,
                         token_base + (i == KC + VC ? lt.k_norm_off : lt.v_norm_off)
                             - entry * lt.norm_pull + (kv_head_idx & ~1) * 2);
    }

    // Copy `i`'s place in a staged row and its source's offset: a code
    // chunk's from the token's slot, a norm word's from the slot less
    // entry * norm_pull (issue_async_copy's bytes). Neither depends on the
    // token, so a walk whose lanes copy the same chunk of every row they
    // copy computes them once and adds each row's slot.
    template <int K_BW, int V_BW, int VEC>
    __device__ __forceinline__ static int async_copy_dst(int i)
    {
        constexpr int CH = async_chunk<K_BW, V_BW, VEC>();
        constexpr int KB = async_code_bytes<K_BW, V_BW, VEC>(false);
        constexpr int VB = async_code_bytes<K_BW, V_BW, VEC>(true);
        constexpr int KC = row_bytes<K_BW, VEC>() / CH;
        constexpr int VC = row_bytes<V_BW, VEC>() / CH;
        return i < KC ? i * CH : (i < KC + VC ? KB + (i - KC) * CH : KB + VB + (i - KC - VC) * 4);
    }
    template <int K_BW, int V_BW, int VEC>
    __device__ __forceinline__ static int async_copy_src(int i, int kv_head_idx,
                                                         const LoaderTensors& lt)
    {
        constexpr int CH = async_chunk<K_BW, V_BW, VEC>();
        constexpr int KC = row_bytes<K_BW, VEC>() / CH;
        constexpr int VC = row_bytes<V_BW, VEC>() / CH;
        return i < KC ? lt.k_packed_off + kv_head_idx * lt.k_packed_dim + i * CH
             : i < KC + VC ? lt.v_packed_off + kv_head_idx * lt.v_packed_dim + (i - KC) * CH
             : (i == KC + VC ? lt.k_norm_off : lt.v_norm_off) + (kv_head_idx & ~1) * 2;
    }

    // Issue the copies of one token's row, spread over `group` lanes of
    // which this is `lane`.
    template <int K_BW, int V_BW, int VEC>
    __device__ __forceinline__ static void issue_async_row(
        uint8_t* dst, const uint8_t* token_base, int entry, int kv_head_idx,
        int lane, int group, const LoaderTensors& lt)
    {
        for (int i = lane; i < async_code_chunks<K_BW, V_BW, VEC>() + 2; i += group)
            issue_async_copy<K_BW, V_BW, VEC>(dst, token_base, entry, kv_head_idx, i, lt);
    }

    // One side of a landed row into a SMEM tile row (lane tx's slice).
    template <bool IS_V, int K_BW, int V_BW, int VEC, typename SmemT>
    __device__ __forceinline__ static void store_side_from_async_row(
        SmemT* smem_row, int tx, const uint8_t* src, int kv_head_idx,
        const float* codec_smem, const LoaderTensors& lt)
    {
        if (lane_past_row<VEC>(tx)) {
            tq_zero_smem_slice<VEC>(smem_row, tx);
            return;
        }
        constexpr int KB = async_code_bytes<K_BW, V_BW, VEC>(false);
        constexpr int VB = async_code_bytes<K_BW, V_BW, VEC>(true);
        const uint32_t word = *reinterpret_cast<const uint32_t*>(src + KB + VB + (IS_V ? 4 : 0));
        const uint16_t nb = (uint16_t)(word >> ((kv_head_idx & 1) * 16));
        const float nm = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&nb));
        if constexpr (async_lane_raw<K_BW, V_BW, VEC>()) {
            RawKV<K_BW, V_BW, VEC> raw;
            if constexpr (IS_V)
                tq_load_raw_cont<tq_raw_cont_bytes<V_BW, VEC>()>(
                    raw.vb, src + KB + tx * tq_raw_cont_bytes<V_BW, VEC>());
            else
                tq_load_raw_cont<tq_raw_cont_bytes<K_BW, VEC>()>(
                    raw.kb, src + tx * tq_raw_cont_bytes<K_BW, VEC>());
            raw.k_nm = nm;
            raw.v_nm = nm;
            store_side_smem_from_raw<IS_V, K_BW, V_BW, VEC>(smem_row, tx, raw, codec_smem, lt);
        } else {
            store_side_by_offset<IS_V, K_BW, V_BW, VEC>(
                smem_row, tx, src + (IS_V ? KB : 0), nm, codec_smem, lt);
        }
    }

    // One side of a code row read by bit offset (tx * VEC codes in): the
    // SIMT path's unpack (tq_load_tq_to_smem_vec) on the same bytes, for
    // widths whose lane slices are not typed containers.
    template <bool IS_V, int K_BW, int V_BW, int VEC, typename SmemT>
    __device__ __forceinline__ static void store_side_by_offset(
        SmemT* smem_row, int tx, const uint8_t* codes, float nm,
        const float* codec_smem, const LoaderTensors& lt)
    {
        if (lane_past_row<VEC>(tx)) {
            tq_zero_smem_slice<VEC>(smem_row, tx);
            return;
        }
        constexpr int N_K_CENT = tq_cent_smem_floats<K_BW, (VQ_MODE_K != 0)>();
        constexpr int BW = IS_V ? V_BW : K_BW;
        constexpr bool VQ = IS_V ? (VQ_MODE_V != 0) : (VQ_MODE_K != 0);
        const float* cent = IS_V ? codec_smem + N_K_CENT : codec_smem;
        // Eight codes a lane unpack four at a time: each value is its own
        // entry x norm, so halves give the same bits, and the head_dim 256
        // body's registers stay clear of a spill.
        constexpr int H = VEC == 8 ? 4 : VEC;
        #pragma unroll 1
        for (int h = 0; h < VEC; h += H) {
            float l[H];
            if (lt.vec_dequant != 0)
                tq_unpack_vec<BW, H, VQ>(l, codes, tx * VEC + h, cent, nm);
            else
                tq_unpack_scalar_vec<BW, H, VQ>(l, codes, tx * VEC + h, cent, nm);
            tq_store_smem_vec<H>(smem_row + tx * VEC + h, l);
        }
    }

    // One side of a token's codes straight from the cache (the ring zone's
    // miss path): the register prefetch where lane slices are containers,
    // else the bit-offset unpack.
    template <bool IS_V, int K_BW, int V_BW, int VEC, typename SmemT>
    __device__ __forceinline__ static void store_side_from_cache(
        SmemT* smem_row, int tx, const uint8_t* __restrict__ cache,
        int pidx, int64_t page_stride, int entry, int64_t token_stride,
        int kv_head_idx, const float* codec_smem, const LoaderTensors& lt)
    {
        if constexpr (async_lane_raw<K_BW, V_BW, VEC>()) {
            RawKV<K_BW, V_BW, VEC> raw;
            fetch_kv_raw<K_BW, V_BW, VEC>(
                raw, cache, pidx, page_stride, entry, token_stride, kv_head_idx, tx, lt);
            store_side_smem_from_raw<IS_V, K_BW, V_BW, VEC>(smem_row, tx, raw, codec_smem, lt);
        } else {
            const uint8_t* token_base =
                cache + tq_slot_offset(pidx, page_stride, entry, token_stride);
            const uint8_t* codes = token_base
                + (IS_V ? lt.v_packed_off + kv_head_idx * lt.v_packed_dim
                        : lt.k_packed_off + kv_head_idx * lt.k_packed_dim);
            const float nm = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(
                token_base + (IS_V ? lt.v_norm_off : lt.k_norm_off) - entry * lt.norm_pull
                + kv_head_idx * 2));
            store_side_by_offset<IS_V, K_BW, V_BW, VEC>(smem_row, tx, codes, nm, codec_smem, lt);
        }
    }

    // Dequant K + V for one (token, kv_head) into a SMEM tile row.
    // Cooperative path: thread-tx writes lane VEC of the row.
    template <int K_BW, int V_BW, int VEC>
    __device__ __forceinline__ static void fill_kv_smem_pair(
        SmemDtype* k_smem_row, SmemDtype* v_smem_row, int tx,
        const uint8_t* __restrict__ cache,
        int pidx, int64_t page_stride, int entry, int64_t token_stride,
        int kv_head_idx, int head_dim,
        const float* codec_smem, const LoaderTensors& lt)
    {
        if (lane_past_row<VEC>(tx)) {
            tq_zero_smem_slice<VEC>(k_smem_row, tx);
            tq_zero_smem_slice<VEC>(v_smem_row, tx);
            return;
        }
        constexpr int N_K_CENT = tq_cent_smem_floats<K_BW, (VQ_MODE_K != 0)>();
        const float* k_cent_smem = codec_smem;
        const float* v_cent_smem = codec_smem + N_K_CENT;
        tq_dequant_kv_pair<K_BW, V_BW, VEC, (VQ_MODE_K != 0), (VQ_MODE_V != 0)>(
            k_smem_row, v_smem_row, tx, cache,
            pidx, page_stride, entry, token_stride,
            lt.k_packed_off, lt.k_norm_off - entry * lt.norm_pull,
            lt.v_packed_off, lt.v_norm_off - entry * lt.norm_pull,
            kv_head_idx, lt.k_packed_dim, lt.v_packed_dim,
            k_cent_smem, v_cent_smem, head_dim,
            lt.vec_dequant != 0);
    }
};
