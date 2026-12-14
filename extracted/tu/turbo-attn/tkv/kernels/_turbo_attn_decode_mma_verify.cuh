// SPDX-License-Identifier: Apache-2.0
// Tensor-core body of the MTP verify split-K kernel (TQ_DECODE_MMA, BLOCK_M 2..12, the host's
// _MTP_BLOCK_M_HARD_MAX).
//
// Included by _turbo_attn_decode.cu ahead of tq_decode_unified_splitk_mtp_kernel,
// which hands a whole CTA to tq_verify_mma_cta when tq_verify_mma_on<Loader>().
//
// Shape. The single-token body (_turbo_attn_decode_mma.cuh) gives each warp
// TOKENS: warp w of kWarps walks sub-tiles w, w + kWarps, ... with a private
// online softmax for the eight heads of its KV head, and the warps' states
// merge once at the end. A verify block adds rows. Each row is one more
// 8-head mma column block against the SAME staged K/V sub-tile, so the
// sub-tile is dequantized once per CTA and every row of the block reuses it:
// the CTA is kWarps token groups x G state units of warps, a warp per unit.
// A unit is a (row, head group) pair: a KV head's query heads run in
// groups of eight (the mma's N; the last pads), as the single-token body
// runs them, so a GQA group of up to 16 is two units per row. The G warps
// of a token group stage its sub-tile together (each its share of the 16
// rows) behind a named barrier of that group only.
//
// Accept-invariance (TKV_ACCEPT_INVARIANT). Verify row r must reproduce, bit
// for bit, the single-token decode of the same token (context causal_r).
// That holds by construction, not by tuning:
//  * every (row, head) runs the same core helpers (_turbo_attn_mma_core.cuh)
//    on the same staged fp16 values, in either TQ_MMA_FAST mode: Q frags per
//    (row, head) row max, scores() per 16-token sub-tile, softmax_tile(),
//    accumulate_pv();
//  * a row's state visits the same sub-tiles in the same order: a token group
//    owns sub-tiles by their absolute index, as the decode's warps do, and a
//    sub-tile with no token in the row's window is skipped for that
//    row, which is what the decode (whose walk ends at causal_r) does;
//  * a token outside the row's window but inside the block's is finite in
//    the staged tile and takes P = 0, so it adds an exact zero to the mma
//    sums where the decode adds 0 * 0;
//  * the warps' states merge in the decode's order (store_o, then a sum over
//    warps from 0.0f, the LSE from the same max / exp sum).
// What the pin must still hold equal is the structure: one split and the
// same TILE_TOKENS (so the same kWarps).
#pragma once

// Whether the verify kernel runs the tensor-core body: exactly when the
// single-token kernel of the same build does, so the two sides of an
// accept-invariant pair never run different bodies.
template <typename Loader>
__host__ __device__ constexpr bool tq_verify_mma_on()
{
    // The single-token narrow body's head dims (64 / 128 / 256: a row's O
    // fragments stay in its warp's registers) and up to 16 query heads per
    // KV head (two 8-head groups, a warp each). head_dim 512 is the wide
    // body's.
    // The codec loader and a 16-bit Q, as the single-token body first ran.
    if constexpr (std::is_same_v<Loader, BypassDecodeLoader>) {
        return TQ_BLOCK_M > 1 && tq_decode_mma_on<Loader>()
            && !tq_decode_mma_wide_on<Loader>()
            && (VEC_SIZE == 2 || VEC_SIZE == 4 || VEC_SIZE == 8)
            && BDY <= 2 * tq_mma::kHeads && !TQ_FUSE_Q_ROT
            && !EMIT_AGING_SCORES
            && (std::is_same_v<typename Loader::SmemDtype, __half>
                || std::is_same_v<typename Loader::SmemDtype, __nv_bfloat16>);
    } else if constexpr (std::is_same_v<Loader, TkvDecodeLoader>) {
        return TQ_BLOCK_M > 1 && tq_decode_mma_on<Loader>() && (VEC_SIZE == 2 || VEC_SIZE == 4 || VEC_SIZE == 8)
            && BDY <= 2 * tq_mma::kHeads && !TQ_FUSE_Q_ROT
            && !EMIT_AGING_SCORES && std::is_same_v<typename Loader::SmemDtype, __half>;
    } else {
        return false;
    }
}

// The MTP kernel's minimum-blocks hint for `Loader`. The hint is sized for
// the SIMT body's CTA; the tensor-core body's CTA is several times wider and
// its SMEM, not its registers, sets how many fit, so a register cap derived
// from the hint only spills it.
template <typename Loader>
__host__ __device__ constexpr int tq_mtp_min_blocks()
{
    if constexpr (tq_verify_mma_on<Loader>()) return 1;
    return TQ_MTP_MIN_BLOCKS_PER_SM > 0 ? TQ_MTP_MIN_BLOCKS_PER_SM : 1;
}

// 8-head column groups of a KV head's query heads (the mma's N).
__host__ __device__ constexpr int tq_verify_mma_head_groups()
{
    return (BDY + tq_mma::kHeads - 1) / tq_mma::kHeads;
}
// Row packing (TQ_VERIFY_PACK). A KV head with fewer than eight query heads
// leaves the rest of the mma's eight columns as zero padding, and a column is
// independent of its neighbours: its Q fragments carry their own scale, its
// scores, running max and sum and its O column never mix with another's. So
// the block's (row, head) pairs fill the columns in order, slot c holding head
// c % BDY of row c / BDY, and a unit is eight consecutive slots rather than
// one row: two rows of a three-head group are one warp per token group, the
// single-token launch's shape, against the same staged K/V sub-tile.
#ifndef TQ_VERIFY_PACK
#define TQ_VERIFY_PACK 0
#endif
__host__ __device__ constexpr bool tq_verify_mma_pack()
{
    return TQ_VERIFY_PACK && BDY < tq_mma::kHeads;
}
// The (row of the CTA, head of the KV head) a column slot of the CTA holds,
// slot = unit * 8 + column; `ok` is false on a padding column.
struct TqVerifySlot { int row, head; bool ok; };
__host__ __device__ constexpr TqVerifySlot tq_verify_mma_slot(int slot)
{
    if (tq_verify_mma_pack())
    {
        const bool ok = slot < MTP_ROW_TILE * BDY;
        return {ok ? slot / BDY : MTP_ROW_TILE - 1, slot % BDY, ok};
    }
    const int u = slot / tq_mma::kHeads, hg = tq_verify_mma_head_groups();
    const int head = (u % hg) * tq_mma::kHeads + slot % tq_mma::kHeads;
    return {u / hg, head, head < BDY};
}
// State units per CTA of the verify body: a warp per (row, head group).
// (Two rows per warp on the mma's M -- S = Q K^T with K the B operand --
// loads each fragment once for both and needs no score transpose, but
// halves the warps that stage and walk a sub-tile; it measured no faster
// at block_m 8 and slower at 2.)
__host__ __device__ constexpr int tq_verify_mma_groups()
{
    if (tq_verify_mma_pack())
        return (MTP_ROW_TILE * BDY + tq_mma::kHeads - 1) / tq_mma::kHeads;
    return MTP_ROW_TILE * tq_verify_mma_head_groups();
}
// Staging warps per token group (TQ_VERIFY_STAGE_WARPS). The warps of a token group dequantise its
// sub-tile together, each its share of the 16 rows, so a block whose rows pack into few units would
// stage with few warps. Staging and state are separate jobs: the group keeps this many warps for the
// staging, and only the first tq_verify_mma_groups() of them hold a unit and run the mma against the
// staged tile; the rest idle through it. 0: the units stage alone.
#ifndef TQ_VERIFY_STAGE_WARPS
#define TQ_VERIFY_STAGE_WARPS 0
#endif
__host__ __device__ constexpr int tq_verify_mma_stage_units()
{
    return TQ_VERIFY_STAGE_WARPS > tq_verify_mma_groups() ? TQ_VERIFY_STAGE_WARPS
                                                          : tq_verify_mma_groups();
}
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_verify_mma_block_size()
{
    return BDX * tq_decode_mma_warps<Loader>() * tq_verify_mma_stage_units();
}

// Dynamic SMEM ahead of the codec tables: per token group, the K and the V
// sub-tile and the cp.async ring (codec), or the 3 half-sub-tile stages (bypass).
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_verify_mma_group_bytes()
{
    if constexpr (tq_mma_bypass_v<Loader>) {
        return tq_decode_mma_stages<Loader>() * tq_decode_mma_stage_bytes<Loader>();
    } else {
        return 2 * tq_mma::kSub * (HEAD_DIM_V + tq_mma::kRowPad) * (int)sizeof(__half)
             + tq_mma::kStages * tq_decode_mma_stage_bytes<TkvDecodeLoader>();
    }
}
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_verify_mma_kv_bytes()
{
    return tq_decode_mma_warps<Loader>() * tq_verify_mma_group_bytes<Loader>();
}
// Dynamic SMEM after the codec tables: each unit's Q fragments (a word per
// (chunk, lane)) and each warp's score scratch. They scale with the units and
// warps a CTA holds, so in static SMEM they cap a head_dim 256 block at the
// 48 KB static limit long before the dynamic budget binds.
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_verify_mma_codec_bytes()
{
    return (Loader::template codec_smem_floats<K_BIT_WIDTH, V_BIT_WIDTH>() * (int)sizeof(float) + 15)
         / 16 * 16;
}
__host__ __device__ constexpr int tq_verify_mma_qf_bytes()
{
    return tq_verify_mma_groups() * (HEAD_DIM_V / 8) * BDX * (int)sizeof(uint32_t);
}
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_verify_mma_scratch_bytes()
{
    return tq_decode_mma_warps<Loader>() * tq_verify_mma_groups() * tq_mma::kScratchFloats
         * (int)sizeof(float);
}
// All of the body's dynamic SMEM (what the launch requests).
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_verify_mma_smem_bytes()
{
    return tq_verify_mma_kv_bytes<Loader>() + tq_verify_mma_codec_bytes<Loader>() + tq_verify_mma_qf_bytes()
         + tq_verify_mma_scratch_bytes<Loader>();
}

// One piece of a KV head's scan: tokens [split_start, split_end) of
// sequence batch_idx, rows row_off .. row_off + M - 1 of its block, written
// at o_base / lse_base (the split's slot, the KV head's first head) plus the
// row and head strides. The split launch hands each CTA one
// (tq_verify_mma_cta); the stream-K body hands a CTA several.
template <typename Loader, typename RangePolicy, typename OutputPolicy>
__device__ __forceinline__ void tq_verify_mma_piece(
    const TqIoDtype* __restrict__ q,
    const uint8_t* __restrict__ cache,
    const typename Loader::LoaderTensors& lt,
    const int32_t* __restrict__ page_indices,
    float* __restrict__ partial_o,
    float* __restrict__ partial_lse,
    const int64_t token_stride, const int64_t page_stride,
    const int num_kv_heads, const int head_dim, const int page_size,
    const int q_stride_seq, const int q_stride_tok, const int q_stride_h,
    const int batch_idx, const int kv_head_idx, const int row_off,
    const int p_start, const int seq_len, const int split_start, const int split_end,
    const int64_t o_base, const int o_stride_row, const int o_stride_head,
    const int64_t lse_base, const int lse_stride_row, const int lse_stride_head,
    const int sliding_window, const TqScoreMod& sm_base)
{
    using namespace tq_mma;
    using MT = typename Loader::SmemDtype;
    constexpr bool kBypass = tq_mma_bypass_v<Loader>;
    constexpr int kWarps = tq_decode_mma_warps<Loader>();  // token groups
    constexpr int kG = tq_verify_mma_groups();     // state units (row, head group)
    constexpr int kS = tq_verify_mma_stage_units();  // warps of a token group; the first kG hold units
    constexpr int kHG = tq_verify_mma_head_groups();
    constexpr int kRows = OutputPolicy::M;         // rows this CTA owns
    // Columns a unit writes: the KV head's own under one group, else all
    // eight (padding columns are skipped).
    constexpr bool kPack = tq_verify_mma_pack();
    constexpr int kHU = (kHG == 1 && !kPack) ? BDY : kHeads;
    constexpr int kBlock = tq_verify_mma_block_size<Loader>();
    constexpr int D = HEAD_DIM_V;
    constexpr int kStride = D + kRowPad;
    constexpr int kChunks = D / 8;
    constexpr int kMBlocks = D / 16;
    constexpr int kKvBytes = tq_verify_mma_kv_bytes<Loader>();
    constexpr int kQStride = D + 8;
    constexpr int kOStride = D + 4;
    // Units whose Q rows (prologue: token group 0's K and V tiles, clear of
    // the rings already filling for codec; all staging bytes for bypass since
    // build_q runs ahead of the bypass cp.async ring) / warp outputs (merge:
    // all the staging bytes) fit at once.
    constexpr int kQRowsPerRound =
        (kBypass ? kKvBytes : (2 * kSub * kStride * 2)) / (kHeads * kQStride * 4);
    constexpr int kORowsPerRound = kKvBytes / (kWarps * kHeads * kOStride * 4);
    static_assert(kQRowsPerRound >= 1 && kORowsPerRound >= 1,
                  "Q prologue / merge rows must fit the staging SMEM");
    static_assert(kWarps <= 8 && kWarps * kS <= 32, "named barriers 1..8, 1024 threads");

    const int tx = threadIdx.x;
    const int wid = threadIdx.y;
    const int w = wid % kWarps;   // token group
    const int u = wid / kWarps;   // warp of the token group; a state unit (eight column slots) below kG
    const bool has_unit = u < kG;
    const int g = tx >> 2;
    // This lane's column: its row of the CTA and head of the KV head (a staging-only warp reads
    // unit 0's, and never uses them).
    const TqVerifySlot sl = tq_verify_mma_slot((has_unit ? u : 0) * kHeads + g);
    const int r_l = sl.row, h_l = sl.head;
    // The rows the unit's columns span (one row unless packed).
    const int r_first = tq_verify_mma_slot((has_unit ? u : 0) * kHeads).row;
    const int r_last = tq_verify_mma_slot((has_unit ? u : 0) * kHeads + kHeads - 1).row;
    const int qd = tx & 3;
    const int tid = wid * BDX + tx;

    constexpr int M_TOTAL = OutputPolicy::M_TOTAL;
    // A head group under 8 pads the mma's N with zero heads, as in the
    // single-token body: their scores are 0 and their outputs never written.
    const int head0 = kv_head_idx * BDY;
    // The block's leftmost row's causal end (the scan range's anchor).
    const int block_causal = seq_len - M_TOTAL + 1;
    auto lse_at = [&](int r, int h) {
        return lse_base + (row_off + r) * lse_stride_row + h * lse_stride_head;
    };

    extern __shared__ __align__(128) uint8_t smem_raw[];  // cp.async stage phase, see _turbo_attn_decode.cu
    float* codec_smem = reinterpret_cast<float*>(smem_raw + kKvBytes);
    Loader::template load_codec_smem<K_BIT_WIDTH, V_BIT_WIDTH>(codec_smem, lt, tid, kBlock);

    static_assert(kRows == MTP_ROW_TILE && kG == tq_verify_mma_groups(),
                  "the dynamic SMEM carve is sized by MTP_ROW_TILE rows' units");
    static_assert(tq_verify_mma_codec_bytes<Loader>() % 16 == 0 && tq_verify_mma_qf_bytes() % 16 == 0
                  && (kScratchFloats * sizeof(float)) % 16 == 0,
                  "Q fragments and score scratch stay 16-byte aligned");
    uint32_t (*s_qf)[kChunks * BDX] = reinterpret_cast<uint32_t (*)[kChunks * BDX]>(
        smem_raw + kKvBytes + tq_verify_mma_codec_bytes<Loader>());
    float (*s_s)[kScratchFloats] = reinterpret_cast<float (*)[kScratchFloats]>(
        smem_raw + kKvBytes + tq_verify_mma_codec_bytes<Loader>() + tq_verify_mma_qf_bytes());
    __shared__ float s_m[kWarps][kG][kHeads];
    __shared__ float s_d[kWarps][kG][kHeads];

#if TQ_RING
    // The zone opens below the window of the block's first row, the widest:
    // row r reads the ring from its own window start, rz.win + r (the start
    // the single-token decode of its token uses), so a position between two
    // rows' starts is a ring value for one and a code value for the other.
    // Sub-tile aligned, as the single-token body's zone is, so no sub-tile is
    // split between the codec walk and the zone.
    const TkvDecodeLoader::RingZone rz =
        TkvDecodeLoader::ring_zone<kSub>(lt, block_causal, split_start, split_end);
#endif
    __syncthreads();

    // ── Q: each unit's heads as fp32 through the staging bytes (the values
    // the single-token prologue stages), then that unit's fragments. Run
    // after the walk's first loads are issued, so their latency hides it.
    float q_unscale;
    auto build_q = [&]() {
        float* s_q = reinterpret_cast<float*>(smem_raw);
        #pragma unroll 1
        for (int u0 = 0; u0 < kG; u0 += kQRowsPerRound) {
            const int nu = min(kQRowsPerRound, kG - u0);
            for (int i = tid; i < nu * kHeads * D; i += kBlock) {
                const int uu = i / (kHeads * D), d = i % D;
                const TqVerifySlot qs = tq_verify_mma_slot((u0 + uu) * kHeads + (i / D) % kHeads);
                const int h = qs.head;
                const TqIoDtype* q_row = q + batch_idx * q_stride_seq
                    + (row_off + qs.row) * q_stride_tok + (head0 + h) * q_stride_h;
                float v;
                if (!qs.ok)
                    v = 0.0f;
                else if constexpr (LOGICAL_HEAD_DIM == HEAD_DIM_V || TQ_FUSE_OSCAR_Q)
                    v = tq_elem2float(q_row[d]);
                else
                    v = d < LOGICAL_HEAD_DIM ? tq_elem2float(q_row[d]) : 0.0f;
                if constexpr (Loader::folds_q_scale) {
                    float qa[1] = {v};
                    Loader::template apply_q_scale<1>(qa, lt);
                    v = qa[0];
                }
                s_q[(uu * kHeads + (i / D) % kHeads) * kQStride + d] = v;
            }
            __syncthreads();
            if (u >= u0 && u < u0 + nu) {
                q_unscale = build_q_frags<D, 1, MT>(
                    s_q + ((u - u0) * kHeads + g) * kQStride, s_qf[u], w == 0);
            }
            __syncthreads();
        }
    };

    // This column's row window [lo_r, causal_r) and its running state, and
    // the span of the unit's rows' windows (which sub-tiles the warp scores).
    float o[kMBlocks][4];
    float m_run = -1e30f, d_run = 0.0f;
    const int row_hi = block_causal + row_off + r_l;
    const int row_lo = RangePolicy::row_lo_for(row_hi, sliding_window);
    const int unit_lo = RangePolicy::row_lo_for(block_causal + row_off + r_first, sliding_window);
    const int unit_hi = block_causal + row_off + r_last;
    #pragma unroll
    for (int mb = 0; mb < kMBlocks; ++mb) o[mb][0] = o[mb][1] = o[mb][2] = o[mb][3] = 0.0f;
    // Rows of the whole CTA: which sub-tiles anyone needs (group-uniform).
    const int cta_lo = RangePolicy::row_lo_for(block_causal + row_off, sliding_window);
    const int cta_hi = block_causal + row_off + kRows;
    // Bit t: token t0 + t of the sub-tile lies in [lo, hi).
    auto range_bits = [](int t0, int lo, int hi) -> unsigned {
        const int a = min(max(lo - t0, 0), kSub);
        const int b = min(max(hi - t0, 0), kSub);
        return b > a ? (((1u << b) - 1u) & ~((1u << a) - 1u)) : 0u;
    };

    constexpr int kStageBytes = tq_decode_mma_stage_bytes<Loader>();
    static_assert((kSub * kStride * 2) % 16 == 0 && kStageBytes % 16 == 0
                  && tq_verify_mma_group_bytes<Loader>() % 16 == 0,
                  "cp.async ring stages must stay 16-byte aligned");
    uint8_t* group_smem = smem_raw + w * tq_verify_mma_group_bytes<Loader>();
    __half* k_sub = reinterpret_cast<__half*>(group_smem);
    __half* v_sub = k_sub + kSub * kStride;
    uint8_t* ring = reinterpret_cast<uint8_t*>(v_sub + kSub * kStride);
    float* scratch = &s_s[has_unit ? wid : 0][0];

    // The token group's warps only: a named barrier per group (0 is
    // __syncthreads), or the warp itself when the group is one warp.
    auto group_sync = [&]() {
        if constexpr (kS == 1) {
            __syncwarp();
        } else {
            asm volatile("bar.sync %0, %1;" :: "r"(1 + w), "r"(kS * BDX) : "memory");
        }
    };

    // This warp's unit (unless only CTA row `only` is asked for) against the
    // staged sub-tile at t0, restricted to [lo, hi) (the walk or the ring
    // zone).
    // A warp scores a sub-tile when any of its rows reads it (warp-uniform:
    // the helpers shuffle and share scratch across the warp). A column whose
    // row does not read it takes an empty `live`: no max, P = 0 and a
    // rescale of exactly 1, which leaves its (m, d, O) bit for bit.
    auto compute = [&](int t0, int lo, int hi, int only = -1) {
        if (!has_unit) return;
        if (only >= 0 && (only < r_first || only > r_last)) return;
        const int a_lo = only >= 0 ? RangePolicy::row_lo_for(block_causal + row_off + only,
                                                             sliding_window) : unit_lo;
        const int a_hi = only >= 0 ? block_causal + row_off + only : unit_hi;
        if (range_bits(t0, max(lo, a_lo), min(hi, a_hi))) {
            const unsigned live = (only >= 0 && r_l != only)
                ? 0u : range_bits(t0, max(lo, row_lo), min(hi, row_hi));
            float s[4];
            scores<D, 1>(k_sub, kStride, s_qf[u], scratch, q_unscale, s);
            // Row r of the block is the token at block_causal + row_off + r - 1.
            score_mod4(s,
                       tq_score_mod_at(sm_base, block_causal + row_off + r_l - 1,
                                       batch_idx * M_TOTAL + row_off + r_l),
                       head0 + h_l, sl.ok, t0);
            const PFrag pf = softmax_tile(s, live, m_run, d_run);
            accumulate_pv<D>(v_sub, kStride, pf, o);
        }
    };

#if TQ_RING
    const int walk_hi = rz.lo;
#else
    const int walk_hi = split_end;
#endif
    const int walk_lo = split_start;
    constexpr int kStep = kWarps * kSub;
    // Token group w owns the sub-tiles whose absolute index t0 / 16 is w mod
    // kWarps, as in the single-token body: which group folds a token, and so
    // the order the merge combines it in, depends on the token alone and not
    // on where the walk starts (a verify block's window starts below its
    // rows' decodes).
    auto first_of = [&](int lo) -> int {
        const int s0 = (lo / kSub) * kSub;
        return s0 + ((w - (s0 / kSub) % kWarps + kWarps) % kWarps) * kSub;
    };
    if constexpr (kBypass) {
        build_q();
        constexpr int kCh = tq_mma_bypass_chunk();
        constexpr int kCpr = D * 2 / kCh;
        constexpr int kLogicalB = LOGICAL_HEAD_DIM * 2;
        static_assert(kLogicalB % kCh == 0, "the logical row is whole chunks");
        auto issue_side = [&](int t0, bool is_v, int slot_i) {
            const int tr = t0 + (tx & (kSub - 1));
            long long slot = 0;
            if (tr >= walk_lo && tr < walk_hi) {
                int pidx, entry;
                tq_compute_page_entry(tr, p_start, page_size, page_indices, pidx, entry);
                slot = (long long)tq_slot_offset(pidx, page_stride, entry, token_stride);
            }
            const int base = is_v ? lt.v_off + kv_head_idx * lt.v_dim_bytes
                                  : lt.k_off + kv_head_idx * lt.k_dim_bytes;
            MT* st = reinterpret_cast<MT*>(group_smem + slot_i * kStageBytes);
            for (int idx = u * BDX + tx; idx < kSub * kCpr; idx += kS * BDX) {
                const int r = idx / kCpr;
                const int ch = idx % kCpr;
                const long long sl = __shfl_sync(kFull, slot, r);
                const int t = t0 + r;
                const bool in = t >= walk_lo && t < walk_hi;
                const int nb = ch * kCh < kLogicalB ? kCh : 0;
                cp_async_zfill<kCh>(st + r * kStride + ch * (kCh / 2),
                                    in ? cache + sl + base + ch * kCh : cache, in ? nb : 0);
            }
        };
        const int first = first_of(walk_lo);
        if (first < walk_hi) issue_side(first, false, 0);
        cp_async_commit();
        if (first < walk_hi) issue_side(first, true, 1);
        cp_async_commit();
        if (first + kStep < walk_hi) issue_side(first + kStep, false, 2);
        cp_async_commit();
        int n = 0;
        for (int t0 = first; t0 < walk_hi; t0 += kStep, ++n) {
            cp_async_wait<1>();
            group_sync();
            const int sk = (2 * n) % 3, sv = (2 * n + 1) % 3;
            const MT* k_tile = reinterpret_cast<const MT*>(group_smem + sk * kStageBytes);
            const MT* v_tile = reinterpret_cast<const MT*>(group_smem + sv * kStageBytes);
            const bool any = range_bits(t0, max(walk_lo, cta_lo), min(walk_hi, cta_hi)) != 0u;
            bool did_scores = false;
            PFragT<MT> pf{};
            if (any && has_unit
                && range_bits(t0, max(walk_lo, unit_lo), min(walk_hi, unit_hi))) {
                const unsigned live = range_bits(t0, max(walk_lo, row_lo), min(walk_hi, row_hi));
                float s[4];
                scores<D, 1, MT>(k_tile, kStride, s_qf[u], scratch, q_unscale, s);
                score_mod4(s,
                           tq_score_mod_at(sm_base, block_causal + row_off + r_l - 1,
                                           batch_idx * M_TOTAL + row_off + r_l),
                           head0 + h_l, sl.ok, t0);
                pf = softmax_tile<MT>(s, live, m_run, d_run);
                did_scores = true;
            }
            group_sync();
            if (t0 + kStep < walk_hi) issue_side(t0 + kStep, true, sk);
            cp_async_commit();
            if (did_scores) {
                accumulate_pv<D, MT>(v_tile, kStride, pf, o);
            }
            group_sync();
            if (t0 + 2 * kStep < walk_hi) issue_side(t0 + 2 * kStep, false, sv);
            cp_async_commit();
        }
        cp_async_wait<0>();
    } else {
        constexpr int kRowB = Loader::template async_row_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
        // All lanes of the group issue a row's copies: 2 * kS lanes per row.
        auto issue = [&](int t0, int stage_i) {
            const int r = tx >> 1;
            const int t = t0 + r;
            if (t < walk_lo || t >= walk_hi) return;
            int pidx, entry;
            tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
            Loader::template issue_async_row<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                ring + stage_i * kStageBytes + r * kRowB,
                cache + tq_slot_offset(pidx, page_stride, entry, token_stride),
                entry, kv_head_idx, u * 2 + (tx & 1), 2 * kS, lt);
        };
        // This warp's share of a landed sub-tile's rows, K and V; rows outside
        // [walk_lo, walk_hi) are zero.
        auto stage = [&](int t0, int stage_i) {
            const uint8_t* st = ring + stage_i * kStageBytes;
            #pragma unroll
            for (int r = u; r < kSub; r += kS) {
                const int t = t0 + r;
                __half* kr = k_sub + r * kStride;
                __half* vr = v_sub + r * kStride;
                if (t >= walk_lo && t < walk_hi) {
                    Loader::template store_side_from_async_row<false, K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                        kr, tx, st + r * kRowB, kv_head_idx, codec_smem, lt);
                    Loader::template store_side_from_async_row<true, K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                        vr, tx, st + r * kRowB, kv_head_idx, codec_smem, lt);
                } else {
                    tq_zero_smem_slice<VEC_SIZE>(kr, tx);
                    tq_zero_smem_slice<VEC_SIZE>(vr, tx);
                }
            }
        };
        const int first = first_of(walk_lo);
        #pragma unroll
        for (int i = 0; i < kStages - 1; ++i) {
            if (first + i * kStep < walk_hi) issue(first + i * kStep, i);
            cp_async_commit();
        }
        build_q();
        int n = 0;
        for (int t0 = first; t0 < walk_hi; t0 += kStep, ++n) {
            const int ahead = t0 + (kStages - 1) * kStep;
            if (ahead < walk_hi) issue(ahead, (n + kStages - 1) % kStages);
            cp_async_commit();
            cp_async_wait<kStages - 1>();
            // The group's copies have landed and its warps are done with the
            // previous sub-tile.
            group_sync();
            const bool any = range_bits(t0, max(walk_lo, cta_lo), min(walk_hi, cta_hi)) != 0u;
            if (any) stage(t0, n % kStages);
            group_sync();
            if (any) compute(t0, walk_lo, walk_hi);
        }
        cp_async_wait<0>();
    }

#if TQ_RING
    // ── The ring's zone, as in the single-token body: each position from its
    // ring row when the row holds its slot and the position is in the row's
    // window, else from its codes.
    {
        const int zlo = rz.lo, zhi = rz.lo + rz.n;
        // Window starts of this CTA's first and last rows.
        const int th_first = rz.win + row_off;
        const int th_last = th_first + kRows - 1;
        // This warp's share of the sub-tile at t0, the ring read from `th`.
        auto stage_zone = [&](int t0, int th) {
            #pragma unroll 1
            for (int r = u; r < kSub; r += kS) {
                const int t = t0 + r;
                __half* kr = k_sub + r * kStride;
                __half* vr = v_sub + r * kStride;
                if (t >= zlo && t < zhi) {
                    int pidx, entry;
                    tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
                    const int ri = t >= th
                        ? (int)TkvDecodeLoader::ring_entry(lt, (int64_t)pidx * page_size + entry)
                        : -1;
                    if (ri >= 0) {
                        typename TkvDecodeLoader::template RingRaw<VEC_SIZE> rr;
                        TkvDecodeLoader::fetch_ring_raw<VEC_SIZE>(
                            rr, lt, ri, kv_head_idx, num_kv_heads, head_dim, tx);
                        TkvDecodeLoader::store_ring_side_from_raw<false, VEC_SIZE>(kr, tx, rr);
                        TkvDecodeLoader::store_ring_side_from_raw<true, VEC_SIZE>(vr, tx, rr);
                    } else {
                        Loader::template store_side_from_cache<false, K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                            kr, tx, cache, pidx, page_stride, entry, token_stride,
                            kv_head_idx, codec_smem, lt);
                        Loader::template store_side_from_cache<true, K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                            vr, tx, cache, pidx, page_stride, entry, token_stride,
                            kv_head_idx, codec_smem, lt);
                    }
                } else {
                    tq_zero_smem_slice<VEC_SIZE>(kr, tx);
                    tq_zero_smem_slice<VEC_SIZE>(vr, tx);
                }
            }
        };
        #pragma unroll 1
        for (int t0 = first_of(zlo); t0 < zhi; t0 += kStep) {
            if (range_bits(t0, max(zlo, cta_lo), min(zhi, cta_hi)) == 0u) continue;
            if (range_bits(t0, th_first, th_last) == 0u) {
                // Every row reads the same values here.
                group_sync();
                stage_zone(t0, th_first);
                group_sync();
                compute(t0, zlo, zhi);
            } else {
                // Positions between the rows' window starts: each row gets
                // the sub-tile its own decode stages. Only the window's lower
                // edge (at most two sub-tiles of a split) takes this path.
                #pragma unroll 1
                for (int rr = 0; rr < kRows; ++rr) {
                    group_sync();
                    stage_zone(t0, th_first + rr);
                    group_sync();
                    compute(t0, zlo, zhi, rr);
                }
            }
        }
    }
#endif

    // ── Merge the token groups' states per unit, in the single-token body's
    // order: one group writes its state as the split's; several store_o
    // scaled by exp(m_w - max), then a sum over groups from 0.
    auto o_at = [&](int r, int h) {
        return o_base + (row_off + r) * o_stride_row + h * o_stride_head;
    };
    const float dq = quad_sum(d_run);
    if constexpr (kWarps == 1) {
        if (!has_unit) return;
        // Lane-strided row: position (dim % VEC) * 32 + dim / VEC.
        #pragma unroll
        for (int mb = 0; mb < kMBlocks; ++mb) {
            #pragma unroll
            for (int i = 0; i < 4; ++i) {
                const int dim = mb * 16 + g + (i >> 1) * 8;
                const TqVerifySlot os = tq_verify_mma_slot(u * kHeads + 2 * qd + (i & 1));
                if (os.ok)
                    partial_o[o_at(os.row, os.head) + (dim % VEC_SIZE) * BDX + dim / VEC_SIZE] =
                        o[mb][i] * kPUnscale;
            }
        }
        if (qd == 0 && sl.ok) {
            partial_lse[lse_at(r_l, h_l) + 0] = m_run;
            partial_lse[lse_at(r_l, h_l) + 1] = dq;
        }
        return;
    }
    if (qd == 0 && has_unit) {
        s_m[w][u][g] = m_run;
        s_d[w][u][g] = dq;
    }
    // Every walk is done: the staging bytes become the merge buffer.
    __syncthreads();
    float* s_o = reinterpret_cast<float*>(smem_raw);
    #pragma unroll 1
    for (int u0 = 0; u0 < kG; u0 += kORowsPerRound) {
        const int nu = min(kORowsPerRound, kG - u0);
        if (u >= u0 && u < u0 + nu) {
            float ma = -1e30f, mbx = -1e30f;
            #pragma unroll
            for (int ww = 0; ww < kWarps; ++ww) {
                ma = fmaxf(ma, s_m[ww][u][2 * qd]);
                mbx = fmaxf(mbx, s_m[ww][u][2 * qd + 1]);
            }
            store_o<D>(o, __expf(s_m[w][u][2 * qd] - ma), __expf(s_m[w][u][2 * qd + 1] - mbx),
                       s_o + ((u - u0) * kWarps + w) * kHeads * kOStride, kOStride);
        }
        __syncthreads();
        // partial_o's lane-strided row: position i * 32 + lane holds dim
        // lane * VEC_SIZE + i (the layout the split reduce reads).
        for (int idx = tid; idx < nu * kHU * D; idx += kBlock) {
            const int uu = idx / (kHU * D), h = (idx / D) % kHU, pos = idx % D;
            const TqVerifySlot ms = tq_verify_mma_slot((u0 + uu) * kHeads + h);
            if (!ms.ok) continue;
            const int dim = (pos % BDX) * VEC_SIZE + pos / BDX;
            float sum = 0.0f;
            #pragma unroll
            for (int ww = 0; ww < kWarps; ++ww)
                sum += s_o[((uu * kWarps + ww) * kHeads + h) * kOStride + dim];
            partial_o[o_at(ms.row, ms.head) + pos] = sum;
        }
        __syncthreads();
    }
    for (int i = tid; i < kG * kHU; i += kBlock) {
        const int uu = i / kHU, h = i % kHU;
        const TqVerifySlot ls = tq_verify_mma_slot(uu * kHeads + h);
        if (!ls.ok) continue;
        float m = -1e30f;
        #pragma unroll
        for (int ww = 0; ww < kWarps; ++ww) m = fmaxf(m, s_m[ww][uu][h]);
        float d = 0.0f;
        #pragma unroll
        for (int ww = 0; ww < kWarps; ++ww) d = __fmaf_rn(s_d[ww][uu][h], __expf(s_m[ww][uu][h] - m), d);
        partial_lse[lse_at(ls.row, ls.head) + 0] = m;
        partial_lse[lse_at(ls.row, ls.head) + 1] = d;
    }
}

// The split launch's CTA: its (sequence, KV head, split, row group) from the
// block index, the split's slice of the block's scan range, then the piece.
template <typename Loader, typename RangePolicy, typename OutputPolicy>
__device__ __forceinline__ void tq_verify_mma_cta(
    const TqIoDtype* __restrict__ q,
    const uint8_t* __restrict__ cache,
    const typename Loader::LoaderTensors& lt,
    const int32_t* __restrict__ page_indices,
    const int32_t* __restrict__ page_indptr,
    const int32_t* __restrict__ last_page_len,
    float* __restrict__ partial_o,
    float* __restrict__ partial_lse,
    const int64_t token_stride, const int64_t page_stride,
    const int num_kv_heads, const int head_dim, const int page_size,
    const int q_stride_seq, const int q_stride_tok, const int q_stride_h,
    const int num_splits,
    const int o_stride_batch, const int o_stride_split,
    const int o_stride_row, const int o_stride_head,
    const int lse_stride_batch, const int lse_stride_split,
    const int lse_stride_row, const int lse_stride_head,
    const int sliding_window, const TqScoreMod& sm_base)
{
    constexpr int kRows = OutputPolicy::M;
    constexpr int M_TOTAL = OutputPolicy::M_TOTAL;
    constexpr int NUM_ROW_GROUPS = OutputPolicy::NUM_ROW_GROUPS;
    constexpr int kBlock = tq_verify_mma_block_size<Loader>();
    const int tid = threadIdx.y * BDX + threadIdx.x;
    const int bx = blockIdx.x;
    const int row_group = (NUM_ROW_GROUPS > 1) ? (bx % NUM_ROW_GROUPS) : 0;
    const int bx_kv = (NUM_ROW_GROUPS > 1) ? (bx / NUM_ROW_GROUPS) : bx;
    const int row_off = row_group * kRows;
    const int split_idx = bx_kv % num_splits;
    const int tmp2 = bx_kv / num_splits;
    const int kv_head_idx = tmp2 % num_kv_heads;
    const int batch_idx = tmp2 / num_kv_heads;
    const int head0 = kv_head_idx * BDY;

    const int p_start = page_indptr[batch_idx];
    const int num_pages = page_indptr[batch_idx + 1] - p_start;
    const int seq_len = (num_pages > 0)
        ? (num_pages - 1) * page_size + last_page_len[batch_idx] : 0;
    // The grid scan range comes from the BLOCK's leftmost row, as in the SIMT
    // verify, so every row group partitions KV identically.
    const int block_causal = seq_len - M_TOTAL + 1;
    const int scan_lo = RangePolicy::scan_lo(seq_len, sliding_window, block_causal);
    const int scan_hi = RangePolicy::scan_hi(seq_len, sliding_window);
    const int scan_len = scan_hi - scan_lo;
    const int tokens_per_split = (scan_len > 0) ? (scan_len + num_splits - 1) / num_splits : 0;
    const int split_start = scan_lo + split_idx * tokens_per_split;
    const int split_end = (scan_len > 0) ? min(split_start + tokens_per_split, scan_hi) : scan_lo;
    const bool is_null = (seq_len == 0) || (scan_len <= 0) || (split_start >= scan_hi)
                         || (split_end <= split_start);
    const int64_t o_base = (int64_t)batch_idx * o_stride_batch + (int64_t)split_idx * o_stride_split
                         + (int64_t)head0 * o_stride_head;
    const int64_t lse_base = (int64_t)batch_idx * lse_stride_batch
                           + (int64_t)split_idx * lse_stride_split + (int64_t)head0 * lse_stride_head;
    if (is_null) {
        for (int i = tid; i < kRows * BDY; i += kBlock) {
            const int64_t at = lse_base + (row_off + i / BDY) * lse_stride_row
                             + (i % BDY) * lse_stride_head;
            partial_lse[at + 0] = -1e30f;
            partial_lse[at + 1] = 0.0f;
        }
        return;
    }
    tq_verify_mma_piece<Loader, RangePolicy, OutputPolicy>(
        q, cache, lt, page_indices, partial_o, partial_lse, token_stride, page_stride,
        num_kv_heads, head_dim, page_size, q_stride_seq, q_stride_tok, q_stride_h,
        batch_idx, kv_head_idx, row_off, p_start, seq_len, split_start, split_end,
        o_base, o_stride_row, o_stride_head, lse_base, lse_stride_row, lse_stride_head,
        sliding_window, sm_base);
}
