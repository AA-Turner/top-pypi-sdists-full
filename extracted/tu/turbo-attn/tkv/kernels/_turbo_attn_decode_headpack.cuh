// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Head-packed phase-1 split-K decode for the TKV codec loader.
//
// Included by `_turbo_attn_decode.cu` after its compile-time constants
// (BDX, BDY, VEC_SIZE, TILE_TOKENS, K_BIT_WIDTH, V_BIT_WIDTH, ...) and after
// `tq_decode_unified_splitk_kernel`, whose single-token output this kernel
// reproduces bit for bit.
//
// WHY. `tq_decode_unified_splitk_kernel` gives each of a KV head's GQA query
// heads its own warp, and every warp walks the same tile: it reloads and
// reconverts every staged K/V element, reduces every score over the warp
// and runs the softmax bookkeeping once per head. At a large GQA group over a
// short packed slot that per-head work, not DRAM, is what the kernel is
// bound by. Here one warp owns ONE split of one (batch, kv_head) for ALL of
// its query heads: each lane dequantises its own VEC dims of each token once,
// in registers, and reuses them for every head.
//
// BIT-IDENTITY. For the same (num_splits, TILE_TOKENS) every quantity is the
// float the unified kernel computes, in the same order:
//   * K/V: the same dequant (`tq_unpack_vec` / `tq_unpack_scalar_vec` over
//     the slot's bytes), narrowed to
//     the SMEM tile's fp16 and widened back exactly as the SMEM staging does;
//   * scores: the same per-lane partial (`tq_dot_lane`) reduced by
//     `tq_dot_reduce_scatter`, whose sum is the warp butterfly's;
//   * the tile max is an fmaxf fold (exact in any order), and the rescale,
//     weight and accumulate are `tq_softmax_tile_rescale` /
//     `__expf(score - m_state)` / `tq_softmax_tile_accum_p` over the tile's
//     tokens in ascending order;
//   * the split boundaries and the TILE_TOKENS-aligned tile anchors are the
//     unified kernel's, so phase 2 merges the same partials.
// tests/kernels/test_decode_headpack_parity.py holds the two kernels to
// equal bits on real cache bytes.
#pragma once

// A reduce chunk is BDX / BDY tokens: BDY heads x that many tokens is one
// value per lane, so one reduce-scatter completes a chunk's scores.
#if TQ_HEADPACK
static_assert(BDY >= 1 && BDY <= BDX && (BDY & (BDY - 1)) == 0,
              "head-packed decode needs a power-of-two GQA group of at most 32");
static constexpr int HP_CHUNK = BDX / BDY;
static_assert(TILE_TOKENS % HP_CHUNK == 0,
              "head-packed decode needs TILE_TOKENS to be a whole number of reduce chunks");
static constexpr int HP_NCHUNK = TILE_TOKENS / HP_CHUNK;
// Warps per CTA. Each warp is an independent split, so this only sets how
// many splits share one load of the codebook into SMEM.
static constexpr int HP_WARPS = 4;

template <typename RangePolicy>
__global__ void __launch_bounds__(HP_WARPS * BDX, 1)
tq_decode_headpack_splitk_kernel(
    const TqIoDtype* __restrict__ q,
    const uint8_t*       __restrict__ cache,
    typename TkvDecodeLoader::LoaderTensors loader_tensors,
    const int32_t*       __restrict__ page_indices,
    const int32_t*       __restrict__ page_indptr,
    const int32_t*       __restrict__ last_page_len,
    float*               __restrict__ partial_o,
    float*               __restrict__ partial_lse,
    const int64_t token_stride, const int64_t page_stride,
    const int num_kv_heads, const int page_size,
    const int q_stride_n, const int q_stride_h,
    const int num_splits, const int num_warps_total,
    const int o_stride_batch, const int o_stride_split,
    const int o_stride_head,
    const int lse_stride_batch, const int lse_stride_split,
    const int lse_stride_head,
    const int sliding_window,
    const float*  __restrict__ q_prescale)
{
    using Loader = TkvDecodeLoader;
    const int tx = threadIdx.x;
    const int wy = threadIdx.y;

    extern __shared__ __align__(128) uint8_t smem_raw[];  // cp.async stage phase, see _turbo_attn_decode.cu
    float* codec_smem = reinterpret_cast<float*>(smem_raw);
    Loader::template load_codec_smem<K_BIT_WIDTH, V_BIT_WIDTH>(
        codec_smem, loader_tensors, wy * BDX + tx, HP_WARPS * BDX);
    __syncthreads();

    const int gw = blockIdx.x * HP_WARPS + wy;
    if (gw >= num_warps_total) return;

    const int split_idx = gw % num_splits;
    const int tmp2 = gw / num_splits;
    const int kv_head_idx = tmp2 % num_kv_heads;
    const int batch_idx = tmp2 / num_kv_heads;

    const int p_start = page_indptr[batch_idx];
    const int p_end = page_indptr[batch_idx + 1];
    const int num_pages = p_end - p_start;
    const int seq_len = (num_pages > 0)
        ? (num_pages - 1) * page_size + last_page_len[batch_idx] : 0;

    const bool has_sliding = (sliding_window > 0);
    const int sliding_lo = has_sliding ? max(0, seq_len - sliding_window) : 0;
    const int scan_lo = RangePolicy::scan_lo(seq_len, sliding_window, seq_len);
    const int scan_hi = RangePolicy::scan_hi(seq_len, sliding_window);
    const int scan_len = scan_hi - scan_lo;
    const int tokens_per_split = (scan_len > 0)
        ? (scan_len + num_splits - 1) / num_splits : 0;
    const int split_start = scan_lo + split_idx * tokens_per_split;
    const int split_end = (scan_len > 0)
        ? min(split_start + tokens_per_split, scan_hi) : scan_lo;
    const bool is_null = (seq_len == 0) || (scan_len <= 0)
                         || (split_start >= scan_hi)
                         || (split_end <= split_start);

    const int head0 = kv_head_idx * BDY;
    if (is_null) {
        if (tx < BDY) {
            const int lse_off = batch_idx * lse_stride_batch
                              + split_idx * lse_stride_split
                              + (head0 + tx) * lse_stride_head;
            partial_lse[lse_off + 0] = -1e30f;
            partial_lse[lse_off + 1] = 0.0f;
        }
        return;
    }

    constexpr int N_K_CENT_HP = tq_cent_smem_floats<K_BIT_WIDTH, (VQ_MODE_K != 0)>();
    const float* k_cent = codec_smem;
    const float* v_cent = codec_smem + N_K_CENT_HP;

    // Q rows of every head of this KV head, this lane's VEC dims each.
    float q_reg[BDY][VEC_SIZE];
    #pragma unroll
    for (int h = 0; h < BDY; ++h) {
        tq_load_gmem_elem_vec<VEC_SIZE, true>(
            q_reg[h], q + batch_idx * q_stride_n + (head0 + h) * q_stride_h + tx * VEC_SIZE);
#if TQ_FUSE_Q_ROT
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) q_reg[h][i] *= q_prescale[tx * VEC_SIZE + i];
        {
            constexpr int LOG_D =
                (VEC_SIZE == 1) ? 5 :
                (VEC_SIZE == 2) ? 6 :
                (VEC_SIZE == 4) ? 7 :
                (VEC_SIZE == 8) ? 8 :
                (VEC_SIZE == 16) ? 9 : 10;
            tq_q_wht_butterfly<VEC_SIZE, LOG_D>(q_reg[h]);
        }
        {
            const float inv_sqrt_d = rsqrtf((float)(VEC_SIZE * 32));
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i) q_reg[h][i] *= inv_sqrt_d;
        }
#endif
    }

    float o_reg[BDY][VEC_SIZE];
    float m_state[BDY], d_state[BDY];
    #pragma unroll
    for (int h = 0; h < BDY; ++h) {
        m_state[h] = -1e30f;
        d_state[h] = 0.0f;
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) o_reg[h][i] = 0.0f;
    }

    // The head and chunk token this lane holds a score for after a chunk's
    // reduce-scatter (tq_dot_reduce_scatter over BDY * HP_CHUNK = 32 values
    // leaves value `tx` in lane `tx`; value index = head * HP_CHUNK + token).
    const int own_head = tx / HP_CHUNK;
    const int own_tok = tx % HP_CHUNK;

    const int walk_lo = split_start, walk_hi = split_end;
    const int loop_start = (walk_lo / TILE_TOKENS) * TILE_TOKENS;

    #pragma unroll 1
    for (int tile_start = loop_start; tile_start < walk_hi; tile_start += TILE_TOKENS) {
        unsigned int mask = 0u;
        #pragma unroll
        for (int t = 0; t < TILE_TOKENS; ++t) {
            const int abs_t = tile_start + t;
            bool in_range = (abs_t >= walk_lo) && (abs_t < walk_hi);
            if constexpr (RangePolicy::needs_window_mask) {
                if (has_sliding && abs_t < sliding_lo) in_range = false;
            }
            if (in_range) mask |= (1u << t);
        }
        // An all-masked tile is a no-op, as in the unified kernel.
        if (mask == 0u) continue;

        // Every token's slot base; the dequant below reads its bytes
        // straight from global, as the direct SMEM staging does.
        const uint8_t* tok_base[TILE_TOKENS];
        int tok_nrel[TILE_TOKENS];  // norm offset from the slot base (page tail)
        #pragma unroll
        for (int t = 0; t < TILE_TOKENS; ++t) {
            tok_base[t] = cache;
            tok_nrel[t] = 0;
            if (mask & (1u << t)) {
                int pidx, entry;
                tq_compute_page_entry(tile_start + t, p_start, page_size,
                                      page_indices, pidx, entry);
                tok_base[t] = cache + tq_slot_offset(pidx, page_stride, entry, token_stride);
                tok_nrel[t] = -entry * loader_tensors.norm_pull;
            }
        }

        // V stays in its fp16 SMEM-tile form until the accumulate reads it.
        static_assert(VEC_SIZE % 2 == 0, "head-packed decode packs V in half2");
        __half2 v_h[TILE_TOKENS][VEC_SIZE / 2];
        float s_own[HP_NCHUNK];
        #pragma unroll
        for (int c = 0; c < HP_NCHUNK; ++c) {
            float part[BDX];
            #pragma unroll
            for (int j = 0; j < HP_CHUNK; ++j) {
                const int t = c * HP_CHUNK + j;
                float kv[VEC_SIZE], vv[VEC_SIZE];
                if (mask & (1u << t)) {
                    const uint8_t* tb = tok_base[t];
                    const uint8_t* k_pp = tb + loader_tensors.k_packed_off
                                        + kv_head_idx * loader_tensors.k_packed_dim;
                    const uint8_t* v_pp = tb + loader_tensors.v_packed_off
                                        + kv_head_idx * loader_tensors.v_packed_dim;
                    const float k_nm = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(
                        tb + loader_tensors.k_norm_off + tok_nrel[t] + kv_head_idx * 2));
                    const float v_nm = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(
                        tb + loader_tensors.v_norm_off + tok_nrel[t] + kv_head_idx * 2));
                    if (loader_tensors.vec_dequant != 0) {
                        tq_unpack_vec<K_BIT_WIDTH, VEC_SIZE, (VQ_MODE_K != 0)>(
                            kv, k_pp, tx * VEC_SIZE, k_cent, k_nm);
                        tq_unpack_vec<V_BIT_WIDTH, VEC_SIZE, (VQ_MODE_V != 0)>(
                            vv, v_pp, tx * VEC_SIZE, v_cent, v_nm);
                    } else {
                        tq_unpack_scalar_vec<K_BIT_WIDTH, VEC_SIZE, (VQ_MODE_K != 0)>(
                            kv, k_pp, tx * VEC_SIZE, k_cent, k_nm);
                        tq_unpack_scalar_vec<V_BIT_WIDTH, VEC_SIZE, (VQ_MODE_V != 0)>(
                            vv, v_pp, tx * VEC_SIZE, v_cent, v_nm);
                    }
                } else {
                    // The unified kernel zero-fills an out-of-range row.
                    #pragma unroll
                    for (int i = 0; i < VEC_SIZE; ++i) { kv[i] = 0.0f; vv[i] = 0.0f; }
                }
                float kf[VEC_SIZE];
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i) kf[i] = __half2float(__float2half(kv[i]));
                #pragma unroll
                for (int i = 0; i < VEC_SIZE / 2; ++i)
                    v_h[t][i] = __halves2half2(__float2half(vv[2 * i]), __float2half(vv[2 * i + 1]));
                #pragma unroll
                for (int h = 0; h < BDY; ++h)
                    part[h * HP_CHUNK + j] = tq_dot_lane<VEC_SIZE>(q_reg[h], kf);
            }
            int own;
            s_own[c] = tq_dot_reduce_scatter<BDX>(part, tx, own);
        }

        // Tile max per head: fold this lane's in-range scores, then across
        // the HP_CHUNK lanes that hold the same head.
        float m_own = -1e30f;
        #pragma unroll
        for (int c = 0; c < HP_NCHUNK; ++c) {
            if (mask & (1u << (c * HP_CHUNK + own_tok))) m_own = fmaxf(m_own, s_own[c]);
        }
        #pragma unroll
        for (int off = 1; off < HP_CHUNK; off <<= 1)
            m_own = fmaxf(m_own, __shfl_xor_sync(0xffffffff, m_own, off));

        float m_of_own_head = 0.0f;
        #pragma unroll
        for (int h = 0; h < BDY; ++h) {
            const float m_tile = __shfl_sync(0xffffffff, m_own, h * HP_CHUNK);
            tq_softmax_tile_rescale<VEC_SIZE>(m_state[h], d_state[h], o_reg[h], m_tile);
            if (h == own_head) m_of_own_head = m_state[h];
        }
        float p_own[HP_NCHUNK];
        #pragma unroll
        for (int c = 0; c < HP_NCHUNK; ++c) p_own[c] = __expf(s_own[c] - m_of_own_head);

        #pragma unroll
        for (int t = 0; t < TILE_TOKENS; ++t) {
            if (mask & (1u << t)) {
                float vf[VEC_SIZE];
                #pragma unroll
                for (int i = 0; i < VEC_SIZE / 2; ++i) {
                    const float2 f = __half22float2(v_h[t][i]);
                    vf[2 * i] = f.x;
                    vf[2 * i + 1] = f.y;
                }
                #pragma unroll
                for (int h = 0; h < BDY; ++h) {
                    const float p = __shfl_sync(
                        0xffffffff, p_own[t / HP_CHUNK], h * HP_CHUNK + (t % HP_CHUNK));
                    tq_softmax_tile_accum_p<VEC_SIZE>(d_state[h], o_reg[h], vf, p);
                }
            }
        }
    }

    #pragma unroll
    for (int h = 0; h < BDY; ++h) {
        const int o_off = batch_idx * o_stride_batch
                        + split_idx * o_stride_split
                        + (head0 + h) * o_stride_head;
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i)
            partial_o[o_off + i * BDX + tx] = o_reg[h][i];
        if (tx == 0) {
            const int lse_off = batch_idx * lse_stride_batch
                              + split_idx * lse_stride_split
                              + (head0 + h) * lse_stride_head;
            partial_lse[lse_off + 0] = m_state[h];
            partial_lse[lse_off + 1] = d_state[h];
        }
    }
}
#endif  // TQ_HEADPACK
