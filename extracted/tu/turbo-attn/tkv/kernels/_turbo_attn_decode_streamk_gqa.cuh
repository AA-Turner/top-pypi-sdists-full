// SPDX-License-Identifier: Apache-2.0
// The stream-K GQA verify (docs/decode-unified-body.md): the codec cache's
// tensor-core verify (a whole block of rows a piece, or the packed body of
// _turbo_attn_verify_packed.cuh) driven by a persistent grid. CTAs take equal shares
// of the step's 16-token sub-tiles laid end to end over (sequence, KV head)
// units, so every CTA streams the same bytes whatever the batch's lengths,
// and a unit cut over several CTAs merges in the arrival-ordered tree of
// _turbo_attn_decode_streamk.cuh, in the kernel: no reduce launch, no CTA
// waits for another.
//
// Slots: a cut piece's partial goes to slot 2 i (CTA i's first piece) or
// 2 i + 1 (its last), BDY heads of (o, m, d) each, laid out as the split
// partials are; a unit inside one CTA is finished from its own slot.
#pragma once

#ifndef TQ_SKG_MIN_TILES
#define TQ_SKG_MIN_TILES 0
#endif

// The verify rows (TQ_BLOCK_M > 1) through the tensor-core verify piece, a
// whole block of rows per piece.
template <typename Loader>
__host__ __device__ constexpr bool tq_verify_streamk_gqa_on()
{
#if TQ_VEC_SIZE_R == 0 && TQ_BLOCK_M > 1
    return TQ_DECODE_STREAMK != 0 && tq_verify_mma_on<Loader>() && !tq_verify_mma_wide_on<Loader>()
        && MTP_ROW_TILE == TQ_BLOCK_M && BDX == 32;
#else
    return false;
#endif
}

#include "_turbo_attn_verify_packed.cuh"

// Threads of the stream-K verify's CTA.
template <typename Loader>
__host__ __device__ constexpr int tq_verify_streamk_block()
{
    if constexpr (tq_verify_packed_on<Loader>()) return TqSkvShape::kThreads;
    return tq_verify_mma_block_size();
}

namespace tq_skg {
// Fewest sub-tiles a CTA takes: one per warp, so a short step still spreads
// over the device (a CTA that takes fewer leaves warps idle).
__host__ __device__ constexpr int min_tiles()
{
    return TQ_SKG_MIN_TILES > 0 ? TQ_SKG_MIN_TILES : tq_decode_mma_warps<TkvDecodeLoader>();
}
}  // namespace tq_skg

// Merge `cnt` slots (s_x) of one KV head's columns (row c / BDY, head
// c % BDY, TQ_BLOCK_M rows): into slot `dst`, or, at the root (dst < 0), into
// the output with the sink folded in. Warp y takes columns y, y + warps, ...;
// lane tx dims tx * VEC_SIZE + i, held at i * BDX + tx as the split partials
// are. A slot is the columns' rows at o_col / lse_col apart.
__device__ __noinline__ void tq_skg_merge(
    const int* s_x, int cnt, int dst, int b, int kvh, float* partial_o, float* partial_lse,
    int o_slot, int o_col, int lse_slot, int lse_col, const TqFinal& fin, int out_stride_r,
    int lse_out_stride_r)
{
    constexpr int F = TQ_SK_FANIN;
    constexpr int kCols = TQ_BLOCK_M * BDY;
    const int tx = threadIdx.x;
    const int nw = blockDim.y;
    for (int c = threadIdx.y; c < kCols; c += nw) {
        float pm[F], pd[F], po[F][VEC_SIZE];
        #pragma unroll
        for (int k = 0; k < F; ++k) {
            pm[k] = -1e30f;
            pd[k] = 0.0f;
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i) po[k][i] = 0.0f;
            if (k < cnt) {
                const float* l = partial_lse + s_x[k] * lse_slot + c * lse_col;
                const float* o = partial_o + s_x[k] * o_slot + c * o_col + tx;
                pm[k] = __ldcg(l);
                pd[k] = __ldcg(l + 1);
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i) po[k][i] = __ldcg(o + i * BDX);
            }
        }
        float m_m = -1e30f, d_m = 0.0f, o_m[VEC_SIZE];
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) o_m[i] = 0.0f;
        #pragma unroll
        for (int k = 0; k < F; ++k)
            if (pd[k] != 0.0f) tq_split_merge_step(m_m, d_m, o_m, pm[k], pd[k], po[k]);
        if (dst >= 0) {
            __syncwarp();
            float* l = partial_lse + dst * lse_slot + c * lse_col;
            float* o = partial_o + dst * o_slot + c * o_col + tx;
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i) __stcg(o + i * BDX, o_m[i]);
            if (tx == 0) {
                __stcg(l, m_m);
                __stcg(l + 1, d_m);
            }
            continue;
        }
        const int r = c / BDY, qo_head = kvh * BDY + c % BDY;
        tq_apply_attn_sink(d_m, m_m, fin.sink, b * TQ_BLOCK_M + r, qo_head);
        const float inv_d = d_m > 0.0f ? 1.0f / d_m : 0.0f;
        TqIoDtype* orow = fin.o + (int64_t)b * fin.o_stride_n + (int64_t)r * out_stride_r
                        + (int64_t)qo_head * fin.o_stride_h;
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) {
            const int d = tx * VEC_SIZE + i;
            if (TQ_FUSE_OSCAR_OUT || d < LOGICAL_HEAD_DIM) {
                float val = o_m[i] * inv_d;
                if (fin.out_gate != nullptr) {
                    const float g = tq_elem2float(
                        fin.out_gate[(int64_t)(b * TQ_BLOCK_M + r) * fin.out_gate_stride
                                     + qo_head * LOGICAL_HEAD_DIM + d]);
                    val /= (1.0f + __expf(-g));
                }
                orow[d] = tq_float2elem<TqIoDtype>(val);
            }
        }
        if (fin.lse != nullptr && tx == 0)
            fin.lse[(int64_t)b * fin.lse_stride_n + (int64_t)r * lse_out_stride_r + qo_head] =
                d_m > 0.0f ? m_m + __logf(d_m) : -INFINITY;
    }
}

// What a piece is: sequence b's KV head kvh, its pages from p_start, its
// length, and tokens [split_start, split_end) of its scan.
struct TqSkgPiece {
    int b, kvh, p_start, seq_len, split_start, split_end, slot;
};

// The persistent walk: this CTA's share of the step's sub-tiles, piece by
// piece through run(piece) (which writes the piece's partial to its slot),
// each unit finished alone or through the merge tree. A unit's scan is the
// block's: its first row's window to the sequence's end.
template <int kBlock, typename RangePolicy, typename Run>
__device__ __forceinline__ void tq_skg_drive(
    const int32_t* __restrict__ page_indptr, const int32_t* __restrict__ last_page_len,
    int num_seqs, int num_kv_heads, int page_size, int sliding_window,
    float* partial_o, float* partial_lse, int o_slot, int o_col, int lse_slot, int lse_col,
    const TqFinal& fin, int out_stride_r, int lse_out_stride_r, Run&& run)
{
    constexpr int kSub = tq_mma::kSub;
    constexpr int kMinTiles = tq_skg::min_tiles();
    constexpr int F = TQ_SK_FANIN;
    const int tid = threadIdx.x + threadIdx.y * BDX;
    const int lane = tid & 31, w = tid >> 5;
    const int cta = blockIdx.x;
    auto seq_of = [&](int bb, int& p0, int& len, int& lo, int& hi, int& n) {
        p0 = page_indptr[bb];
        const int np = page_indptr[bb + 1] - p0;
        len = np > 0 ? (np - 1) * page_size + last_page_len[bb] : 0;
        lo = RangePolicy::scan_lo(len, sliding_window, len - TQ_BLOCK_M + 1);
        hi = RangePolicy::scan_hi(len, sliding_window);
        n = hi > lo ? (hi + kSub - 1) / kSub - lo / kSub : 0;
    };
    auto merge = [&](const int* sx, int cnt, int dst, int b, int kvh) {
        tq_skg_merge(sx, cnt, dst, b, kvh, partial_o, partial_lse, o_slot, o_col, lse_slot,
                     lse_col, fin, out_stride_r, lse_out_stride_r);
    };

    __shared__ long long s_wsum[kBlock / 32];
    __shared__ long long s_start[2];
    __shared__ int s_x[F];
    __shared__ int s_flag;
    // ── the step's work: W sub-tiles over (sequence, KV head) units.
    long long mine = 0;
    for (int bb = tid; bb < num_seqs; bb += kBlock) {
        int p0, len, lo, hi, n;
        seq_of(bb, p0, len, lo, hi, n);
        mine += n;
    }
    #pragma unroll
    for (int o = 16; o > 0; o >>= 1) mine += __shfl_xor_sync(0xffffffffu, mine, o);
    if (lane == 0) s_wsum[w] = mine;
    __syncthreads();
    long long tot = 0;
    for (int i = 0; i < kBlock / 32; ++i) tot += s_wsum[i];
    const int64_t W = tot * num_kv_heads;
    const int P = (int)max((int64_t)1, min((int64_t)gridDim.x, (W + kMinTiles - 1) / kMinTiles));
    if (cta >= P) return;
    // An empty sequence's heads: the empty state's output (0, its LSE -inf
    // unless a sink), as the split reduce writes it.
    for (int bb = cta; bb < num_seqs; bb += P) {
        int p0, len, lo, hi, n;
        seq_of(bb, p0, len, lo, hi, n);
        if (n == 0)
            for (int h = 0; h < num_kv_heads; ++h)
                merge(s_x, 0, -1, bb, h);
    }
    if (W == 0) return;
    const int64_t a0 = tq_sk::cta_start(cta, W, P), a1 = tq_sk::cta_start(cta + 1, W, P);
    if (a1 <= a0) return;

    // The sequence holding sub-tile a0: warp 0 scans 32 sequences a round.
    if (w == 0) {
        int64_t run = 0, base = 0;
        int found = -1;
        for (int b0 = 0; b0 < num_seqs && found < 0; b0 += 32) {
            const int bb = b0 + lane;
            int64_t n = 0;
            if (bb < num_seqs) {
                int p0, len, lo, hi, nn;
                seq_of(bb, p0, len, lo, hi, nn);
                n = (int64_t)nn * num_kv_heads;
            }
            int64_t inc = n;
            #pragma unroll
            for (int o = 1; o < 32; o <<= 1) {
                const int64_t y = __shfl_up_sync(0xffffffffu, inc, o);
                if (lane >= o) inc += y;
            }
            const unsigned hit = __ballot_sync(0xffffffffu, n > 0 && run + inc > a0);
            if (hit) {
                const int l = __ffs(hit) - 1;
                found = b0 + l;
                base = run + __shfl_sync(0xffffffffu, inc - n, l);
            }
            run += __shfl_sync(0xffffffffu, inc, 31);
        }
        if (lane == 0) {
            s_start[0] = found;
            s_start[1] = base;
        }
    }
    __syncthreads();
    // The walk's state, parked in SMEM across the body (which takes every
    // register it can): the piece's sequence and KV head, the position, and
    // the first sub-tile of the sequence's units. Written by thread 0.
    __shared__ long long s_pos, s_ubase;
    __shared__ int s_b, s_kvh;
    if (tid == 0) {
        const int b = (int)s_start[0];
        int p0, len, lo, hi, n;
        seq_of(b, p0, len, lo, hi, n);
        s_b = b;
        s_ubase = s_start[1];
        s_kvh = (int)((a0 - s_start[1]) / n);
        s_pos = a0;
    }

    // The piece at the parked state: its sequence's geometry, its unit's
    // first sub-tile p_u and its sub-tiles [s0, s1).
    struct Piece {
        int b, kvh, p_start, seq_len, scan_lo, scan_hi, n_sub, s0, s1;
        int64_t p_u;
    };
    auto piece = [&]() {
        __syncthreads();
        Piece pc;
        pc.b = *(volatile int*)&s_b;
        pc.kvh = *(volatile int*)&s_kvh;
        const int64_t ub = *(volatile long long*)&s_ubase;
        const int64_t pos = *(volatile long long*)&s_pos;
        seq_of(pc.b, pc.p_start, pc.seq_len, pc.scan_lo, pc.scan_hi, pc.n_sub);
        pc.p_u = ub + (int64_t)pc.kvh * pc.n_sub;
        pc.s0 = (int)(pos - pc.p_u);
        pc.s1 = (int)min((int64_t)pc.n_sub, a1 - pc.p_u);
        return pc;
    };

    for (;;) {
        {
            const Piece pc = piece();
            const int sbase = pc.scan_lo / kSub;
            const int i0 = tq_sk::cta_of(pc.p_u, W, P);
            run(TqSkgPiece{pc.b, pc.kvh, pc.p_start, pc.seq_len,
                           max(pc.scan_lo, (sbase + pc.s0) * kSub),
                           min(pc.scan_hi, (sbase + pc.s1) * kSub),
                           2 * cta + ((cta == i0 && a0 < pc.p_u) ? 1 : 0)});
        }
        __threadfence();
        const Piece pc = piece();

        // ── finish: alone, from its own slot; else the merge tree.
        const int i0 = tq_sk::cta_of(pc.p_u, W, P);
        const int i1 = tq_sk::cta_of(pc.p_u + pc.n_sub - 1, W, P);
        const int c_u = i1 - i0 + 1;
        auto slot_of = [&](int x) {
            return 2 * x + ((x == i0 && tq_sk::cta_start(x, W, P) < pc.p_u) ? 1 : 0);
        };
        if (c_u == 1) {
            if (tid == 0) s_x[0] = slot_of(cta);
            __syncthreads();
            merge(s_x, 1, -1, pc.b, pc.kvh);
        } else {
            // Node n at level l - 1; a group of F nodes merges in its last
            // arriver, into the slot of its first contributor.
            int n = cta - i0, N = c_u, span = 1;
            #pragma unroll 1
            for (int lvl = 1; N > 1; ++lvl) {
                const int grpn = n / F, m0 = grpn * F, cnt = min(F, N - m0);
                const int first_cta = i0 + m0 * span;
                int* counter = fin.plan_counter + slot_of(first_cta) * tq_sk::kLevels + lvl;
                if (tid == 0) {
                    const int last = atomicAdd(counter, 1) == cnt - 1;
                    if (last) atomicExch(counter, 0);
                    s_flag = last;
                }
                __syncthreads();
                if (!s_flag) break;
                __threadfence();
                const int Nn = (N + F - 1) / F;
                if (tid < F) s_x[tid] = tid < cnt ? slot_of(i0 + (m0 + tid) * span) : 0;
                __syncthreads();
                // Every member is read before the group's slot (member 0's)
                // is written: a head's lanes read and write only their own
                // elements, the (m, d) words after them.
                merge(s_x, cnt, Nn == 1 ? -1 : slot_of(first_cta), pc.b, pc.kvh);
                if (Nn == 1) break;
                __threadfence();
                __syncthreads();
                n = grpn;
                N = Nn;
                span *= F;
            }
        }

        // ── next piece: the next KV head, else the next non-empty sequence.
        const int64_t next = pc.p_u + pc.s1;
        if (next >= a1) break;
        __syncthreads();
        if (tid == 0) {
            s_pos = next;
            if (pc.kvh + 1 < num_kv_heads) {
                s_kvh = pc.kvh + 1;
            } else {
                s_kvh = 0;
                s_ubase = pc.p_u + pc.n_sub;
                int bb = pc.b, p0, len, lo, hi, nn;
                do {
                    ++bb;
                    seq_of(bb, p0, len, lo, hi, nn);
                } while (nn == 0);
                s_b = bb;
            }
        }
    }
}

#if TQ_BLOCK_M > 1
// The MTP kernel's parameters, then the output's: num_splits is the sequence
// count; a slot is the block's (row, head) columns at o_stride_row /
// o_stride_head (the batch and split strides unused).
template <typename Loader, typename RangePolicy, typename OutputPolicy>
__global__ void TQ_MTP_LAUNCH_BOUNDS((tq_verify_streamk_block<Loader>()))
tq_verify_streamk_gqa_kernel(
    const TqIoDtype* __restrict__ q, const uint8_t* __restrict__ cache,
    typename Loader::LoaderTensors loader_tensors,
    const int32_t* __restrict__ page_indices, const int32_t* __restrict__ page_indptr,
    const int32_t* __restrict__ last_page_len,
    float* __restrict__ partial_o, float* __restrict__ partial_lse,
    const int64_t token_stride, const int64_t page_stride,
    const int num_kv_heads, const int head_dim, const int page_size,
    const int q_stride_seq, const int q_stride_tok, const int q_stride_h, const int num_seqs,
    const int o_stride_batch, const int o_stride_split, const int o_stride_row,
    const int o_stride_head, const int lse_stride_batch, const int lse_stride_split,
    const int lse_stride_row, const int lse_stride_head, const int sliding_window,
    float* __restrict__ aging_scores_out, const int aging_window_start, const int w_track,
    const int num_qo_heads, const float* __restrict__ q_prescale,
    TqFinal fin, const int out_stride_r, const int lse_out_stride_r,
    const uint16_t* __restrict__ page_token_mask = nullptr
#if TQ_ALIBI
    , const float* __restrict__ alibi_slopes = nullptr
#endif
#if TQ_RELBIAS
    , const float* __restrict__ rb_r = nullptr, const float* __restrict__ rb_p = nullptr,
    const int rb_e = 0, const int rb_row = 0
#endif
    )
{
    if constexpr (!tq_verify_streamk_gqa_on<Loader>()) {
        return;
    } else {
    (void)o_stride_batch; (void)lse_stride_batch; (void)aging_scores_out; (void)q_prescale;
    (void)aging_window_start; (void)w_track; (void)num_qo_heads;
#if TQ_RELBIAS
    const TqScoreMod sm_base{nullptr, 0, rb_r, rb_p, rb_e, rb_row};
#elif TQ_ALIBI
    const TqScoreMod sm_base{alibi_slopes, 0, nullptr, nullptr, 0, 0};
#else
    const TqScoreMod sm_base{nullptr, 0, nullptr, nullptr, 0, 0};
#endif
    constexpr int kBlock = tq_verify_streamk_block<Loader>();
    tq_pdl_enter();
    tq_skg_drive<kBlock, RangePolicy>(
        page_indptr, last_page_len, num_seqs, num_kv_heads, page_size, sliding_window,
        partial_o, partial_lse, o_stride_split, o_stride_head, lse_stride_split, lse_stride_head,
        fin, out_stride_r, lse_out_stride_r, [&](const TqSkgPiece& pc) {
          if constexpr (tq_verify_packed_on<Loader>()) {
            tq_verify_packed_piece<Loader, RangePolicy, TqSkvArithmetic>(
                q, cache, loader_tensors, page_indices, partial_o, partial_lse, token_stride,
                page_stride, num_kv_heads, head_dim, page_size, q_stride_seq, q_stride_tok,
                q_stride_h, pc.b, pc.kvh, pc.p_start, pc.seq_len, pc.split_start, pc.split_end,
                (int64_t)pc.slot * o_stride_split, o_stride_row, o_stride_head,
                (int64_t)pc.slot * lse_stride_split, lse_stride_row, lse_stride_head,
                sliding_window, page_token_mask);
          } else {
            (void)page_token_mask;
            tq_verify_mma_piece<Loader, RangePolicy, OutputPolicy>(
                q, cache, loader_tensors, page_indices, partial_o, partial_lse, token_stride,
                page_stride, num_kv_heads, head_dim, page_size, q_stride_seq, q_stride_tok,
                q_stride_h, pc.b, pc.kvh, 0, pc.p_start, pc.seq_len, pc.split_start,
                pc.split_end, (int64_t)pc.slot * o_stride_split, o_stride_row, o_stride_head,
                (int64_t)pc.slot * lse_stride_split, lse_stride_row, lse_stride_head,
                sliding_window, sm_base);
          }
        });
    }
}
#endif
