// SPDX-License-Identifier: Apache-2.0
// The packed verify piece of the stream-K GQA body
// (docs/decode-unified-body.md): a verify block's (row, head) pairs of one
// KV head are its mma columns, eight to an n-tile, so every n-tile is full
// but the last, and K and V fragments are built once a sub-tile straight
// from the landed code bytes for all of them (the MLA rows structure,
// _turbo_attn_decode_streamk.cuh).
//
// CTA: kG token groups, each kDW head-dim slices x kNS n-tile sets of warps.
// A warp builds its slice's K and V fragments and runs its set's n-tiles:
// the partial scores of the slices meet in a double-buffered SMEM exchange
// (which also transposes them to the softmax layout), every slice warp runs
// the same softmax on the sums, and each keeps O for its own dims.
//
// Arithmetic (_turbo_attn_verify_arithmetic.cuh, one policy a build): K and
// V as pair-table entries (the centroid pair at the codebook's scale, no
// norm), each token's K norm multiplied into its scores and its V norm folded
// into P at a per-sub-tile scale. FP16: Q and P one fp16 term each (TQ_SKV_P2:
// P hi + lo). INT8 (TQ_SKV_INT8): s8 Q and K, u8 P, s8 V, int32 MMA sums. A
// ring row enters as its s8 values, its scale taking the norm's place.
#pragma once

#ifndef TQ_VERIFY_PACKED
#define TQ_VERIFY_PACKED 1
#endif
// Head dims a warp walks (0: the whole head up to 128, else 128).
#ifndef TQ_SKV_SLICE
#define TQ_SKV_SLICE 0
#endif
// Token groups: as many as keep the CTA within TQ_SKV_WARPS warps, at most
// TQ_SKV_GROUPS (a group is one sub-tile in flight; a CTA wider than that
// caps every warp's registers below the walk's).
#ifndef TQ_SKV_GROUPS
#define TQ_SKV_GROUPS 4
#endif
#ifndef TQ_SKV_WARPS
#define TQ_SKV_WARPS 12
#endif
#ifndef TQ_SKV_STAGES
#define TQ_SKV_STAGES 3
#endif
// The host routing's estimate of kSmem (verify_packed_smem_bytes), which admits a
// block to this body before it is built; every build checks it below (-1: none).
#ifndef TQ_SKV_SMEM_HOST
#define TQ_SKV_SMEM_HOST -1
#endif
// O floats a warp holds at most: sets the n-tiles a warp runs.
#ifndef TQ_SKV_OREGS
#define TQ_SKV_OREGS 64
#endif
#ifndef TQ_SKV_P2
#define TQ_SKV_P2 0
#endif

template <typename Loader>
__host__ __device__ constexpr bool tq_verify_packed_on()
{
#if TQ_BLOCK_M > 1 && TQ_VEC_SIZE_R == 0
    return TQ_VERIFY_PACKED != 0 && tq_verify_streamk_gqa_on<Loader>() && K_BIT_WIDTH == 4
        && V_BIT_WIDTH == 4 && LOGICAL_HEAD_DIM == HEAD_DIM_V && HEAD_DIM_V % 64 == 0
        && HEAD_DIM_V <= 256 && !TQ_SCORE_MOD && TQ_MMA_FAST;
#else
    return false;
#endif
}

#include "_turbo_attn_verify_arithmetic.cuh"
#include "_turbo_attn_verify_producer.cuh"

template <typename Arithmetic>
struct TqSkvShapeFor {
    using Ar = Arithmetic;
    using Word = typename Ar::Word;
    // The score exchange and the merge use this logical tile ownership.
    static_assert(Ar::kTokenTile == 16 && Ar::kColumns == 8 && Ar::kLaneOutputs == 4,
                  "packed verify's logical exchange tile");
    static constexpr int kD = HEAD_DIM_V;
    static constexpr int kSlice = TQ_SKV_SLICE > 0 ? TQ_SKV_SLICE : (kD <= 128 ? kD : 128);
    static constexpr int kDW = kD / kSlice;
    static constexpr int kKSteps = kSlice / Ar::kQKStep;
    static constexpr int kNJ = kSlice / Ar::kPVStep;  // output m blocks of a slice
    static constexpr int kMB = kD / Ar::kPVStep;
    static constexpr int kRows = TQ_BLOCK_M;
    static constexpr int kCols = kRows * BDY;
    static constexpr int kNT = (kCols + Ar::kColumns - 1) / Ar::kColumns;
    static constexpr int kHP = Ar::kColumns * kNT;
    // D256 / 6 n-tiles (41..48 packed columns, e.g. block_m=7..8 gqa=6 or
    // block_m=6 gqa=8): let a warp run three n-tiles, reusing each landed K/V
    // fragment across 24 columns instead of 16. Two groups of four warps keep
    // the larger persistent O within the CTA's register budget without
    // increasing shared memory or KV traffic.
    static constexpr bool kReuseNT = kD == 256 && kNT == 6
        && TQ_SKV_OREGS == 64 && TQ_SKV_WARPS == 12 && TQ_SKV_GROUPS == 4;
    static constexpr int kORegs = kReuseNT ? 96 : TQ_SKV_OREGS;
    static constexpr int kHGLMax = kORegs / (4 * kNJ) > 0 ? kORegs / (4 * kNJ) : 1;
    static constexpr int kNS = (kNT + kHGLMax - 1) / kHGLMax;
    static constexpr int kHGL = (kNT + kNS - 1) / kNS;
    static constexpr int kGW = kDW * kNS;
    static constexpr int kGFit = TQ_SKV_WARPS / kGW > 0 ? TQ_SKV_WARPS / kGW : 1;
    static constexpr int kGroupLimit = kReuseNT ? 2 : TQ_SKV_GROUPS;
    static constexpr int kG = kGFit < kGroupLimit ? kGFit : kGroupLimit;
    static constexpr int kWarps = kG * kGW;
    static constexpr int kThreads = 32 * kWarps;
    static constexpr int kStages = TQ_SKV_STAGES;
    static constexpr int kKB = TkvDecodeLoader::async_code_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(false);
    static constexpr int kVB = TkvDecodeLoader::async_code_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(true);
    static constexpr int kRowB = TkvDecodeLoader::async_row_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
    static constexpr int kStageBytes = Ar::kTokenTile * kRowB;
    static constexpr int kXStride = 20;  // exchange row (floats): conflict-free
    static constexpr int kXBuf = kNT * kDW * 8 * kXStride;  // floats
    static constexpr int kGroupBytes = kStages * kStageBytes + 2 * kXBuf * 4;
    static constexpr int kTabBytes = Ar::kTableBytes;
    // Q's B words of every (n-tile, slice): one per (chunk pair word, lane).
    static constexpr int kQWords = kNT * kDW * Ar::kQWordsPerStep * kKSteps * 32;
    static constexpr int kHeadBytes = kTabBytes + kQWords * sizeof(Word);
    // The merge's O rows: dim d at d + d / 32 (a direct walk's O rows are dim
    // pairs, which put a store's row groups on one bank otherwise).
    static constexpr int kOStride = kD + 3 * kD / 64;
    static constexpr int kRegion = kG * kGroupBytes;
    // N-tiles the merge buffer (the walk's region, once it is done) holds.
    static constexpr int kRoundNT =
        kRegion / (8 * kOStride * 4) < kNT ? kRegion / (8 * kOStride * 4) : kNT;
    static constexpr int kSmem = kHeadBytes + kRegion;
    static constexpr bool kOn = tq_verify_packed_on<TkvDecodeLoader>();
    static_assert(!kOn || (kSlice % Ar::kQKStep == 0 && kSlice % Ar::kPVStep == 0), "whole arithmetic chunks");
    static_assert(!kOn || kRoundNT >= 1, "the merge needs one n-tile of O");
    static_assert(!kOn || (kWarps <= 32 && kG <= 8), "threads and named barriers");
    static_assert(!kOn || (kGW * 32) % 16 == 0, "a group copies whole rows");
    static_assert(!kOn || (kKB % 16 == 0 && kRowB % 16 == 0), "rows of 16-byte chunks");
    // A ring-zone tile's two stages: distinct slots, each row an s8 side
    // plus its scale.
    static_assert(!kOn || (kStages >= 2 && kRowB >= kD + 4), "ring-zone stages");
    static_assert(!kOn || TQ_SKV_SMEM_HOST < 0 || TQ_SKV_SMEM_HOST == kSmem,
                  "verify_packed_smem_bytes disagrees with this layout's kSmem");
};

// The host launch and device walk use the same selected compile-time shape.
#ifndef TQ_SKV_INT8
#define TQ_SKV_INT8 0
#endif
#if TQ_SKV_INT8
using TqSkvArithmetic = TqSkvInt8Arithmetic;
#else
using TqSkvArithmetic = TqSkvFp16Arithmetic;
#endif
using TqSkvShape = TqSkvShapeFor<TqSkvArithmetic>;

// One piece of the verify block of KV head kvh of sequence b: tokens
// [split_start, split_end), every row's columns, its partial (o, m, d) at
// o_base / lse_base plus the row and head strides.
template <typename Loader, typename RangePolicy, typename Arithmetic,
          typename Producer = TqSkvCodecProducer<Loader, Arithmetic, TqSkvShapeFor<Arithmetic>>>
__device__ __forceinline__ void tq_verify_packed_piece(
    const TqIoDtype* __restrict__ q, const uint8_t* __restrict__ cache,
    const typename Loader::LoaderTensors& lt, const int32_t* __restrict__ page_indices,
    float* __restrict__ partial_o, float* __restrict__ partial_lse,
    const int64_t token_stride, const int64_t page_stride, const int num_kv_heads,
    const int head_dim, const int page_size, const int q_stride_seq, const int q_stride_tok,
    const int q_stride_h, const int b, const int kvh, const int p_start, const int seq_len,
    const int split_start, const int split_end, const int64_t o_base, const int o_stride_row,
    const int o_stride_head, const int64_t lse_base, const int lse_stride_row,
    const int lse_stride_head, const int sliding_window,
    const uint16_t* __restrict__ page_token_mask = nullptr)
{
    using namespace tq_mma;
    using Ar = Arithmetic;
    using Sh = TqSkvShapeFor<Ar>;
    using Word = typename Ar::Word;
    using ScoreAccumulator = typename Ar::ScoreAccumulator;
    constexpr int D = Sh::kD, kDW = Sh::kDW, kNJ = Sh::kNJ, kMB = Sh::kMB, kNT = Sh::kNT;
    constexpr int kHGL = Sh::kHGL, kG = Sh::kG, kStages = Sh::kStages;
    constexpr int kGT = Sh::kGW * 32, kThreads = Sh::kThreads;
    constexpr int kRowB = Sh::kRowB;
    constexpr int kParts = kGT / 16;  // copying threads a row

    extern __shared__ __align__(128) uint8_t smem_raw[];
    Word* tab_k = reinterpret_cast<Word*>(smem_raw);
    Word* tab_v = tab_k + 256;
    Word* s_qw = reinterpret_cast<Word*>(smem_raw + Sh::kTabBytes);
    uint8_t* region = smem_raw + Sh::kHeadBytes;
    __shared__ float s_m[kG][Sh::kHP], s_d[kG][Sh::kHP];
    __shared__ float s_M[Sh::kHP], s_D[Sh::kHP];
    __shared__ float s_tsc[2];
    __shared__ float s_qscale[Sh::kReuseNT ? Sh::kNT * kDW * 8 : 1];
#if TQ_RING
    __shared__ int s_ri[kG][kStages][16];
#endif

    const int tid = threadIdx.x + threadIdx.y * BDX;
    const int lane = tid & 31, w = tid >> 5;
    const int g = lane >> 2, qd = lane & 3;
    const int grp = w / Sh::kGW, wi = w % Sh::kGW;
    const int sl = wi % kDW, ns = wi / kDW;
    const int tg = tid - grp * kGT;

    Producer::prepare_tables(lt, tid, w, lane, tab_k, s_tsc);
    const float tsc_k = s_tsc[0], tsc_v = s_tsc[1];

    const int head0 = kvh * BDY;
    const int block_causal = seq_len - Sh::kRows + 1;
    const int ring_win = Producer::ring_window(lt, block_causal);
    (void)ring_win;

    // ── Q of this warp's slice for each of its n-tiles, one fp16 term, into
    // SMEM (group 0's warps write it; every group reads it). Column c = 8 n + g
    // is row c / BDY, head c % BDY.
    auto qword = [&](int n, int i) -> Word* {
        return s_qw + ((n * kDW + sl) * Ar::kQWordsPerStep * Sh::kKSteps + i) * 32 + lane;
    };
    float qa[kHGL], qb[kHGL];
    int c_lo[kHGL], c_hi[kHGL];
    #pragma unroll
    for (int nl = 0; nl < kHGL; ++nl) {
        const int n = ns * kHGL + nl;
        const int c = n * 8 + g;
        const bool real = c < Sh::kCols;
        const int r = min(c / BDY, Sh::kRows - 1);
        if constexpr (Sh::kReuseNT) {
            // A single group prepares Q for all token groups.
            if (grp == 0) {
                const TqIoDtype* qrow = q + (int64_t)b * q_stride_seq + (int64_t)r * q_stride_tok
                                      + (int64_t)(head0 + c % BDY) * q_stride_h + sl * Sh::kSlice;
                const float qu = Ar::template prepare_q<Sh::kSlice>(
                    qd,
                    [&](int d) -> float2 {
                        if (!real) return make_float2(0.f, 0.f);
                        return make_float2(tq_elem2float(qrow[d]), tq_elem2float(qrow[d + 1]));
                    },
                    [&](int i, Word word) {
                        if (n < kNT) *qword(n, i) = word;
                    });
                if (qd == 0 && n < kNT) s_qscale[(n * kDW + sl) * 8 + g] = Ar::q_factor(qu, tsc_k);
            }
        } else {
            const TqIoDtype* qrow = q + (int64_t)b * q_stride_seq + (int64_t)r * q_stride_tok
                                  + (int64_t)(head0 + c % BDY) * q_stride_h + sl * Sh::kSlice;
            const float qu = Ar::template prepare_q<Sh::kSlice>(
                qd,
                [&](int d) -> float2 {
                    if (!real) return make_float2(0.f, 0.f);
                    return make_float2(tq_elem2float(qrow[d]), tq_elem2float(qrow[d + 1]));
                },
                [&](int i, Word word) {
                    if (grp == 0 && n < kNT) *qword(n, i) = word;
                });
            qa[nl] = Ar::q_factor(__shfl_sync(kFull, qu, 8 * qd), tsc_k);
            qb[nl] = Ar::q_factor(__shfl_sync(kFull, qu, 8 * qd + 4), tsc_k);
        }
        const int hi = block_causal + r;
        c_hi[nl] = min(hi, split_end);
        c_lo[nl] = max(RangePolicy::row_lo_for(hi, sliding_window), split_start);
    }

    // ── this group's sub-tiles of the piece: s_first + grp + kG i. The first
    // na are archival (one stage each); the rest are in the ring zone (two
    // stages each, K then V: Producer::issue_zone_row), so pipeline item j
    // is archival tile j below na, else half (j - na) & 1 of zone tile
    // na + (j - na) / 2.
    const int s_first = split_start / 16;
    const int s_end = (split_end + 15) / 16;
    const int first = s_first + grp;
    const int nmine = first < s_end ? (s_end - first + kG - 1) / kG : 0;
#if TQ_RING
    const bool comb_mode = (lt.ring_q != nullptr) && (lt.ring_w < 0) && ((page_size & 15) == 0);
    const int s_zone = comb_mode ? 0x7fffffff : Producer::ring_zone_tile(ring_win);
    const int na = s_zone <= first ? 0 : min(nmine, (s_zone - first + kG - 1) / kG);
#else
    const int na = nmine;
#endif
    uint8_t* myring = region + grp * Sh::kGroupBytes;
    float* xg = reinterpret_cast<float*>(myring + kStages * Sh::kStageBytes);
    auto bar = [&]() { tq_sk::group_bar(1 + grp, kGT); };
    auto issue_archival = [&](int j) {
        const int r = tg / kParts, part = tg % kParts;
        if (j < na)
            Producer::issue_row(lt, cache, page_indices, page_size, page_stride, token_stride,
                p_start, (first + kG * j) * 16 + r, split_start, split_end, kvh, part, kParts,
                myring + (j % kStages) * Sh::kStageBytes + r * kRowB);
    };
#if TQ_RING
    auto issue_comb = [&](int j) {
        const int r = tg / kParts, part = tg % kParts;
        if (j < nmine)
            Producer::issue_comb_row(lt, cache, page_indices, page_size, page_stride, token_stride,
                p_start, (first + kG * j) * 16 + r, split_start, split_end,
                kvh, num_kv_heads, head_dim, part, kParts,
                myring + (j % kStages) * Sh::kStageBytes + r * kRowB,
                s_ri[grp][j % kStages], r);
        cp_async_commit();
    };
#endif
    auto issue = [&](int j) {
#if TQ_RING
        if (comb_mode) {
            issue_comb(j);
            return;
        }
#endif
        if (j < na) issue_archival(j);
#if TQ_RING
        else {
            const int r = tg / kParts, part = tg % kParts;
            const int i = na + ((j - na) >> 1);
            const bool v_item = ((j - na) & 1) != 0;
            if (i < nmine)
                Producer::issue_zone_row(lt, cache, page_indices, page_size, page_stride,
                    token_stride, p_start, (first + kG * i) * 16 + r, split_start, split_end,
                    ring_win, kvh, num_kv_heads, head_dim, part, kParts, v_item,
                    myring + (j % kStages) * Sh::kStageBytes + r * kRowB,
                    s_ri[grp][(v_item ? j - 1 : j) % kStages], r);
        }
#endif
        cp_async_commit();
    };

    float o[kHGL][kNJ][4];
    float m_run[kHGL], d_run[kHGL];
    #pragma unroll
    for (int nl = 0; nl < kHGL; ++nl) {
        m_run[nl] = -1e30f;
        d_run[nl] = 0.0f;
        #pragma unroll
        for (int j = 0; j < kNJ; ++j) o[nl][j][0] = o[nl][j][1] = o[nl][j][2] = o[nl][j][3] = 0.0f;
    }

    const int nshift = (kvh & 1) * 16;
    const int vbyte = Sh::kKB + g * kMB + sl * kNJ;
    const int koff = sl * (Sh::kSlice / 2);
    #pragma unroll
    for (int i = 0; i < kStages; ++i) issue(i);
    cp_async_wait<kStages - 1>();
    __syncthreads();  // the tables and stage 0
    if constexpr (Sh::kReuseNT) {
        #pragma unroll
        for (int nl = 0; nl < kHGL; ++nl) {
            const int n = ns * kHGL + nl;
            qa[nl] = s_qscale[(n * kDW + sl) * 8 + 2 * qd];
            qb[nl] = s_qscale[(n * kDW + sl) * 8 + 2 * qd + 1];
        }
    }

    // One tile through the online attention walk. `operands` hands out the
    // fragments and factors (Producer::Tile or ZoneTile); `release` runs
    // between the score exchange and the softmax: it waits for the next
    // stage, publishes it, and refills the stage this tile's scores used.
    auto consume = [&](auto& operands, int i, auto&& release) {
        const int t0 = (first + kG * i) * 16;
        // Partial scores of this slice into the exchange, transposed: row
        // (n-tile, slice, column), token along it.
        float* xb = xg + (i & 1) * Sh::kXBuf;
        ScoreAccumulator sacc[kHGL][Ar::kLaneOutputs];
        #pragma unroll
        for (int nl = 0; nl < kHGL; ++nl) sacc[nl][0] = sacc[nl][1] = sacc[nl][2] = sacc[nl][3] = ScoreAccumulator(0);
        #pragma unroll
        for (int j = 0; j < Sh::kKSteps; ++j) {
            typename Ar::KFragment f;
            operands.k_fragment(j, qd, tab_k, f);
            #pragma unroll
            for (int nl = 0; nl < kHGL; ++nl) {
                const int n = ns * kHGL + nl;
                if (n >= kNT) continue;
                Ar::qk(sacc[nl], f, [&](int word) { return *qword(n, Ar::kQWordsPerStep * j + word); });
            }
        }
        #pragma unroll
        for (int nl = 0; nl < kHGL; ++nl) {
            const int n = ns * kHGL + nl;
            if (n >= kNT) continue;
            const ScoreAccumulator (&acc)[Ar::kLaneOutputs] = sacc[nl];
            float* xs = xb + (n * kDW + sl) * 8 * Sh::kXStride;
            #pragma unroll
            for (int x = 0; x < 4; ++x)
                xs[(2 * qd + (x & 1)) * Sh::kXStride + g + 8 * (x >> 1)] =
                    Ar::score(acc[x], (x & 1) ? qb[nl] : qa[nl], (x >> 1) ? operands.nk1 : operands.nk0);
        }
        release();
        operands.load_late(tsc_v, qd);

        // P's power of two: the sub-tile's largest V factor in [0.5, 1).
        float fmx = 0.0f;
        #pragma unroll
        for (int k = 0; k < 4; ++k) {
            const int t = t0 + 2 * qd + (k & 1) + 8 * (k >> 1);
            if (t >= split_start && t < split_end) fmx = fmaxf(fmx, fabsf(operands.nv[k]));
        }
        fmx = fmaxf(fmx, __shfl_xor_sync(kFull, fmx, 1));
        fmx = fmaxf(fmx, __shfl_xor_sync(kFull, fmx, 2));
        const auto pscale = Ar::probability_scale(fmx, tsc_v);
        const float upt = pscale.output, pk = pscale.weight;
        typename Ar::Probability prob[kHGL];
        float sc_a[kHGL], sc_b[kHGL];
        uint16_t pm[4] = {0xFFFFu, 0xFFFFu, 0xFFFFu, 0xFFFFu};
        if (page_token_mask != nullptr) {
            #pragma unroll
            for (int x = 0; x < 4; ++x) {
                const int t = t0 + 2 * qd + (x & 1) + 8 * (x >> 1);
                if (t >= split_start && t < split_end) {
                    pm[x] = __ldg(page_token_mask + p_start + t / page_size);
                }
            }
        }
        #pragma unroll
        for (int nl = 0; nl < kHGL; ++nl) {
            const int n = ns * kHGL + nl;
            float s[4] = {0.f, 0.f, 0.f, 0.f};
            if (n < kNT) {
                #pragma unroll
                for (int k = 0; k < kDW; ++k) {
                    const float* rs = xb + ((n * kDW + k) * 8 + g) * Sh::kXStride;
                    const float2 v0 = *reinterpret_cast<const float2*>(rs + 2 * qd);
                    const float2 v1 = *reinterpret_cast<const float2*>(rs + 2 * qd + 8);
                    s[0] += v0.x; s[1] += v0.y; s[2] += v1.x; s[3] += v1.y;
                }
            }
            const int c_col = n * 8 + g;
            const uint16_t rbit = (uint16_t)(1u << min(c_col / BDY, Sh::kRows - 1));
            bool live[4];
            float mt = -1e30f;
            #pragma unroll
            for (int x = 0; x < 4; ++x) {
                const int t = t0 + 2 * qd + (x & 1) + 8 * (x >> 1);
                live[x] = t >= c_lo[nl] && t < c_hi[nl] && ((pm[x] & rbit) != 0u);
                if (live[x]) mt = fmaxf(mt, s[x]);
            }
            mt = fmaxf(mt, __shfl_xor_sync(kFull, mt, 1));
            mt = fmaxf(mt, __shfl_xor_sync(kFull, mt, 2));
            const float m_new = fmaxf(m_run[nl], mt);
            const float sc = __expf(m_run[nl] - m_new);
            m_run[nl] = m_new;
            float p[4], pw[4];
            #pragma unroll
            for (int x = 0; x < 4; ++x) {
                p[x] = live[x] ? __expf(s[x] - m_new) : 0.0f;
                pw[x] = live[x] ? p[x] * operands.nv[x] * pk : 0.0f;
            }
            d_run[nl] = fmaf(d_run[nl], sc, (p[0] + p[1]) + (p[2] + p[3]));
            Ar::prepare_probability(prob[nl], pw);
            sc_a[nl] = __shfl_sync(kFull, sc, 8 * qd);
            sc_b[nl] = __shfl_sync(kFull, sc, 8 * qd + 4);
        }

        // ── O^T += V^T P^T over this slice's m blocks: block mb's row g is
        // the pair g kMB + mb (dims 2 (g kMB + mb), +1).
        #pragma unroll
        for (int jj = 0; jj < kNJ; ++jj) {
            typename Ar::VFragment va;
            operands.v_fragment(jj, qd, tab_v, va);
            #pragma unroll
            for (int nl = 0; nl < kHGL; ++nl) {
                if (ns * kHGL + nl >= kNT) continue;
                float acc[4] = {0.f, 0.f, 0.f, 0.f};
                Ar::pv(acc, va, prob[nl]);
                o[nl][jj][0] = fmaf(o[nl][jj][0], sc_a[nl], acc[0] * upt);
                o[nl][jj][1] = fmaf(o[nl][jj][1], sc_b[nl], acc[1] * upt);
                o[nl][jj][2] = fmaf(o[nl][jj][2], sc_a[nl], acc[2] * upt);
                o[nl][jj][3] = fmaf(o[nl][jj][3], sc_b[nl], acc[3] * upt);
            }
        }
    };

    // Archival tiles: no ring handling at all. The hot loop refills only
    // archival stages; the last kStages archival tiles (whose refills may be
    // ring-zone items) run after it, so no zone code sits inside it.
#if TQ_RING
    if (comb_mode) {
        // Unified 1-item pipeline for comb_c16_s (ring_w < 0): 1 cp.async stage and
        // 1 bar() per tile. Archival cp.async never waits on ring_map!
        for (int i = 0; i < nmine; ++i) {
            const int st_i = i % kStages;
            const int base = s_ri[grp][st_i][0];
            if (base < 0) {
                typename Producer::Tile operands;
                operands.load(myring + st_i * Sh::kStageBytes, g, qd, nshift, vbyte, koff);
                consume(operands, i, [&]() {
                    cp_async_wait<kStages - 2>();
                    bar();
                    issue_comb(i + kStages);
                });
            } else {
                typename Producer::CombS8Tile operands;
                operands.load(myring + st_i * Sh::kStageBytes, base, lt,
                              kvh, num_kv_heads, head_dim, g, qd, sl, tsc_k, tsc_v);
                consume(operands, i, [&]() {
                    cp_async_wait<kStages - 2>();
                    bar();
                    issue_comb(i + kStages);
                });
            }
        }
    } else {
    const int na_hot = max(0, na - kStages);
#else
    const int na_hot = na;
#endif
    for (int i = 0; i < na_hot; ++i) {
        typename Producer::Tile operands;
        operands.load(myring + (i % kStages) * Sh::kStageBytes, g, qd, nshift, vbyte, koff);
        consume(operands, i, [&]() {
            cp_async_wait<kStages - 2>();
            bar();
            issue_archival(i + kStages);
            cp_async_commit();
        });
    }
#if TQ_RING
    for (int i = na_hot; i < na; ++i) {
        typename Producer::Tile operands;
        operands.load(myring + (i % kStages) * Sh::kStageBytes, g, qd, nshift, vbyte, koff);
        consume(operands, i, [&]() {
            cp_async_wait<kStages - 2>();
            bar();
            issue(i + kStages);
        });
    }
    // Ring-zone tiles: items j (K) and j + 1 (V).
    for (int i = na, j = na; i < nmine; ++i, j += 2) {
        typename Producer::ZoneTile operands;
        operands.load(myring + (j % kStages) * Sh::kStageBytes,
                      myring + ((j + 1) % kStages) * Sh::kStageBytes, s_ri[grp][j % kStages], lt,
                      g, qd, sl, nshift, vbyte, koff, tsc_k);
        consume(operands, i, [&]() {
            cp_async_wait<kStages - 2>();  // the V item
            bar();
            issue(j + kStages);
        });
        cp_async_wait<kStages - 2>();  // the next tile's first item
        bar();                         // and every read of the V item done
        issue(j + 1 + kStages);
    }
    }
#endif
    cp_async_wait<0>();

    // ── the groups' states merge into the piece's (o, m, d).
    __syncthreads();
    #pragma unroll
    for (int nl = 0; nl < kHGL; ++nl) {
        const int n = ns * kHGL + nl;
        const float dq = quad_sum(d_run[nl]);
        if (n < kNT && sl == 0 && qd == 0) {
            s_m[grp][n * 8 + g] = m_run[nl];
            s_d[grp][n * 8 + g] = dq;
        }
    }
    __syncthreads();
    for (int c = tid; c < Sh::kHP; c += kThreads) {
        float M = -1e30f;
        #pragma unroll
        for (int k = 0; k < kG; ++k) M = fmaxf(M, s_m[k][c]);
        float Dn = 0.0f;
        #pragma unroll
        for (int k = 0; k < kG; ++k) Dn += s_d[k][c] * __expf(s_m[k][c] - M);
        s_M[c] = M;
        s_D[c] = Dn;
    }
    __syncthreads();
    float* obuf = reinterpret_cast<float*>(region);
    auto mpos = [](int d) { return d + (d >> 5); };
    #pragma unroll 1
    for (int n0 = 0; n0 < kNT; n0 += Sh::kRoundNT) {
        #pragma unroll 1
        for (int k = 0; k < kG; ++k) {
            if (grp == k) {
                #pragma unroll
                for (int nl = 0; nl < kHGL; ++nl) {
                    const int n = ns * kHGL + nl;
                    if (n < n0 || n >= n0 + Sh::kRoundNT || n >= kNT) continue;
                    const int ha = n * 8 + 2 * qd;
                    const float ua = __expf(s_m[grp][ha] - s_M[ha]) * kPUnscale;
                    const float ub = __expf(s_m[grp][ha + 1] - s_M[ha + 1]) * kPUnscale;
                    float* oa = obuf + (ha - 8 * n0) * Sh::kOStride;
                    float* ob = oa + Sh::kOStride;
                    #pragma unroll
                    for (int jj = 0; jj < kNJ; ++jj) {
                        const int d0 = mpos(2 * (g * kMB + sl * kNJ + jj)), d1 = d0 + 1;
                        if (k == 0) {
                            oa[d0] = o[nl][jj][0] * ua; ob[d0] = o[nl][jj][1] * ub;
                            oa[d1] = o[nl][jj][2] * ua; ob[d1] = o[nl][jj][3] * ub;
                        } else {
                            oa[d0] += o[nl][jj][0] * ua; ob[d0] += o[nl][jj][1] * ub;
                            oa[d1] += o[nl][jj][2] * ua; ob[d1] += o[nl][jj][3] * ub;
                        }
                    }
                }
            }
            __syncthreads();
        }
        // The partial's lane-strided rows: position i * 32 + lane holds dim
        // lane * VEC_SIZE + i (the layout the merge reads).
        const int c0 = 8 * n0, c1 = min(8 * (n0 + Sh::kRoundNT), Sh::kCols);
        for (int e = tid; e < (c1 - c0) * D; e += kThreads) {
            const int c = c0 + e / D, pos = e % D;
            const int dim = (pos % BDX) * VEC_SIZE + pos / BDX;
            partial_o[o_base + (int64_t)(c / BDY) * o_stride_row + (int64_t)(c % BDY) * o_stride_head
                      + pos] = obuf[(c - c0) * Sh::kOStride + mpos(dim)];
        }
        __syncthreads();
    }
    for (int c = tid; c < Sh::kCols; c += kThreads) {
        float* l = partial_lse + lse_base + (int64_t)(c / BDY) * lse_stride_row
                 + (int64_t)(c % BDY) * lse_stride_head;
        l[0] = s_M[c];
        l[1] = s_D[c];
    }
}
