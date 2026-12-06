// SPDX-License-Identifier: Apache-2.0
#pragma once

// The current compact K4V4 producer. The scheduler requests a stage, then
// consumes per-warp logical K/V fragments plus their FP32 factors. This is
// the boundary at which a future producer can prepare ring and archive
// operands into one layout, without changing the online attention walk.
// For this refactor the existing cp.async schedule and ring handling are
// deliberately preserved; no new buffer, scan or arithmetic is introduced.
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
        return lt.ring_q != nullptr ? first_causal - lt.ring_w : 0x7fffffff;
#else
        return 0x7fffffff;
#endif
    }

    __device__ __forceinline__ static void issue_row(
        const Tensors& lt, const uint8_t* cache, const int32_t* page_indices,
        int page_size, int64_t page_stride, int64_t token_stride,
        int p_start, int t, int split_start, int split_end, int ring_win,
        int kvh, int part, int parts, uint8_t* dst, int* ring_indices, int row)
    {
        int ri = -1;
        if (t >= split_start && t < split_end) {
            int pidx, entry;
            tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
#if TQ_RING
            if (t >= ring_win)
                ri = (int)Loader::ring_entry(lt, (int64_t)pidx * page_size + entry);
#endif
            if (ri < 0)
                Loader::template issue_async_row<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                    dst, cache + tq_slot_offset(pidx, page_stride, entry, token_stride), entry,
                    kvh, part, parts, lt);
        }
#if TQ_RING
        if (part == 0) ring_indices[row] = ri;
#endif
    }

    __device__ __forceinline__ static float norm_of(
        const uint8_t* row, int side_off, int nshift)
    {
        const uint32_t word = *reinterpret_cast<const uint32_t*>(row + Sh::kKB + Sh::kVB + side_off);
        return tq_sk::bf16_bits_to_float((word >> nshift) & 0xFFFFu);
    }

    // Per-lane handles for one logical tile. Keep V code words live across
    // the producer-stage release; do not retain/expand a second KV tile.
    struct Tile {
        static constexpr int kVW = Sh::kNJ / 4;
        const uint8_t* ka;
        const uint8_t* kb;
        float nk0, nk1;
        uint32_t vc[4][kVW];
        float nv[4];
#if TQ_RING
        const int8_t* rka;
        const int8_t* rkb;
        int vri[4];
        bool zone;
#endif

        __device__ __forceinline__ void load(
            const Tensors& lt, const uint8_t* st, const int* ri, int g, int qd,
            int sl, int kvh, int num_kv_heads, int head_dim, float tsc_k, float tsc_v,
            int nshift, int vbyte, int koff)
        {
            const uint8_t* ra = st + g * Sh::kRowB;
            const uint8_t* rb = st + (g + 8) * Sh::kRowB;
#if TQ_RING
            const int ri_a = ri[g], ri_b = ri[g + 8];
            #pragma unroll
            for (int k = 0; k < 4; ++k) vri[k] = ri[2 * qd + (k & 1) + 8 * (k >> 1)];
            zone = __any_sync(
                tq_mma::kFull, ri_a >= 0 || ri_b >= 0 || vri[0] >= 0 || vri[1] >= 0 || vri[2] >= 0 || vri[3] >= 0);
#endif
            nk0 = norm_of(ra, 0, nshift);
            nk1 = norm_of(rb, 0, nshift);
#if TQ_RING
            rka = nullptr;
            rkb = nullptr;
            if (zone) {
                if (ri_a >= 0) {
                    const int64_t rk = (int64_t)ri_a * num_kv_heads + kvh;
                    rka = lt.ring_q + rk * head_dim + sl * Sh::kSlice;
                    nk0 = Ar::ring_factor(__ldg(lt.ring_s + rk), tsc_k);
                }
                if (ri_b >= 0) {
                    const int64_t rk = (int64_t)ri_b * num_kv_heads + kvh;
                    rkb = lt.ring_q + rk * head_dim + sl * Sh::kSlice;
                    nk1 = Ar::ring_factor(__ldg(lt.ring_s + rk), tsc_k);
                }
            }
#endif
            ka = ra + koff;
            kb = rb + koff;
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const uint8_t* row = st + (2 * qd + (k & 1) + 8 * (k >> 1)) * Sh::kRowB;
                tq_mma::lds_words<kVW, (Sh::kNJ % 16 == 0 ? 16 : (Sh::kNJ % 8 == 0 ? 8 : 4))>(
                    vc[k], row + vbyte);
                nv[k] = norm_of(row, 4, nshift);
#if TQ_RING
                if (zone && vri[k] >= 0)
                    nv[k] = Ar::ring_factor(
                        __ldg(lt.ring_s + ((int64_t)lt.ring_entries + vri[k]) * num_kv_heads + kvh), tsc_v);
#endif
            }
        }

        __device__ __forceinline__ void k_fragment(
            int j, int qd, const Word* tab_k, typename Ar::KFragment& f) const
        {
            f[0] = tab_k[ka[qd + 8 * j]];
            f[1] = tab_k[kb[qd + 8 * j]];
            f[2] = tab_k[ka[qd + 8 * j + 4]];
            f[3] = tab_k[kb[qd + 8 * j + 4]];
#if TQ_RING
            if (zone) {
                if (rka != nullptr) {
                    f[0] = Ar::pack_ring_pair(rka + 16 * j + 2 * qd);
                    f[2] = Ar::pack_ring_pair(rka + 16 * j + 8 + 2 * qd);
                }
                if (rkb != nullptr) {
                    f[1] = Ar::pack_ring_pair(rkb + 16 * j + 2 * qd);
                    f[3] = Ar::pack_ring_pair(rkb + 16 * j + 8 + 2 * qd);
                }
            }
#endif
        }

        __device__ __forceinline__ void v_fragment(
            const Tensors& lt, int jj, int g, int sl, int kvh, int num_kv_heads,
            int head_dim, const Word* tab_v, typename Ar::VFragment& va) const
        {
            Word e[4];
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const uint32_t byte = (vc[k][jj >> 2] >> (8 * (jj & 3))) & 0xFFu;
                e[k] = tab_v[byte];
#if TQ_RING
                if (zone && vri[k] >= 0)
                    e[k] = Ar::pack_ring_pair(lt.ring_q
                                + (((int64_t)lt.ring_entries + vri[k]) * num_kv_heads + kvh) * head_dim
                                + 2 * (g * Sh::kMB + sl * Sh::kNJ + jj));
#endif
            }
            Ar::v_fragment(e, va);
        }
    };
};
