// SPDX-License-Identifier: Apache-2.0
#pragma once

// The compact K4V4 producer. The scheduler requests a stage, then consumes
// per-warp logical K/V fragments plus their FP32 factors. An archival tile
// (every token before the recent ring's window) is one stage of codes; a
// ring-zone tile is two stages, K then V, filled by cp.async ahead of the
// walk like every other stage: s8 ring rows where the ring holds the token,
// codes otherwise. Only ring-zone tiles carry any ring handling.
template <typename Loader, typename Arithmetic, typename Shape>
struct TqSkvCodecProducer {
    using Ar = Arithmetic;
    using Sh = Shape;
    using Word = typename Ar::Word;
    using Tensors = typename Loader::LoaderTensors;

    __device__ __forceinline__ static float2 cent_pair(const float* cent, bool vq, int e)
    {
        if (vq) return make_float2(__ldg(cent + 2 * e), __ldg(cent + 2 * e + 1));
        return make_float2(__ldg(cent + (e & 15)), __ldg(cent + (e >> 4)));
    }

    __device__ __forceinline__ static void prepare_tables(
        const Tensors& lt, int tid, int w, int lane, Word* tab, float* s_tsc)
    {
        constexpr bool kVqK = VQ_MODE_K != 0, kVqV = VQ_MODE_V != 0;
        for (int side = w; side < 2; side += Sh::kWarps) {
            const float* cent = side == 0 ? lt.k_centroids : lt.v_centroids;
            const bool vq = side == 0 ? kVqK : kVqV;
            float mx = 0.0f;
            for (int e = lane; e < 256; e += 32) {
                const float2 c = cent_pair(cent, vq, e);
                mx = fmaxf(mx, fmaxf(fabsf(c.x), fabsf(c.y)));
            }
            #pragma unroll
            for (int o = 16; o > 0; o >>= 1)
                mx = fmaxf(mx, __shfl_xor_sync(tq_mma::kFull, mx, o));
            if (lane == 0) s_tsc[side] = Ar::centroid_scale(mx);
        }
        __syncthreads();
        const float tsc_k = s_tsc[0], tsc_v = s_tsc[1];
        for (int e = tid; e < 512; e += Sh::kThreads) {
            const bool v = e >= 256;
            const float2 c = cent_pair(v ? lt.v_centroids : lt.k_centroids, v ? kVqV : kVqK, e & 255);
            const float s = v ? tsc_v : tsc_k;
            tab[e] = Ar::pack_centroids(c, s);
        }
        // Published by the walk's first group barrier.
    }

    __device__ __forceinline__ static int ring_window(const Tensors& lt, int first_causal)
    {
#if TQ_RING
        return lt.ring_q != nullptr ? (lt.ring_w < 0 ? 0 : first_causal - lt.ring_w) : 0x7fffffff;
#else
        return 0x7fffffff;
#endif
    }

    // The first sub-tile with a token at or after ring_win: the ring zone.
    // Every earlier sub-tile is archival and never looks at the ring.
    __device__ __forceinline__ static int ring_zone_tile(int ring_win)
    {
        return ring_win == 0x7fffffff ? 0x7fffffff : max(ring_win, 0) / Ar::kTokenTile;
    }

    // An archival row: its codes and norms.
    __device__ __forceinline__ static void issue_row(
        const Tensors& lt, const uint8_t* cache, const int32_t* page_indices,
        int page_size, int64_t page_stride, int64_t token_stride,
        int p_start, int t, int split_start, int split_end,
        int kvh, int part, int parts, uint8_t* dst)
    {
        if (t >= split_start && t < split_end) {
            int pidx, entry;
            tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
            Loader::template issue_async_row<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                dst, cache + tq_slot_offset(pidx, page_stride, entry, token_stride), entry,
                kvh, part, parts, lt);
        }
    }

#if TQ_RING
    // A ring-zone sub-tile lands as two pipeline items in two stage slots.
    // Its K item holds, per row, the ring row's s8 K and its scale at byte
    // kD, or (not in the ring) the row's codes and norms as an archival row.
    // Its V item holds a ring row's s8 V and scale at the same places. Every
    // copying thread of the row resolves the row and records it in `ri`
    // (the K item's slot); the V item reads it back from the same thread.
    __device__ __forceinline__ static void issue_zone_row(
        const Tensors& lt, const uint8_t* cache, const int32_t* page_indices,
        int page_size, int64_t page_stride, int64_t token_stride,
        int p_start, int t, int split_start, int split_end, int ring_win,
        int kvh, int num_kv_heads, int head_dim, int part, int parts, bool v_item,
        uint8_t* dst, int* ri_k, int row)
    {
        constexpr int kC = Sh::kD / 16;
        if (!v_item) {
            int ri = -1;
            if (t >= split_start && t < split_end) {
                int pidx, entry;
                tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
                if (t >= ring_win) {
                    if (lt.ring_w < 0 && (page_size & 15) == 0) {
                        const int base = Loader::ring_chunk_base(
                            lt, (int64_t)pidx * page_size + (entry & ~15));
                        ri = base >= 0 ? (base + (entry & 15)) : -1;
                    } else {
                        ri = (int)Loader::ring_entry(lt, (int64_t)pidx * page_size + entry);
                    }
                }
                if (ri >= 0) {
                    const int64_t rk = (int64_t)ri * num_kv_heads + kvh;
                    for (int i = part; i < kC + 1; i += parts) {
                        if (i < kC) tq_mma::cp_async16(dst + i * 16, lt.ring_q + rk * head_dim + i * 16);
                        else tq_mma::cp_async4(dst + Sh::kD, lt.ring_s + rk);
                    }
                } else {
                    Loader::template issue_async_row<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                        dst, cache + tq_slot_offset(pidx, page_stride, entry, token_stride), entry,
                        kvh, part, parts, lt);
                }
            }
            ri_k[row] = ri;
        } else {
            const int ri = ri_k[row];
            if (ri >= 0) {
                const int64_t rv = ((int64_t)lt.ring_entries + ri) * num_kv_heads + kvh;
                for (int i = part; i < kC + 1; i += parts) {
                    if (i < kC) tq_mma::cp_async16(dst + i * 16, lt.ring_q + rv * head_dim + i * 16);
                    else tq_mma::cp_async4(dst + Sh::kD, lt.ring_s + rv);
                }
            }
        }
    }
#endif

    __device__ __forceinline__ static float norm_of(
        const uint8_t* row, int side_off, int nshift)
    {
        const uint32_t word = *reinterpret_cast<const uint32_t*>(row + Sh::kKB + Sh::kVB + side_off);
        return tq_sk::bf16_bits_to_float((word >> nshift) & 0xFFFFu);
    }

    __device__ __forceinline__ static int v_row(int qd, int k)
    {
        return 2 * qd + (k & 1) + 8 * (k >> 1);
    }

    // Per-lane handles for one archival tile. Keep V code words live across
    // the producer-stage release; do not retain/expand a second KV tile.
    struct Tile {
        static constexpr int kVW = Sh::kNJ / 4;
        const uint8_t* ka;
        const uint8_t* kb;
        float nk0, nk1;
        uint32_t vc[4][kVW];
        float nv[4];

        __device__ __forceinline__ void load(
            const uint8_t* st, int g, int qd, int nshift, int vbyte, int koff)
        {
            const uint8_t* ra = st + g * Sh::kRowB;
            const uint8_t* rb = st + (g + 8) * Sh::kRowB;
            nk0 = norm_of(ra, 0, nshift);
            nk1 = norm_of(rb, 0, nshift);
            ka = ra + koff;
            kb = rb + koff;
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const uint8_t* row = st + v_row(qd, k) * Sh::kRowB;
                tq_mma::lds_words<kVW, (Sh::kNJ % 16 == 0 ? 16 : (Sh::kNJ % 8 == 0 ? 8 : 4))>(
                    vc[k], row + vbyte);
                nv[k] = norm_of(row, 4, nshift);
            }
        }

        // The V factors are known at load.
        __device__ __forceinline__ void load_late(float, int) {}

        __device__ __forceinline__ void k_fragment(
            int j, int qd, const Word* tab_k, typename Ar::KFragment& f) const
        {
            f[0] = Ar::template k_code_word<0>(tab_k, ka, j, qd);
            f[1] = Ar::template k_code_word<0>(tab_k, kb, j, qd);
            f[2] = Ar::template k_code_word<1>(tab_k, ka, j, qd);
            f[3] = Ar::template k_code_word<1>(tab_k, kb, j, qd);
        }

        __device__ __forceinline__ void v_fragment(
            int jj, int, const Word* tab_v, typename Ar::VFragment& va) const
        {
            Word e[4];
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const uint32_t byte = (vc[k][jj >> 2] >> (8 * (jj & 3))) & 0xFFu;
                e[k] = tab_v[byte];
            }
            Ar::v_fragment(e, va);
        }
    };

#if TQ_RING
    // Unified 1-item comb_c16_s producer (ring_w < 0, page_size % 16 == 0):
    // Issues archival cp.async unconditionally (ZERO stall on ring_map for the 95%
    // pure-code tiles!), while a single thread (row == 0 && part == 0) probes
    // ring_chunk_base in parallel and records base in ri_k[0].
    __device__ __forceinline__ static void issue_comb_row(
        const Tensors& lt, const uint8_t* cache, const int32_t* page_indices,
        int page_size, int64_t page_stride, int64_t token_stride,
        int p_start, int t, int split_start, int split_end,
        int kvh, int num_kv_heads, int head_dim, int part, int parts,
        uint8_t* dst, int* ri_k, int row)
    {
        (void)num_kv_heads;
        (void)head_dim;
        int base = -1;
        if (t >= split_start && t < split_end) {
            int pidx, entry;
            tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
            Loader::template issue_async_row<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                dst, cache + tq_slot_offset(pidx, page_stride, entry, token_stride), entry,
                kvh, part, parts, lt);
            if (row == 0 && part == 0)
                base = Loader::ring_chunk_base(lt, (int64_t)pidx * page_size + (entry & ~15));
        }
        if (row == 0 && part == 0) ri_k[0] = base;
    }

    // Pure-s8 16-chunk tile for comb_c16_s hits (~5% of tiles): reads K and V
    // directly from contiguous ring_q/ring_s via vectorized LDG, so archival tiles
    // never wait on ring_map before issuing cp.async.
    struct CombS8Tile {
        static constexpr int kVWords = (2 * Sh::kNJ) / 4;
        const int8_t* rka;
        const int8_t* rkb;
        float nk0, nk1;
        const int8_t* vptr[4];
        uint32_t vreg[4][kVWords];
        float nv[4];

        __device__ __forceinline__ void load(
            const uint8_t*, int base, const Tensors& lt,
            int kvh, int num_kv_heads, int head_dim,
            int g, int qd, int sl, float tsc_k, float tsc_v)
        {
            const int64_t rka_idx = (int64_t)(base + g) * num_kv_heads + kvh;
            const int64_t rkb_idx = (int64_t)(base + g + 8) * num_kv_heads + kvh;
            nk0 = Ar::ring_factor(__ldg(lt.ring_s + rka_idx), tsc_k);
            nk1 = Ar::ring_factor(__ldg(lt.ring_s + rkb_idx), tsc_k);
            rka = lt.ring_q + rka_idx * head_dim + sl * Sh::kSlice;
            rkb = lt.ring_q + rkb_idx * head_dim + sl * Sh::kSlice;
            const int vdim = 2 * (g * Sh::kMB + sl * Sh::kNJ);
            const int64_t rows = lt.ring_entries;
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const int64_t rv = (rows + base + v_row(qd, k)) * num_kv_heads + kvh;
                vptr[k] = lt.ring_q + rv * head_dim + vdim;
                nv[k] = Ar::ring_factor(__ldg(lt.ring_s + rv), tsc_v);
            }
        }

        __device__ __forceinline__ void load_late(float, int)
        {
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const uint32_t* p32 = reinterpret_cast<const uint32_t*>(vptr[k]);
                if constexpr (kVWords == 4) {
                    const uint4 v = __ldg(reinterpret_cast<const uint4*>(p32));
                    vreg[k][0] = v.x;
                    vreg[k][1] = v.y;
                    vreg[k][2] = v.z;
                    vreg[k][3] = v.w;
                } else {
                    #pragma unroll
                    for (int w = 0; w < kVWords; ++w) vreg[k][w] = __ldg(p32 + w);
                }
            }
        }

        __device__ __forceinline__ void k_fragment(
            int j, int qd, const Word*, typename Ar::KFragment& f) const
        {
            f[0] = Ar::template k_ring_word<0>(rka, j, qd);
            f[1] = Ar::template k_ring_word<0>(rkb, j, qd);
            f[2] = Ar::template k_ring_word<1>(rka, j, qd);
            f[3] = Ar::template k_ring_word<1>(rkb, j, qd);
        }

        __device__ __forceinline__ void v_fragment(
            int jj, int, const Word*, typename Ar::VFragment& va) const
        {
            Word e[4];
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const uint32_t w = vreg[k][jj >> 1];
                const uint16_t h16 = (uint16_t)(w >> ((jj & 1) * 16));
                e[k] = Ar::pack_ring_pair(reinterpret_cast<const int8_t*>(&h16));
            }
            Ar::v_fragment(e, va);
        }
    };

    // Per-lane handles for one ring-zone tile (issue_zone_row's two slots).
    // A row is a ring row or an archival row; the fragments select per row,
    // so the consumer sees the same fragment and factor interface.
    struct ZoneTile {
        static constexpr int kVW = Sh::kNJ / 4;
        const uint8_t* ka;
        const uint8_t* kb;
        const int8_t* rka;
        const int8_t* rkb;
        bool ring_a, ring_b;
        float nk0, nk1;
        uint32_t vc[4][kVW];
        float nv[4];
        int vri[4];
        const uint8_t* stv;
        int vdim;

        __device__ __forceinline__ void load(
            const uint8_t* st, const uint8_t* st_v, const int* ri, const Tensors& lt,
            int g, int qd, int sl, int nshift, int vbyte, int koff, float tsc_k)
        {
            (void)lt;
            const uint8_t* ra = st + g * Sh::kRowB;
            const uint8_t* rb = st + (g + 8) * Sh::kRowB;
            ring_a = ri[g] >= 0;
            ring_b = ri[g + 8] >= 0;
            nk0 = ring_a ? Ar::ring_factor(*reinterpret_cast<const float*>(ra + Sh::kD), tsc_k)
                         : norm_of(ra, 0, nshift);
            nk1 = ring_b ? Ar::ring_factor(*reinterpret_cast<const float*>(rb + Sh::kD), tsc_k)
                         : norm_of(rb, 0, nshift);
            ka = ra + koff;
            kb = rb + koff;
            rka = reinterpret_cast<const int8_t*>(ra) + sl * Sh::kSlice;
            rkb = reinterpret_cast<const int8_t*>(rb) + sl * Sh::kSlice;
            stv = st_v;
            vdim = 2 * (g * Sh::kMB + sl * Sh::kNJ);
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const uint8_t* row = st + v_row(qd, k) * Sh::kRowB;
                vri[k] = ri[v_row(qd, k)];
                tq_mma::lds_words<kVW, (Sh::kNJ % 16 == 0 ? 16 : (Sh::kNJ % 8 == 0 ? 8 : 4))>(
                    vc[k], row + vbyte);
                nv[k] = norm_of(row, 4, nshift);
            }
        }

        // A ring row's V scale is in the V item, landed by the release.
        __device__ __forceinline__ void load_late(float tsc_v, int qd)
        {
            #pragma unroll
            for (int k = 0; k < 4; ++k)
                if (vri[k] >= 0)
                    nv[k] = Ar::ring_factor(
                        *reinterpret_cast<const float*>(stv + v_row(qd, k) * Sh::kRowB + Sh::kD), tsc_v);
        }

        __device__ __forceinline__ void k_fragment(
            int j, int qd, const Word* tab_k, typename Ar::KFragment& f) const
        {
            const Word a0 = Ar::template k_code_word<0>(tab_k, ka, j, qd);
            const Word b0 = Ar::template k_code_word<0>(tab_k, kb, j, qd);
            const Word a1 = Ar::template k_code_word<1>(tab_k, ka, j, qd);
            const Word b1 = Ar::template k_code_word<1>(tab_k, kb, j, qd);
            f[0] = ring_a ? Ar::template k_ring_word<0>(rka, j, qd) : a0;
            f[1] = ring_b ? Ar::template k_ring_word<0>(rkb, j, qd) : b0;
            f[2] = ring_a ? Ar::template k_ring_word<1>(rka, j, qd) : a1;
            f[3] = ring_b ? Ar::template k_ring_word<1>(rkb, j, qd) : b1;
        }

        __device__ __forceinline__ void v_fragment(
            int jj, int qd, const Word* tab_v, typename Ar::VFragment& va) const
        {
            Word e[4];
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const uint32_t byte = (vc[k][jj >> 2] >> (8 * (jj & 3))) & 0xFFu;
                const Word w = tab_v[byte];
                e[k] = vri[k] >= 0
                    ? Ar::pack_ring_pair(reinterpret_cast<const int8_t*>(stv + v_row(qd, k) * Sh::kRowB)
                                         + vdim + 2 * jj)
                    : w;
            }
            Ar::v_fragment(e, va);
        }
    };
#endif
};
