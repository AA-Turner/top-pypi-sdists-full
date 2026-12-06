// SPDX-License-Identifier: Apache-2.0
// Tensor-core body of the split-K decode at head_dim 512 (TQ_DECODE_MMA,
// VEC_SIZE 16): Gemma-4's full-attention layers, over the codec cache
// (TkvDecodeLoader) or a raw 16-bit slab (BypassDecodeLoader), for the
// single-token kernel and the MTP verify kernel alike.
//
// Included by _turbo_attn_decode_mma.cuh. The D <= 256 body gives each warp
// whole 16-token sub-tiles; at D = 512 that tile, its cp.async ring and an
// O^T fragment of D / 16 x 4 floats per lane do not fit a warp. So here the
// HEAD DIM is split: a token group of kDW = D / 128 slices walks one sub-tile
// at a time, each slice owning 128 dims of it. A slice copies only its bytes
// (its own cp.async ring), stages them into its own 16 x 128 tile and runs
// the core's chunk tree over it; the slices' partial Q.K^T sums meet in SMEM,
// where every warp of the group combines them in the same fixed order (so
// every warp holds the same scores and the same softmax state), and each
// warp then runs P.V into its own 128 output dims (o[8][4] per lane and row).
// Group k owns the sub-tiles whose absolute index t0 / 16 is k mod the group
// count, so which group folds a token (and so the end merge's order) depends
// on the token alone, not on where a split or a verify block starts.
//
// Rows. A verify tile's rows share each staged sub-tile: a slice's tile is
// staged once by the warps of that slice (one per row, each holding that
// row's state), and every row runs the same helpers on it that the
// single-token decode of its token runs, in the same order, on the same
// values. A token outside a row's window but inside the block's takes P = 0,
// adding exact zeros where the decode adds 0 * 0, so row r of a verify block
// reproduces the decode of its token bit for bit under the accept-invariant
// pins (one split, one tile width, so one group count).
//
// Head groups. More than eight query heads per KV head (the mma's N) run as
// column groups of eight, each one more warp set exactly like a row: its own
// Q fragments and softmax state against the same staged sub-tiles. A state
// unit is a (row, head group) pair; the decode and the verify of a token
// walk the same units' arithmetic, so identity holds at any head count.
//
// The verify's aging emit is a key's score summed over the block's rows. The
// units write their rows' scores to a per-row buffer and a second kernel adds
// them in row order, so rows may tile over CTAs (a CTA holds at most eight
// warps) without two CTAs racing on one slot.
//
// Precision. The fp32 SIMT arithmetic this must match or beat dequantises K
// and V in fp32 (codebook entry x norm), so a tile of fp16(entry x norm)
// would lose to it. The codec tile holds the codebook entry WITHOUT the norm:
//   * a vq2 side (2-4 bit): the entries are fp16 already, so the tile is
//     exact. A scalar Lloyd side (5-8 bit) is an fp32 table scaled by a
//     power of two into fp16 hi + mid + lo (33 bits), staged as two tiles
//     (hi, mid) and then lo into the first, reusing the landed codes.
//     An fp16-exact table (exact_table_one_term) stages its hi term alone.
//   * K's norm multiplies the finished dot once (the one rounding of the
//     scalar dequant, moved after an error-free sum), with the powers of two
//     that scaled the table and Q.
//   * V's norm weights P before its split, normalised per sub-tile by a
//     power of two so P x norm stays in fp16 range; the P.V partial is
//     scaled back exactly when it folds into O.
// A bypass tile is the slab's own 16-bit values, exact in an mma of that
// type (fp16 or bf16); nothing is factored out.
//
// Shared latent (MlaDecodeLoader): one latent per token, D = 512, is both K
// and V for every query head, beside a RoPE tail that scores only. A slot is
// only 2-byte aligned, so a slice copies 16-byte windows around its codes,
// the norm and (the first ceil(tail / 32) slices) 32 tail dims, and reads
// them at the slot's offset into the window. The codebook is a scalar side
// with one table and one norm for K and V, and the host builds this body
// only for a table exact_table_one_term takes (one_term_table): the hi tile
// K staged is V's too, so nothing is staged twice and a slice holds one
// tile. The tail is bf16 in the slot
// and is scored by a bf16 mma against three bf16 terms of Q (24 bits: the
// fp32 Q exactly); each tail slice's partial enters the exchange in a plane
// of its own and is added after K's norm scales the latent's sum.
// P is split into three terms of the tile's type (fp16: 33 bits, bf16: 24).
// The hi term runs its own mma over the sub-tile's 16 tokens and the lower
// terms a second accumulator: an mma truncates relative to its largest
// product, so a lo term sharing hi's mma would lose the bits it carries.
// Q is split over slices too: each slice's Q is scaled by its own power of
// two, undone exactly as its partial enters the exchange, and the slice
// partials sum as the top levels of one error-free tree.
#pragma once

// The build arch's opt-in SMEM per block (tkv/kernels/_smem_budget.py passes
// it with the -gencode archs; absent, the 99 KB tier every arch can launch).
#ifndef TKV_SMEM_OPTIN
#define TKV_SMEM_OPTIN 101376
#endif

// The shared latent's body is a per-build choice (the decode cell names
// it); off, the latent loader keeps its own body.
#ifndef TQ_MLA_WIDE
#define TQ_MLA_WIDE 0
#endif

namespace tq_mma {
constexpr int kWideSlice = 128;   // head dims per slice
constexpr int kWideXStride = 20;  // exchange row stride (floats): conflict-free
constexpr int kWideSmemBudget = TKV_SMEM_OPTIN - 1024;  // opt-in max less a margin
constexpr int kWideMaxWarps = 32;                  // 1024 threads
}  // namespace tq_mma

template <typename Loader>
__host__ __device__ constexpr bool tq_wide_bypass()
{
    return std::is_same_v<Loader, BypassDecodeLoader>;
}

template <typename Loader>
__host__ __device__ constexpr bool tq_wide_latent()
{
    return std::is_same_v<Loader, MlaDecodeLoader>;
}

// Tail slices of the shared latent: 32 tail dims each, one per head-dim
// slice from the first.
template <typename Loader>
__host__ __device__ constexpr int tq_wide_tail_slices()
{
    return tq_wide_latent<Loader>() ? TQ_VEC_SIZE_R : 0;
}

// Whether a kernel runs the wide tensor-core body for `Loader`: the codec or
// the raw 16-bit loader at head_dim 512 (VEC_SIZE 16), one to sixteen query
// heads per KV head (in column groups of eight, the mma's N; a short group
// rides zero columns), no score tail, no recent-ring build. The shared
// latent at D = 512 with a tail of at most one 32-dim block per slice, its
// table checked exact in fp16, in the single-token kernel (a verify runs
// its rows as sequences of that kernel).
template <typename Loader>
__host__ __device__ constexpr bool tq_decode_mma_wide_on()
{
    if constexpr (TQ_DECODE_MMA == 0) {
        return false;
    } else if constexpr (std::is_same_v<Loader, TkvDecodeLoader>
                         || std::is_same_v<Loader, BypassDecodeLoader>) {
        return VEC_SIZE == 16 && !TQ_RING && TQ_VEC_SIZE_R == 0
            && BDY >= 1 && BDY <= 2 * tq_mma::kHeads;
    } else if constexpr (tq_wide_latent<Loader>()) {
        return VEC_SIZE == 16 && !TQ_RING && TQ_MLA_WIDE != 0 && TQ_BLOCK_M == 1
            && TQ_VEC_SIZE_R >= 1 && TQ_VEC_SIZE_R <= HEAD_DIM_V / tq_mma::kWideSlice
            && !EMIT_AGING_SCORES && !TQ_FUSE_Q_ROT && BDY >= 1 && BDY <= 2 * tq_mma::kHeads;
    } else {
        return false;
    }
}

// Query-head column groups of eight. Each is one more set of warps holding
// its own online-softmax state against the same staged sub-tiles, exactly
// like a verify row: a group's heads are the columns of its mmas.
__host__ __device__ constexpr int tq_wide_head_groups()
{
    return (BDY + tq_mma::kHeads - 1) / tq_mma::kHeads;
}

// The tile element: fp16 codebook entries, or the slab's own type.
template <typename Loader>
using tq_wide_elem_t = std::conditional_t<tq_wide_bypass<Loader>(), TqIoDtype, __half>;

__host__ __device__ constexpr int tq_decode_mma_wide_slices()
{
    // At least one, so the body stays well-formed in the narrow builds that
    // never run it.
    return HEAD_DIM_V / tq_mma::kWideSlice > 0 ? HEAD_DIM_V / tq_mma::kWideSlice : 1;
}

// Q terms: a Q computed in fp32 in the prologue needs three; a 16-bit input
// Q is exact in one. The shared latent's latent dims take one: against its
// 4-bit codebook the fp16 rounding of Q is far below the codec's own error,
// and its decode, MTP rows and verify all run this one arithmetic. Its bf16
// tail keeps three (one bf16 term would be the coarser rounding).
template <typename Loader>
__host__ __device__ constexpr int tq_wide_q_terms()
{
    if constexpr (tq_wide_latent<Loader>()) return 1;
    return (TQ_FUSE_Q_ROT || Loader::folds_q_scale) ? 3 : 1;
}
template <typename Loader>
__host__ __device__ constexpr int tq_wide_tail_q_terms()
{
    return (TQ_FUSE_Q_ROT || Loader::folds_q_scale) ? 3 : 1;
}
// P terms against V: the shared latent takes one, for the reason above.
template <typename Loader>
__host__ __device__ constexpr int tq_wide_p_terms()
{
    return tq_wide_latent<Loader>() ? 1 : 3;
}

template <int BW>
__host__ __device__ constexpr int tq_wide_code_bytes()
{
    return tq_mma::kWideSlice * BW / 8;
}

constexpr int kWideTileBytes = tq_mma::kSub * (tq_mma::kWideSlice + tq_mma::kRowPad) * 2;
// A tail slice's bf16 tile: 32 dims a row.
constexpr int kWideTailDims = 32;
constexpr int kWideTailStride = kWideTailDims + tq_mma::kRowPad;
constexpr int kWideTailTileBytes = tq_mma::kSub * kWideTailStride * 2;

// The 16-byte window that holds `bytes` bytes starting at any even offset.
__host__ __device__ constexpr int tq_wide_window(int bytes)
{
    return (bytes + 14 + 15) / 16 * 16;
}

// Shared-latent ring row: windows around the slice's codes, the norm, and a
// tail slice's 32 dims.
template <typename Loader>
__host__ __device__ constexpr int tq_wide_latent_code_win()
{
    return tq_wide_window(tq_wide_code_bytes<K_BIT_WIDTH>());
}
constexpr int kWideNormWin = 16;
constexpr int kWideTailWin = tq_wide_window(kWideTailDims * 2);

// Codec ring row: the slice's K codes, V codes, and the K and V norm words,
// rounded to 16 bytes so the next row's chunks stay aligned.
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_decode_mma_wide_row_bytes()
{
    if constexpr (tq_wide_latent<Loader>())
        return tq_wide_latent_code_win<Loader>() + kWideNormWin
             + (tq_wide_tail_slices<Loader>() > 0 ? kWideTailWin : 0);
    else
        return (tq_wide_code_bytes<K_BIT_WIDTH>() + tq_wide_code_bytes<V_BIT_WIDTH>() + 8 + 15)
               / 16 * 16;
}

// The CTA shape of the wide body for `Loader` carrying `kRows` rows (1 for
// the single-token kernel, a verify tile's rows for MTP).
template <typename Loader, int kRows>
struct TqWideShape {
    static constexpr bool kBypass = tq_wide_bypass<Loader>();
    static constexpr bool kLatent = tq_wide_latent<Loader>();
    static constexpr int kTail = tq_wide_tail_slices<Loader>();
    static constexpr int kDW = tq_decode_mma_wide_slices();
    // State units: a row's head groups, row-major (unit u is row u / kHG,
    // heads (u % kHG) * 8 ..). Every unit is one warp set of kDW.
    static constexpr int kHG = tq_wide_head_groups();
    static constexpr int kU = kRows * kHG;
    // One ring stage: a codec sub-tile's rows, or a bypass sub-tile's K and
    // V tiles themselves (the slab's values need no staging).
    static constexpr int kStageBytes =
        kBypass ? 2 * kWideTileBytes : tq_mma::kSub * tq_decode_mma_wide_row_bytes<Loader>();
    // Staging tiles per slice beside the ring: a codec side stages into one
    // (vq2, or the shared latent's one-term table) or two (scalar: hi, mid;
    // lo into the first), shared by K and V. The shared latent's tail slices
    // add a tail tile each, past every slice's region.
    static constexpr int kTiles =
        kBypass ? 0 : ((kLatent || (VQ_MODE_K != 0 && VQ_MODE_V != 0)) ? 1 : 2);
    static constexpr int kTailTileBytes = kTail > 0 ? kWideTailTileBytes : 0;
    static constexpr int kCodecBytes =
        Loader::template codec_smem_floats<K_BIT_WIDTH, V_BIT_WIDTH>() * 4;

    __host__ __device__ static constexpr int region(int stages)
    {
        return kTiles * kWideTileBytes + stages * kStageBytes;
    }
    __host__ __device__ static constexpr int xbufs(int groups) { return (groups == 1 && kU == 1) ? 2 : 1; }
    __host__ __device__ static constexpr int fixed(int groups, int xrows, int bufs)
    {
        return groups * bufs * xrows * (kDW * 2 + kTail) * tq_mma::kHeads * tq_mma::kWideXStride * 4
             + 2 * groups * kU * tq_mma::kHeads * 4 + 64 + kCodecBytes;
    }
    __host__ __device__ static constexpr bool fits(int groups, int stages, int xrows, int bufs = 0)
    {
        return groups * (kDW * region(stages) + kTail * kTailTileBytes)
                   + fixed(groups, xrows, bufs > 0 ? bufs : xbufs(groups))
               <= tq_mma::kWideSmemBudget;
    }

    // Token groups: decided by the single-token shape alone, so a verify
    // tile and the decode of its tokens always walk the same groups. Two
    // head groups already fill the eight warps a CTA may carry.
    static constexpr int kG =
        (kHG == 1 && TILE_TOKENS >= 16 && TqWideShape<Loader, 1>::fits(2, 2, 1)) ? 2 : 1;
    // One unit's state per warp (a second unit's would take the registers
    // of the first again), so a CTA carries kU x kG warp sets of kDW; the
    // host tiles a verify block's rows over CTAs so that is at most 8 warps,
    // which leaves a thread the full register file.
    static constexpr int kRpw = 1;
    static constexpr int kRG = kU;
    static constexpr int kWarps = kDW * kG * kRG;
    // The tile axis picks the ring depth (TILE_TOKENS 4: 3 deep, else 2);
    // SMEM bounds it and the exchange's rows per round.
    static constexpr int kWant = TILE_TOKENS <= 4 ? 3 : 2;
    static constexpr int kStages = fits(kG, kWant, kU) ? kWant
                                 : (fits(kG, 2, kU) ? 2 : 1);
    __host__ __device__ static constexpr int pick_xrows()
    {
        int x = kU;
        while (x > 1 && !fits(kG, kStages, x)) --x;
        return x;
    }
    static constexpr int kXRows = pick_xrows();
    // A second exchange buffer spares the barrier that guards a single one
    // against the previous sub-tile's readers. The shape above is decided
    // without it (it sets which group folds which token); SMEM left over
    // buys it.
    static constexpr int kXBufs = (kU == 1 && fits(kG, kStages, kXRows, 2)) ? 2 : xbufs(kG);
    static constexpr int kKvBytes = kG * (kDW * region(kStages) + kTail * kTailTileBytes);
};

template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_wide_groups()
{
    return TqWideShape<Loader, 1>::kG;
}

template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_wide_kv_bytes()
{
    return TqWideShape<Loader, 1>::kKvBytes;
}

namespace tq_mma {

// P^T's B fragments in three terms of T for this lane's tokens
// 2qd, +1 (0) and 2qd + 8, +9 (1), and the O rescale of heads 2qd, 2qd + 1.
struct PFrag3 {
    uint32_t h0, m0, l0, h1, m1, l1;
    float sc_a, sc_b;
};

// softmax_tile with P weighted by `pw` (this lane's four tokens) and split
// into three terms of T.
template <typename T>
__device__ __forceinline__ PFrag3 softmax_tile3(const float (&s)[4], unsigned live,
                                                float& m_run, float& d_run, const float (&pw)[4])
{
    const int lane = threadIdx.x & 31, qd = lane & 3;
    bool in[4];
    #pragma unroll
    for (int i = 0; i < 4; ++i) in[i] = (live >> (2 * qd + (i & 1) + (i >> 1) * 8)) & 1u;
    float mt = -1e30f;
    #pragma unroll
    for (int i = 0; i < 4; ++i)
        if (in[i]) mt = fmaxf(mt, s[i]);
    mt = fmaxf(mt, __shfl_xor_sync(kFull, mt, 1));
    mt = fmaxf(mt, __shfl_xor_sync(kFull, mt, 2));
    const float m_new = fmaxf(m_run, mt);
    const float sc = __expf(m_run - m_new);
    m_run = m_new;
    float p[4];
    #pragma unroll
    for (int i = 0; i < 4; ++i) p[i] = in[i] ? __expf(s[i] - m_new) : 0.0f;
    d_run = __fmaf_rn(d_run, sc, (p[0] + p[1]) + (p[2] + p[3]));
    PFrag3 f;
    split3<T>(p[0] * pw[0] * kPScale, p[1] * pw[1] * kPScale, f.h0, f.m0, f.l0);
    split3<T>(p[2] * pw[2] * kPScale, p[3] * pw[3] * kPScale, f.h1, f.m1, f.l1);
    f.sc_a = __shfl_sync(kFull, sc, 8 * qd);
    f.sc_b = __shfl_sync(kFull, sc, 8 * qd + 4);
    return f;
}

// O = O * rescale + up * V^T P^T over one 16-token V tile of T (hi = the
// tile's leading term) and optionally a second (mid) tile, each P term
// against each tile term down to the 2^-22 (bf16: 2^-16) products; `first`
// false adds a later term (a scalar side's lo, against P's hi) without
// rescaling O again. `up` scales the partial back (a power of two).
template <int D, typename T, bool kMid, int kPTerms = 3>
__device__ __forceinline__ void accumulate_pv3(const T* v_hi, const T* v_mid, int stride,
                                               const PFrag3& pf, float up, bool first,
                                               float (&o)[D / 16][4])
{
    const int lane = threadIdx.x & 31;
    const int off = ((lane & 7) + (lane >> 4) * 8) * stride + ((lane >> 3) & 1) * 8;
    const float sa = first ? pf.sc_a : 1.0f;
    const float sb = first ? pf.sc_b : 1.0f;
    #pragma unroll
    for (int mb = 0; mb < D / 16; ++mb) {
        uint32_t r[4];
        ldsm_x4_trans(r, v_hi + off + mb * 16);
        float a[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        float b[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        if (first) {
            mma_t<T>(a, r[0], r[1], r[2], r[3], pf.h0, pf.h1);
            if constexpr (kPTerms > 1) mma_t<T>(b, r[0], r[1], r[2], r[3], pf.m0, pf.m1);
            if constexpr (kPTerms > 2) mma_t<T>(b, r[0], r[1], r[2], r[3], pf.l0, pf.l1);
            if constexpr (kMid) {
                uint32_t rm[4];
                ldsm_x4_trans(rm, v_mid + off + mb * 16);
                mma_t<T>(b, rm[0], rm[1], rm[2], rm[3], pf.h0, pf.h1);
                mma_t<T>(b, rm[0], rm[1], rm[2], rm[3], pf.m0, pf.m1);
            }
        } else {
            mma_t<T>(b, r[0], r[1], r[2], r[3], pf.h0, pf.h1);
        }
        o[mb][0] = fmaf(o[mb][0], sa, (a[0] + b[0]) * up);
        o[mb][1] = fmaf(o[mb][1], sb, (a[1] + b[1]) * up);
        o[mb][2] = fmaf(o[mb][2], sa, (a[2] + b[2]) * up);
        o[mb][3] = fmaf(o[mb][3], sb, (a[3] + b[3]) * up);
    }
}

// A named barrier over `threads` threads, or the warp alone when that is
// one warp, or the CTA (id 0).
__device__ __forceinline__ void wide_sync(int id, int threads)
{
    if (threads <= 32)
        __syncwarp();
    else if (id == 0)
        __syncthreads();
    else
        asm volatile("bar.sync %0, %1;" :: "r"(id), "r"(threads) : "memory");
}

// The shared latent's tail planes of the exchange ([group][buffer][unit of
// round][tail slice][head][token]), named only by the builds that have a
// tail, so no other build's static SMEM moves.
template <int kFloats>
__device__ __forceinline__ float* wide_tail_x()
{
    __shared__ __align__(16) float buf[kFloats];
    return buf;
}

// (2^e, 2^-e) with x * 2^-e in [0.5, 1) (x > 0 finite).
__device__ __forceinline__ void pow2_bracket(float x, float& up, float& down)
{
    int e = ((__float_as_int(x) >> 23) & 0xff) - 126;
    e = min(126, max(-125, e));
    up = __int_as_float((127 + e) << 23);
    down = __int_as_float((127 - e) << 23);
}

// fp16 hi + mid + lo of x0, x1 as three packed pairs.
__device__ __forceinline__ void split3_h(float x0, float x1, uint32_t& h, uint32_t& m, uint32_t& l)
{
    split3<__half>(x0, x1, h, m, l);
}

// Whether every entry of a scalar table times `tsc` (the power of two the
// bodies scale it by) is an fp16 value: its mid and lo terms are then zero,
// so its hi term alone stages the entry exactly and the mid and lo passes add
// nothing. An fp16-exact table qualifies; an fp32 table generally does not.
// Every lane of the calling warp gets the same answer.
__device__ __forceinline__ bool exact_table_one_term(const float* tab, int n, float tsc)
{
    const int lane = threadIdx.x & 31;
    bool ok = true;
    for (int i = lane; i < n; i += 32) {
        const float x = tab[i] * tsc;
        ok = ok && __half2float(__float2half_rn(x)) == x;
    }
    return __all_sync(kFull, ok);
}

}  // namespace tq_mma

// Where one row's inputs and outputs live: Q at q_row_off + r * q_stride_row
// (+ head * q_stride_h), its window, its partial O / LSE at o_off / lse_off
// + r * the row stride (+ head * the head stride).
struct TqWideRows {
    int q_row_off, q_stride_row, q_stride_h;
    int o_off, o_stride_row, o_stride_head;
    int lse_off, lse_stride_row, lse_stride_head;
    // Row r takes tokens [lo(r), hi(r)): hi = causal0 + r (single token:
    // causal0 is the split's end); lo from the window.
    int causal0;
    bool has_sliding;
    int sliding_window;
    // The aging emit: row r's score of head h at token aging_window_start +
    // rel lands at aging_off + r * aging_stride_row + h * w_track + rel.
    int aging_off, aging_stride_row;
    // The score modifiers; sm.q_pos is row 0's absolute position, row r's is
    // sm.q_pos + r.
    TqScoreMod sm;
};

template <typename Loader, typename RangePolicy, int kRows>
__device__ __forceinline__ void tq_mma_wide_cta(
    const TqIoDtype* __restrict__ q, const TqWideRows& io,
    const uint8_t* __restrict__ cache, const typename Loader::LoaderTensors& lt,
    const int32_t* __restrict__ page_indices, int p_start, int page_size,
    int64_t page_stride, int64_t token_stride,
    int kv_head_idx, int walk_lo, int walk_hi, bool is_null,
    uint8_t* smem_raw, const float* codec_smem,
    const float* __restrict__ q_prescale,
    float* __restrict__ partial_o, float* __restrict__ partial_lse,
    float* __restrict__ aging_out, int aging_window_start, int w_track)
{
    using namespace tq_mma;
    using T = tq_wide_elem_t<Loader>;
    using Sh = TqWideShape<Loader, kRows>;
    constexpr int kHG = Sh::kHG;
    constexpr int kU = Sh::kU;
    constexpr bool kBypass = Sh::kBypass;
    constexpr bool kLatent = Sh::kLatent;
    constexpr int kTail = Sh::kTail;
    using TT = __nv_bfloat16;  // the tail tile's element
    constexpr int D = HEAD_DIM_V;
    constexpr int kS = kWideSlice;
    constexpr int kDW = Sh::kDW;
    constexpr int kG = Sh::kG;
    constexpr int kRpw = Sh::kRpw;
    constexpr int kRG = Sh::kRG;
    constexpr int kWarps = Sh::kWarps;
    constexpr int kStages = Sh::kStages;
    constexpr int kXRows = Sh::kXRows;
    constexpr int kXBufs = Sh::kXBufs;
    constexpr int kStride = kS + kRowPad;
    constexpr int kTileElems = kSub * kStride;
    constexpr int kRowB = tq_decode_mma_wide_row_bytes<Loader>();
    constexpr int kStageBytes = Sh::kStageBytes;
    constexpr int kRegion = Sh::region(kStages);
    constexpr int kKB = tq_wide_code_bytes<K_BIT_WIDTH>();
    constexpr int kVB = tq_wide_code_bytes<V_BIT_WIDTH>();
    // Scalar (Lloyd) sides carry three fp16 terms; vq2, bypass and the shared
    // latent's fp16-exact table one.
    constexpr bool kVqK = kBypass || VQ_MODE_K != 0;
    constexpr bool kVqV = kBypass || VQ_MODE_V != 0;
    constexpr int kQTerms = tq_wide_q_terms<Loader>();
    constexpr int kQWords = kQTerms * (kS / 8);
    constexpr int kTQTerms = tq_wide_tail_q_terms<Loader>();
    constexpr int kPTerms = tq_wide_p_terms<Loader>();
    constexpr int kTWords = kTQTerms * (kWideTailDims / 8);
    constexpr int kQStride = D + kTail * kWideTailDims + 8;
    constexpr int kCW = tq_wide_latent_code_win<Loader>();
    constexpr int kOStride = D + 4;
    // Checked only where the body runs (the conditions are not dependent,
    // so they are evaluated in every build).
    constexpr bool kOn = VEC_SIZE == 16;
    constexpr int kQRows = (kG * kDW * kRegion) / (kHeads * kQStride * 4);  // units per round
    constexpr int kORows = (kG * kDW * kRegion) / (kG * kHeads * kOStride * 4);
    static_assert(!kOn || (D % kS == 0 && kS % 64 == 0),
                  "slices must hold whole chunk-tree groups");
    static_assert(!kOn || (kQRows >= 1 && kORows >= 1),
                  "Q prologue / merge must fit the staging SMEM");
    static_assert(!kOn || (kStageBytes % 16 == 0 && kWideTileBytes % 16 == 0
                           && kRegion % 16 == 0),
                  "cp.async ring stages must stay 16-byte aligned");
    static_assert(!kOn || kWarps <= 8, "the host tiles a verify block to <= 8 warps per CTA");
    static_assert(!kOn || (Sh::fits(kG, kStages, kXRows, kXBufs) && kWarps <= kWideMaxWarps
                           && kG * kDW + kG + 1 <= 16),
                  "the wide body's SMEM, threads and named barriers must fit");

    const int tx = threadIdx.x;
    const int w = threadIdx.y;
    // Indices that a build's shape fixes are spelled as constants there: a
    // single-unit codec decode keeps its staging and exchange loops at trip
    // counts the compiler knows, and so its instruction stream and
    // registers. The bypass arm stages nothing, and its register allocation
    // with the unit index left to the hardware measured faster.
    const int sl = w % kDW;                               // slice: which 128 dims
    const int grp = kG == 1 ? 0 : (w / kDW) % kG;         // token group: which sub-tiles
    const int rg = (kU == 1 && !kBypass) ? 0 : w / (kDW * kG);  // unit: which row and head group
    const int g = tx >> 2;
    const int qd = tx & 3;
    const int tid = w * BDX + tx;
    // Barriers: the token group (its slices x row groups) for the exchange,
    // a slice's row-group warps for its tiles and ring.
    constexpr int kGroupThreads = kDW * kRG * 32;
    constexpr int kSliceThreads = kRG * 32;
    const int group_bar = kG == 1 ? 0 : 1 + grp;
    const int slice_bar = 1 + kG + grp * kDW + sl;

    // Exchange: [group][buffer][unit of round][slice][sum | err][head][token].
    __shared__ __align__(16) float s_x[kG][kXBufs][kXRows][kDW][2][kHeads * kWideXStride];
    __shared__ float s_m[kG][kU][kHeads];
    __shared__ float s_d[kG][kU][kHeads];
    __shared__ float s_tscale[2];
    __shared__ bool s_tone[2];
    constexpr int kXPlane = kHeads * kWideXStride;
    float* s_xt = nullptr;
    if constexpr (kTail > 0) s_xt = wide_tail_x<kG * kXBufs * kXRows * kTail * kXPlane>();
    auto xt_at = [&](int xb, int xr, int k) {
        return s_xt + (((grp * kXBufs + xb) * kXRows + xr) * kTail + k) * kXPlane;
    };

    auto o_at = [&](int r, int h) { return io.o_off + r * io.o_stride_row + h * io.o_stride_head; };
    auto lse_at = [&](int r, int h) {
        return io.lse_off + r * io.lse_stride_row + h * io.lse_stride_head;
    };
    if (is_null) {
        for (int i = tid; i < kRows * BDY; i += kWarps * BDX) {
            partial_lse[lse_at(i / BDY, i % BDY) + 0] = -1e30f;
            partial_lse[lse_at(i / BDY, i % BDY) + 1] = 0.0f;
        }
        return;
    }

    // ── Q: each row's heads through the SIMT prologue into SMEM (heads past
    // BDY are zero columns of the mma), then this warp's rows' fragments of
    // its slice, in registers.
    uint32_t qf[kRpw][kQWords];
    float qu_a[kRpw], qu_b[kRpw];
    // A tail slice's Q fragments (bf16 terms) and unscales.
    uint32_t qt[kRpw][kTail > 0 ? kTWords : 1];
    float qt_a[kRpw], qt_b[kRpw];
    {
        float* s_q = reinterpret_cast<float*>(smem_raw);
        #pragma unroll 1
        for (int r0 = 0; r0 < kU; r0 += kQRows) {
            const int nr = min(kQRows, kU - r0);
            for (int it = w; it < nr * kHeads; it += kWarps) {
                const int rr = it / kHeads, h = it % kHeads;
                const int u = r0 + rr, head = (u % kHG) * kHeads + h;
                float qv[VEC_SIZE];
                if (head < BDY) {
                    const TqIoDtype* q_row =
                        q + io.q_row_off + (u / kHG) * io.q_stride_row + head * io.q_stride_h;
                    if constexpr (LOGICAL_HEAD_DIM == HEAD_DIM_V || TQ_FUSE_OSCAR_Q) {
                        tq_load_gmem_elem_vec<VEC_SIZE, Q_ROW_VEC_OK>(qv, q_row + tx * VEC_SIZE);
                    } else {
                        #pragma unroll
                        for (int i = 0; i < VEC_SIZE; ++i) {
                            const int d = tx * VEC_SIZE + i;
                            qv[i] = d < LOGICAL_HEAD_DIM ? tq_elem2float(q_row[d]) : 0.0f;
                        }
                    }
                    Loader::template apply_q_scale<VEC_SIZE>(qv, lt);
                    if constexpr (kTail > 0) {
                        #pragma unroll
                        for (int i = 0; i < kTail; ++i) {
                            const int d = i * kWideTailDims + tx;
                            float x[1] = {d < TAIL_DIM ? tq_elem2float(q_row[D + d]) : 0.0f};
                            Loader::template apply_q_scale<1>(x, lt);
                            s_q[(rr * kHeads + h) * kQStride + D + d] = x[0];
                        }
                    }
#if TQ_FUSE_Q_ROT
                    #pragma unroll
                    for (int i = 0; i < VEC_SIZE; ++i) qv[i] *= q_prescale[tx * VEC_SIZE + i];
                    tq_q_wht_butterfly<VEC_SIZE, 9>(qv);
                    {
                        const float inv_sqrt_d = rsqrtf((float)(VEC_SIZE * 32));
                        #pragma unroll
                        for (int i = 0; i < VEC_SIZE; ++i) qv[i] *= inv_sqrt_d;
                    }
#endif
                } else {
                    #pragma unroll
                    for (int i = 0; i < VEC_SIZE; ++i) qv[i] = 0.0f;
                    if constexpr (kTail > 0) {
                        #pragma unroll
                        for (int i = 0; i < kTail; ++i)
                            s_q[(rr * kHeads + h) * kQStride + D + i * kWideTailDims + tx] = 0.0f;
                    }
                }
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i)
                    s_q[(rr * kHeads + h) * kQStride + tx * VEC_SIZE + i] = qv[i];
            }
            __syncthreads();
            #pragma unroll
            for (int j = 0; j < kRpw; ++j) {
                const int r = rg * kRpw + j;
                if (r >= r0 && r < r0 + nr) {
                    const float qu = build_q_frags_to<kS, kQTerms, T>(
                        s_q + ((r - r0) * kHeads + g) * kQStride + sl * kS,
                        [&](int i, uint32_t word) { qf[j][i] = word; });
                    // The chunk tree leaves S^T: this lane's partials belong
                    // to heads 2qd and 2qd + 1, whose unscales live on lanes
                    // 8 qd and 8 qd + 4.
                    qu_a[j] = __shfl_sync(kFull, qu, 8 * qd);
                    qu_b[j] = __shfl_sync(kFull, qu, 8 * qd + 4);
                    if constexpr (kTail > 0) {
                        if (sl < kTail) {
                            const float tu = build_q_frags_to<kWideTailDims, kTQTerms, TT>(
                                s_q + ((r - r0) * kHeads + g) * kQStride + D + sl * kWideTailDims,
                                [&](int i, uint32_t word) { qt[j][i] = word; });
                            qt_a[j] = __shfl_sync(kFull, tu, 8 * qd);
                            qt_b[j] = __shfl_sync(kFull, tu, 8 * qd + 4);
                        }
                    }
                }
            }
            __syncthreads();
        }
        // A scalar side's table is scaled so its largest entry sits in
        // [2^14, 2^15): its mid and lo terms then stay normal fp16.
        if constexpr (!kBypass) {
            if (w < 2 && ((w == 0 && !kVqK) || (w == 1 && !kVqV))) {
                // The shared latent's V is its K: one table.
                const bool is_v = w == 1 && !kLatent;
                const float* tab = codec_smem + (is_v ? N_K_CENT : 0);
                const int n = is_v ? N_V_CENT : N_K_CENT;
                float mx = 0.0f;
                for (int i = tx; i < n; i += 32) mx = fmaxf(mx, fabsf(tab[i]));
                #pragma unroll
                for (int o = 16; o > 0; o >>= 1) mx = fmaxf(mx, __shfl_xor_sync(kFull, mx, o));
                float up = 1.0f, down = 1.0f;
                if (mx > 0.0f) pow2_bracket(mx, up, down);
                const bool one = exact_table_one_term(tab, n, down * 32768.0f);
                if (tx == 0) {
                    s_tscale[w] = down * 32768.0f;
                    s_tone[w] = one;
                }
            }
            __syncthreads();
        }
    }
    float k_tscale = 1.0f, v_tscale = 1.0f;
    if constexpr (!kVqK) k_tscale = s_tscale[0];
    if constexpr (!kVqV) v_tscale = s_tscale[1];
    // A scalar side whose scaled table is fp16-exact (exact_table_one_term)
    // stages its hi term alone: its mid and lo are zeros, so their passes are
    // skipped. Uniform over the CTA.
    bool k_one = false, v_one = false;
    if constexpr (!kVqK) k_one = s_tone[0];
    if constexpr (!kVqV) v_one = s_tone[1];

    uint8_t* sbase = smem_raw + (grp * kDW + sl) * kRegion;
    T* tile = reinterpret_cast<T*>(sbase);
    T* tile2 = tile + kTileElems;  // a scalar side's mid
    // Only a tail slice's is valid.
    TT* tail_tile = reinterpret_cast<TT*>(smem_raw + kG * kDW * kRegion
                                          + (grp * kTail + (sl < kTail ? sl : 0)) * Sh::kTailTileBytes);
    uint8_t* ring = sbase + Sh::kTiles * kWideTileBytes;
    // Where a slot's byte `off` lands in its 16-byte window: the slot's
    // offset in the page mod 16 (the host checks the slab and its pages are
    // 16-byte aligned).
    auto win_delta = [&](int t, int off) -> int {
        const unsigned ps = static_cast<unsigned>(page_size);
        const int entry = (ps & (ps - 1u)) == 0u ? (int)((unsigned)t & (ps - 1u)) : t % page_size;
        return (int)(((int64_t)entry * token_stride + off) & 15);
    };

    // Per-row state: O^T of this slice for heads 2qd, 2qd + 1 over dims
    // 16 mb + g (+ 8), scaled by kPScale; (m, d) of head g; the window.
    float o[kRpw][kS / 16][4];
    float m_run[kRpw], d_run[kRpw];
    int row_lo[kRpw], row_hi[kRpw];
    #pragma unroll
    for (int j = 0; j < kRpw; ++j) {
        const int r = (rg * kRpw + j) / kHG;
        const int causal = io.causal0 + r;
        int lo = max(walk_lo, RangePolicy::row_lo_for(causal, io.sliding_window));
        if constexpr (RangePolicy::needs_window_mask) {
            if (io.has_sliding) lo = max(lo, causal - io.sliding_window);
        }
        row_lo[j] = lo;
        row_hi[j] = r < kRows ? min(walk_hi, causal) : -(1 << 30);  // padding rows take nothing
        m_run[j] = -1e30f;
        d_run[j] = 0.0f;
        #pragma unroll
        for (int mb = 0; mb < kS / 16; ++mb) o[j][mb][0] = o[j][mb][1] = o[j][mb][2] = o[j][mb][3] = 0.0f;
    }
    // Bit t: token t0 + t of the sub-tile lies in [lo, hi).
    auto range_bits = [](int t0, int lo, int hi) -> unsigned {
        const int a = min(max(lo - t0, 0), kSub);
        const int b = min(max(hi - t0, 0), kSub);
        return b > a ? (((1u << b) - 1u) & ~((1u << a) - 1u)) : 0u;
    };
    // The CTA's rows together (group-uniform): which sub-tiles anyone needs.
    int cta_lo = 1 << 30, cta_hi = -(1 << 30);
    #pragma unroll 1
    for (int r = 0; r < kRows; ++r) {
        const int causal = io.causal0 + r;
        int lo = max(walk_lo, RangePolicy::row_lo_for(causal, io.sliding_window));
        if constexpr (RangePolicy::needs_window_mask) {
            if (io.has_sliding) lo = max(lo, causal - io.sliding_window);
        }
        cta_lo = min(cta_lo, lo);
        cta_hi = max(cta_hi, min(walk_hi, causal));
    }

    constexpr int kStep = kG * kSub;
    // Group grp owns the sub-tiles whose absolute index is grp mod kG.
    const int first = [&] {
        const int s0 = (walk_lo / kSub) * kSub;
        return s0 + ((grp - (s0 / kSub) % kG + kG) % kG) * kSub;
    }();

    // The slice's row-group warps split a row's copies: 2 kRG lanes per row.
    // Rows outside the walk are not copied; the codec stage zeroes them, a
    // bypass tile row is zero-filled.
    auto issue = [&](int t0, int stage_i) {
        const int r = tx >> 1;
        const int t = t0 + r;
        const int lane = rg * 2 + (tx & 1), group = 2 * kRG;
        uint8_t* st = ring + stage_i * kStageBytes;
        const bool in = t >= walk_lo && t < walk_hi;
        const uint8_t* base = nullptr;
        int entry = 0;
        if (in) {
            int pidx;
            tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
            base = cache + tq_slot_offset(pidx, page_stride, entry, token_stride);
        }
        if constexpr (kBypass) {
            // 16 chunks of 16 bytes per side per row, straight into the
            // K and V tiles of this stage.
            constexpr int kC = kS * 2 / 16;
            T* kt = reinterpret_cast<T*>(st);
            T* vt = kt + kTileElems;
            #pragma unroll
            for (int i = lane; i < 2 * kC; i += group) {
                const bool is_v = i >= kC;
                const int c = is_v ? i - kC : i;
                const int d0 = sl * kS + c * 8;
                T* dst = (is_v ? vt : kt) + r * kStride + c * 8;
                const int nb = in ? min(16, max(0, (LOGICAL_HEAD_DIM - d0) * 2)) : 0;
                const uint8_t* src = nb > 0
                    ? base + (is_v ? lt.v_off + kv_head_idx * lt.v_dim_bytes
                                   : lt.k_off + kv_head_idx * lt.k_dim_bytes) + d0 * 2
                    : cache;
                cp_async16_zfill(dst, src, nb);
            }
        } else if constexpr (kLatent) {
            // The windows around this slice's codes, the norm and its tail
            // dims, each bounded by the slab (a window can run past the
            // last slot).
            if (!in) return;
            uint8_t* dst = st + r * kRowB;
            const int64_t slot = base - cache;
            constexpr int kNC = kCW / 16, kNT = (kTail > 0 ? kWideTailWin : 0) / 16;
            const bool tail = sl < kTail;
            const int n = kNC + 1 + (tail ? kNT : 0);
            for (int i = lane; i < n; i += group) {
                int64_t at;
                if (i < kNC)
                    at = ((slot + lt.k_packed_off + sl * kKB) & ~int64_t(15)) + i * 16;
                else if (i == kNC)
                    at = (slot + lt.k_norm_off) & ~int64_t(15);
                else
                    at = ((slot + lt.rope_off + sl * kWideTailDims * 2) & ~int64_t(15))
                       + (i - kNC - 1) * 16;
                const int64_t left = lt.cache_bytes - at;
                const int nb = left >= 16 ? 16 : (left > 0 ? (int)left : 0);
                cp_async16_zfill(dst + i * 16, nb > 0 ? cache + at : cache, nb);
            }
        } else {
            if (!in) return;
            uint8_t* dst = st + r * kRowB;
            const uint8_t* ks = base + lt.k_packed_off + kv_head_idx * lt.k_packed_dim + sl * kKB;
            const uint8_t* vs = base + lt.v_packed_off + kv_head_idx * lt.v_packed_dim + sl * kVB;
            constexpr int KC = kKB / 16, VC = kVB / 16;
            #pragma unroll
            for (int i = lane; i < KC + VC + 2; i += group) {
                if (i < KC)
                    cp_async16(dst + i * 16, ks + i * 16);
                else if (i < KC + VC)
                    cp_async16(dst + i * 16, vs + (i - KC) * 16);
                else
                    cp_async4(dst + (KC + VC) * 16 + (i - KC - VC) * 4,
                              base + (i == KC + VC ? lt.k_norm_off : lt.v_norm_off)
                                  - entry * lt.norm_pull + (kv_head_idx & ~1) * 2);
            }
        }
    };
    // This warp's share (rows rg, rg + kRG, ...) of one codec side of a
    // landed sub-tile into the fp16 tile(s): lane tx holds slice dims
    // 4 tx .. 4 tx + 3 of a row. Term 0 writes hi (and mid into tile2 for a
    // scalar side), term 2 a scalar side's lo. Rows outside the walk are
    // zero, so a masked token adds 0 * finite.
    auto stage = [&](auto side, auto term, int t0, const uint8_t* st) {
        constexpr bool kIsV = decltype(side)::value;
        constexpr int kTerm = decltype(term)::value;
        constexpr int BW = kIsV ? V_BIT_WIDTH : K_BIT_WIDTH;
        constexpr bool VQ = kIsV ? kVqV : kVqK;
        const float* cent = codec_smem + (kIsV ? N_K_CENT : 0);
        const float tsc = kIsV ? v_tscale : k_tscale;
        static_assert(kSub % kRG == 0, "a slice's warps share a sub-tile's rows evenly");
        if constexpr (kLatent) {
            // The one latent (K's codes and table, one term: the host runs
            // this body only on a table exact_table_one_term takes), at the
            // slot's offset into the window, is K's and V's tile; the tail
            // slices' 32 bf16 dims beside it, eight lanes a row.
            static_assert(!kIsV && kTerm == 0, "the shared latent stages once");
            #pragma unroll 4
            for (int i = 0; i < kSub / kRG; ++i) {
                const int r = rg + i * kRG;
                const int t = t0 + r;
                uint2 hi = make_uint2(0u, 0u), mid, lo;
                if (t >= walk_lo && t < walk_hi) {
                    const uint8_t* codes =
                        st + r * kRowB + win_delta(t, lt.k_packed_off + sl * kKB);
                    float c[4];
                    tq_unpack_scalar_vec<K_BIT_WIDTH, 4>(c, codes, 4 * tx, codec_smem, k_tscale);
                    split3_h(c[0], c[1], hi.x, mid.x, lo.x);
                    split3_h(c[2], c[3], hi.y, mid.y, lo.y);
                }
                *reinterpret_cast<uint2*>(tile + r * kStride + 4 * tx) = hi;
            }
            if constexpr (kTail > 0) {
                if (sl < kTail) {
                    const int d0 = 4 * (tx & 7);
                    static_assert(kSub % (4 * kRG) == 0, "a slice's warps share the tail rows evenly");
                    #pragma unroll
                    for (int k = 0; k < kSub / (4 * kRG); ++k) {
                        const int r = rg * 4 + (tx >> 3) + k * 4 * kRG;
                        const int t = t0 + r;
                        uint16_t v[4] = {0, 0, 0, 0};
                        if (t >= walk_lo && t < walk_hi) {
                            const uint8_t* src = st + r * kRowB + kCW + kWideNormWin
                                + win_delta(t, lt.rope_off + sl * kWideTailDims * 2) + 2 * d0;
                            #pragma unroll
                            for (int e = 0; e < 4; ++e)
                                if (sl * kWideTailDims + d0 + e < TAIL_DIM)
                                    v[e] = *reinterpret_cast<const uint16_t*>(src + 2 * e);
                        }
                        *reinterpret_cast<uint2*>(tail_tile + r * kWideTailStride + d0) =
                            make_uint2((uint32_t)v[0] | ((uint32_t)v[1] << 16),
                                       (uint32_t)v[2] | ((uint32_t)v[3] << 16));
                    }
                }
            }
            return;
        }
        #pragma unroll 4
        for (int i = 0; i < kSub / kRG; ++i) {
            const int r = rg + i * kRG;
            const int t = t0 + r;
            uint2 hi = make_uint2(0u, 0u), mid = make_uint2(0u, 0u), lo = make_uint2(0u, 0u);
            if (t >= walk_lo && t < walk_hi) {
                const uint8_t* codes = st + r * kRowB + (kIsV ? kKB : 0);
                if constexpr (VQ) {
                    const uint32_t* cent2 = reinterpret_cast<const uint32_t*>(cent);
                    hi.x = cent2[tq_vq_pair_index<BW>(codes, 2 * tx)];
                    hi.y = cent2[tq_vq_pair_index<BW>(codes, 2 * tx + 1)];
                } else {
                    float c[4];
                    tq_unpack_vec<BW, 4, false>(c, codes, 4 * tx, cent, tsc);
                    split3_h(c[0], c[1], hi.x, mid.x, lo.x);
                    split3_h(c[2], c[3], hi.y, mid.y, lo.y);
                }
            }
            if constexpr (kTerm == 0) {
                *reinterpret_cast<uint2*>(tile + r * kStride + 4 * tx) = hi;
                if constexpr (!VQ)
                    if (!(kIsV ? v_one : k_one))
                        *reinterpret_cast<uint2*>(tile2 + r * kStride + 4 * tx) = mid;
            } else {
                *reinterpret_cast<uint2*>(tile + r * kStride + 4 * tx) = lo;
            }
        }
    };
    // This lane's four tokens of s[]'s layout (2qd + (i & 1) + 8 (i >> 1)):
    // the side's per-token factor, norm / table scale; 0 off `live`.
    // The shared latent's one norm is K's and V's.
    auto factors = [&](const uint8_t* st, int t0, unsigned live, bool is_v, float (&f)[4]) {
        const float inv = is_v ? 1.0f / v_tscale : 1.0f / k_tscale;
        #pragma unroll
        for (int i = 0; i < 4; ++i) {
            const int r = 2 * qd + (i & 1) + 8 * (i >> 1);
            float x = 0.0f;
            if ((live >> r) & 1u) {
                uint16_t nb;
                if constexpr (kLatent) {
                    nb = *reinterpret_cast<const uint16_t*>(
                        st + r * kRowB + kCW + win_delta(t0 + r, lt.k_norm_off));
                } else {
                    const uint32_t word = *reinterpret_cast<const uint32_t*>(
                        st + r * kRowB + kKB + kVB + (is_v ? 4 : 0));
                    nb = (uint16_t)(word >> ((kv_head_idx & 1) * 16));
                }
                x = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&nb)) * inv;
            }
            f[i] = x;
        }
    };

    using KSide = std::integral_constant<bool, false>;
    using VSide = std::integral_constant<bool, true>;
    using Term0 = std::integral_constant<int, 0>;
    using Term2 = std::integral_constant<int, 2>;
    auto slice_sync = [&]() { wide_sync(slice_bar, kSliceThreads); };
    auto group_sync = [&]() { wide_sync(group_bar, kGroupThreads); };
    {
        #pragma unroll
        for (int i = 0; i < kStages - 1; ++i) {
            if (first + i * kStep < walk_hi) issue(first + i * kStep, i);
            cp_async_commit();
        }
        int n = 0;
        for (int t0 = first; t0 < walk_hi; t0 += kStep, ++n) {
            const int ahead = t0 + (kStages - 1) * kStep;
            if (ahead < walk_hi) issue(ahead, (n + kStages - 1) % kStages);
            cp_async_commit();
            cp_async_wait<kStages - 1>();
            slice_sync();
            unsigned live[kRpw];
            #pragma unroll
            for (int j = 0; j < kRpw; ++j) live[j] = range_bits(t0, row_lo[j], row_hi[j]);
            // One unit's range is the CTA's.
            if ((kU == 1 ? live[0] : range_bits(t0, cta_lo, cta_hi)) != 0u) {
                const uint8_t* st = ring + (n % kStages) * kStageBytes;
                const T* k_tile = kBypass ? reinterpret_cast<const T*>(st) : tile;
                const T* v_tile = kBypass ? reinterpret_cast<const T*>(st) + kTileElems : tile;
                if constexpr (!kBypass) {
                    stage(KSide{}, Term0{}, t0, st);
                    slice_sync();
                }
                // Each row's partial dot over this slice; Q's scale (a power
                // of two) is undone as it enters the exchange.
                float sum[kRpw][4], err[kRpw][4];
                #pragma unroll
                for (int j = 0; j < kRpw; ++j) {
                    auto frag = [&](int i) { return qf[j][i]; };
                    if (live[j]) score_tree_q<kS, kQTerms, T>(k_tile, kStride, frag, sum[j], err[j]);
                }
                // A tail slice's partial over its 32 tail dims, rounded once.
                float tsum[kRpw][4];
                if constexpr (kTail > 0) {
                    if (sl < kTail) {
                        #pragma unroll
                        for (int j = 0; j < kRpw; ++j) {
                            if (!live[j]) continue;
                            auto frag = [&](int i) { return qt[j][i]; };
                            float a[4], e[4];
                            score_tree_q<kWideTailDims, kTQTerms, TT>(tail_tile, kWideTailStride,
                                                                     frag, a, e);
                            #pragma unroll
                            for (int i = 0; i < 4; ++i) tsum[j][i] = __fadd_rn(a[i], e[i]);
                        }
                    }
                }
                if constexpr (!kVqK && !kLatent) if (!k_one) {
                    float s2[kRpw][4], e2[kRpw][4];
                    #pragma unroll
                    for (int j = 0; j < kRpw; ++j) {
                        auto frag = [&](int i) { return qf[j][i]; };
                        if (live[j]) score_tree_q<kS, kQTerms, T>(tile2, kStride, frag, s2[j], e2[j]);
                    }
                    slice_sync();
                    stage(KSide{}, Term2{}, t0, st);
                    slice_sync();
                    #pragma unroll
                    for (int j = 0; j < kRpw; ++j) {
                        if (!live[j]) continue;
                        auto frag = [&](int i) { return qf[j][i]; };
                        float s3[4], e3[4];
                        score_tree_q<kS, kQTerms, T>(tile, kStride, frag, s3, e3);
                        #pragma unroll
                        for (int i = 0; i < 4; ++i) {
                            float e;
                            sum[j][i] = two_sum(sum[j][i], s2[j][i], e);
                            err[j][i] = __fadd_rn(err[j][i], __fadd_rn(e, __fadd_rn(e2[j][i],
                                                  __fadd_rn(s3[i], e3[i]))));
                        }
                    }
                }
                // The exchange, a round of rows at a time: every warp of the
                // group sums a row's slices the same way, a TwoSum tree over
                // the partials with all errors added once.
                float s[kRpw][4];
                const int xb = kXBufs == 1 ? 0 : (n & 1);
                constexpr int kRounds = (kU + kXRows - 1) / kXRows;
                #pragma unroll
                for (int ri = 0; ri < kRounds; ++ri) {
                    const int r0 = ri * kXRows;
                    // A single buffer's last readers must be done before it
                    // is rewritten.
                    if constexpr (kXBufs == 1) group_sync();
                    #pragma unroll
                    for (int j = 0; j < kRpw; ++j) {
                        const int r = rg * kRpw + j;
                        if (!live[j] || r < r0 || r >= r0 + kXRows) continue;
                        float* xs = &s_x[grp][xb][r - r0][sl][0][0];
                        float* xe = &s_x[grp][xb][r - r0][sl][1][0];
                        #pragma unroll
                        for (int i = 0; i < 4; ++i) {
                            const int at = (2 * qd + (i & 1)) * kWideXStride + g + (i >> 1) * 8;
                            const float qu = (i & 1) ? qu_b[j] : qu_a[j];
                            xs[at] = sum[j][i] * qu;
                            xe[at] = err[j][i] * qu;
                        }
                        if constexpr (kTail > 0) {
                            if (sl < kTail) {
                                float* xt = xt_at(xb, r - r0, sl);
                                #pragma unroll
                                for (int i = 0; i < 4; ++i) {
                                    const int at = (2 * qd + (i & 1)) * kWideXStride + g + (i >> 1) * 8;
                                    xt[at] = tsum[j][i] * ((i & 1) ? qt_b[j] : qt_a[j]);
                                }
                            }
                        }
                    }
                    group_sync();
                    #pragma unroll
                    for (int j = 0; j < kRpw; ++j) {
                        const int r = rg * kRpw + j;
                        if (!live[j] || r < r0 || r >= r0 + kXRows) continue;
                        float ps[kDW][4], pe[4] = {0.0f, 0.0f, 0.0f, 0.0f};
                        #pragma unroll
                        for (int k = 0; k < kDW; ++k) {
                            const float* rs = &s_x[grp][xb][r - r0][k][0][g * kWideXStride];
                            const float* re = &s_x[grp][xb][r - r0][k][1][g * kWideXStride];
                            const float2 a0 = *reinterpret_cast<const float2*>(rs + 2 * qd);
                            const float2 a1 = *reinterpret_cast<const float2*>(rs + 2 * qd + 8);
                            const float2 e0 = *reinterpret_cast<const float2*>(re + 2 * qd);
                            const float2 e1 = *reinterpret_cast<const float2*>(re + 2 * qd + 8);
                            ps[k][0] = a0.x; ps[k][1] = a0.y; ps[k][2] = a1.x; ps[k][3] = a1.y;
                            pe[0] = __fadd_rn(pe[0], e0.x);
                            pe[1] = __fadd_rn(pe[1], e0.y);
                            pe[2] = __fadd_rn(pe[2], e1.x);
                            pe[3] = __fadd_rn(pe[3], e1.y);
                        }
                        // K's per-token factors, read here rather than held
                        // across the exchange's barriers.
                        float fk[4] = {1.0f, 1.0f, 1.0f, 1.0f};
                        if constexpr (!kBypass) factors(st, t0, live[j], false, fk);
                        // The tail slices' partials, in slice order.
                        float tl[4] = {0.0f, 0.0f, 0.0f, 0.0f};
                        if constexpr (kTail > 0) {
                            #pragma unroll
                            for (int k = 0; k < kTail; ++k) {
                                const float* rt = xt_at(xb, r - r0, k) + g * kWideXStride;
                                const float2 a0 = *reinterpret_cast<const float2*>(rt + 2 * qd);
                                const float2 a1 = *reinterpret_cast<const float2*>(rt + 2 * qd + 8);
                                tl[0] = __fadd_rn(tl[0], a0.x);
                                tl[1] = __fadd_rn(tl[1], a0.y);
                                tl[2] = __fadd_rn(tl[2], a1.x);
                                tl[3] = __fadd_rn(tl[3], a1.y);
                            }
                        }
                        #pragma unroll
                        for (int span = 1; span < kDW; span *= 2) {
                            #pragma unroll
                            for (int k = 0; k + span < kDW; k += 2 * span) {
                                #pragma unroll
                                for (int i = 0; i < 4; ++i) {
                                    float e;
                                    ps[k][i] = two_sum(ps[k][i], ps[k + span][i], e);
                                    pe[i] = __fadd_rn(pe[i], e);
                                }
                            }
                        }
                        #pragma unroll
                        // Rounded on its own: a product the compiler folded
                        // into the softmax's subtract would round differently
                        // in builds that also store it (the aging emit).
                        for (int i = 0; i < 4; ++i) {
                            s[j][i] = kBypass ? __fadd_rn(ps[0][i], pe[i])
                                              : __fmul_rn(__fadd_rn(ps[0][i], pe[i]), fk[i]);
                            if constexpr (kTail > 0) s[j][i] = __fadd_rn(s[j][i], tl[i]);
                        }
                    }
                }
                #pragma unroll
                for (int j = 0; j < kRpw; ++j) {
                    const int u = rg * kRpw + j;
                    if (!live[j]) continue;
                    const int hh = (u % kHG) * kHeads + g;
                    const TqScoreMod row_sm = tq_score_mod_at(io.sm, io.sm.q_pos + u / kHG, u / kHG);
                    score_mod4(s[j], row_sm, kv_head_idx * BDY + hh, hh < BDY, t0);
                }
                if constexpr (EMIT_AGING_SCORES) {
                    // One writer per (row, head, token): slice 0 of the group.
                    #pragma unroll
                    for (int j = 0; j < kRpw; ++j) {
                        const int u = rg * kRpw + j;
                        const int h = (u % kHG) * kHeads + g;
                        if (sl != 0 || h >= BDY || u >= kU) continue;
                        float* dst = aging_out + io.aging_off + (u / kHG) * io.aging_stride_row
                                   + h * w_track;
                        #pragma unroll
                        for (int i = 0; i < 4; ++i) {
                            const int r = 2 * qd + (i & 1) + 8 * (i >> 1);
                            const int rel = t0 + r - aging_window_start;
                            if (((live[j] >> r) & 1u) && rel >= 0 && rel < w_track) dst[rel] = s[j][i];
                        }
                    }
                }
                // P weighted by V's per-token factor over the sub-tile's
                // largest, which then scales the P.V partial back.
                PFrag3 pf[kRpw];
                float up[kRpw];
                #pragma unroll
                for (int j = 0; j < kRpw; ++j) {
                    up[j] = 1.0f;
                    if (!live[j]) continue;
                    float fv[4] = {1.0f, 1.0f, 1.0f, 1.0f};
                    if constexpr (!kBypass) {
                        factors(st, t0, live[j], true, fv);
                        float mx = fmaxf(fmaxf(fv[0], fv[1]), fmaxf(fv[2], fv[3]));
                        mx = fmaxf(mx, __shfl_xor_sync(kFull, mx, 1));
                        mx = fmaxf(mx, __shfl_xor_sync(kFull, mx, 2));
                        float down = 1.0f;
                        if (mx > 0.0f) pow2_bracket(mx, up[j], down);
                        #pragma unroll
                        for (int i = 0; i < 4; ++i) fv[i] *= down;
                    }
                    pf[j] = softmax_tile3<T>(s[j], live[j], m_run[j], d_run[j], fv);
                }
                // The shared latent's V is the tile K staged.
                if constexpr (!kBypass && !kLatent) {
                    slice_sync();
                    stage(VSide{}, Term0{}, t0, st);
                    slice_sync();
                }
                #pragma unroll
                for (int j = 0; j < kRpw; ++j) {
                    if (!live[j]) continue;
                    if (kLatent || v_one)
                        accumulate_pv3<kS, T, false, kPTerms>(v_tile, tile2, kStride, pf[j], up[j], true, o[j]);
                    else
                        accumulate_pv3<kS, T, !kVqV>(v_tile, tile2, kStride, pf[j], up[j], true, o[j]);
                }
                if constexpr (!kVqV && !kLatent) if (!v_one) {
                    slice_sync();
                    stage(VSide{}, Term2{}, t0, st);
                    slice_sync();
                    #pragma unroll
                    for (int j = 0; j < kRpw; ++j)
                        if (live[j]) accumulate_pv3<kS, T, false>(tile, tile2, kStride, pf[j], up[j], false, o[j]);
                }
            }
            // The ring slot and tiles this sub-tile used are refilled next
            // iteration.
            slice_sync();
        }
        cp_async_wait<0>();
    }

    // ── Merge the groups' states per row, as the split reduce merges
    // splits. Every warp of a group holds the same (m, d) of a row.
    #pragma unroll
    for (int j = 0; j < kRpw; ++j) {
        const int r = rg * kRpw + j;
        d_run[j] = quad_sum(d_run[j]);
        if (r < kU && sl == 0 && qd == 0) {
            s_m[grp][r][g] = m_run[j];
            s_d[grp][r][g] = d_run[j];
        }
    }
    // Every walk is done: the staging bytes become the merge buffer.
    __syncthreads();
    float* s_o = reinterpret_cast<float*>(smem_raw);
    // Heads a unit's output loop visits: the build's own count when one
    // group holds them all, else a whole group (the second's pad is skipped).
    constexpr int kHU = kHG == 1 ? BDY : kHeads;
    #pragma unroll 1
    for (int r0 = 0; r0 < kU; r0 += kORows) {
        const int nr = min(kORows, kU - r0);
        #pragma unroll
        for (int j = 0; j < kRpw; ++j) {
            const int r = rg * kRpw + j;
            if (r < r0 || r >= r0 + nr) continue;
            float ma = -1e30f, mbx = -1e30f;
            #pragma unroll
            for (int k = 0; k < kG; ++k) {
                ma = fmaxf(ma, s_m[k][r][2 * qd]);
                mbx = fmaxf(mbx, s_m[k][r][2 * qd + 1]);
            }
            store_o<kS>(o[j], __expf(s_m[grp][r][2 * qd] - ma), __expf(s_m[grp][r][2 * qd + 1] - mbx),
                        s_o + ((r - r0) * kG + grp) * kHeads * kOStride + sl * kS, kOStride);
        }
        __syncthreads();
        // partial_o's lane-strided row: position i * 32 + lane holds dim
        // lane * VEC_SIZE + i (the layout the split reduce reads).
        for (int idx = tid; idx < nr * kHU * D; idx += kWarps * BDX) {
            const int rr = idx / (kHU * D), h = (idx / D) % kHU, pos = idx % D;
            const int u = r0 + rr, head = (u % kHG) * kHeads + h;
            if (head >= BDY) continue;
            const int dim = (pos % BDX) * VEC_SIZE + pos / BDX;
            float sum = 0.0f;
            #pragma unroll
            for (int k = 0; k < kG; ++k) sum += s_o[((rr * kG + k) * kHeads + h) * kOStride + dim];
            partial_o[o_at(u / kHG, head) + pos] = sum;
        }
        __syncthreads();
    }
    for (int i = tid; i < kRows * BDY; i += kWarps * BDX) {
        const int r = i / BDY, h = i % BDY;
        const int u = r * kHG + h / kHeads, hh = h % kHeads;
        float m = -1e30f;
        #pragma unroll
        for (int k = 0; k < kG; ++k) m = fmaxf(m, s_m[k][u][hh]);
        float d = 0.0f;
        #pragma unroll
        for (int k = 0; k < kG; ++k) d = __fmaf_rn(s_d[k][u][hh], __expf(s_m[k][u][hh] - m), d);
        partial_lse[lse_at(r, h) + 0] = m;
        partial_lse[lse_at(r, h) + 1] = d;
    }
}

// The single-token kernel's split: one row whose window is the split's.
template <typename Loader, typename RangePolicy>
__device__ __forceinline__ void tq_decode_mma_wide_split(
    const TqIoDtype* __restrict__ q, int q_row_off, int q_stride_h,
    const uint8_t* __restrict__ cache, const typename Loader::LoaderTensors& lt,
    const int32_t* __restrict__ page_indices, int p_start, int page_size,
    int64_t page_stride, int64_t token_stride,
    int kv_head_idx, int split_start, int split_end, bool is_null,
    bool has_sliding, int sliding_lo,
    uint8_t* smem_raw, const float* codec_smem,
    const float* __restrict__ q_prescale,
    float* __restrict__ partial_o, int o_off, int o_stride_head,
    float* __restrict__ partial_lse, int lse_off, int lse_stride_head,
    float* __restrict__ aging_out, int aging_window_start, int w_track,
    const TqScoreMod& sm)
{
    // The row's window: the split, and under a runtime window the tokens
    // from sliding_lo (a full-attention range policy's mask; the SWA policy
    // already starts the scan there). causal0 = split_end keeps the row's
    // upper bound at the split's end; the window is the one sliding_lo
    // encodes, carried as causal0 - sliding_window == sliding_lo.
    TqWideRows io{};
    io.q_row_off = q_row_off;
    io.q_stride_row = 0;
    io.q_stride_h = q_stride_h;
    io.o_off = o_off;
    io.o_stride_row = 0;
    io.o_stride_head = o_stride_head;
    io.lse_off = lse_off;
    io.lse_stride_row = 0;
    io.lse_stride_head = lse_stride_head;
    io.causal0 = split_end;
    io.has_sliding = has_sliding;
    io.sliding_window = split_end - sliding_lo;
    io.aging_off = 0;
    io.aging_stride_row = 0;
    io.sm = sm;
    tq_mma_wide_cta<Loader, RangePolicy, 1>(
        q, io, cache, lt, page_indices, p_start, page_size, page_stride, token_stride,
        kv_head_idx, split_start, split_end, is_null, smem_raw, codec_smem, q_prescale,
        partial_o, partial_lse, aging_out, aging_window_start, w_track);
}

// ── MTP verify ──────────────────────────────────────────────────────────

// Whether the MTP verify kernel runs the wide body: exactly the builds the
// single-token kernel runs it on, so an accept-invariant pair never runs two
// bodies. The aging emit (a key's score summed over the block's rows) is
// formed in two steps: each row tile writes its rows' scores to a per-row
// buffer, then tq_verify_wide_aging_sum adds them in row order, so a row
// split over CTAs never races on one slot.
template <typename Loader>
__host__ __device__ constexpr bool tq_verify_mma_wide_on()
{
    return TQ_BLOCK_M > 1 && tq_decode_mma_wide_on<Loader>();
}

template <typename Loader>
__host__ __device__ constexpr int tq_verify_mma_wide_block_size()
{
    return BDX * TqWideShape<Loader, MTP_ROW_TILE>::kWarps;
}

template <typename Loader>
__host__ __device__ constexpr int tq_verify_mma_wide_kv_bytes()
{
    return TqWideShape<Loader, MTP_ROW_TILE>::kKvBytes;
}

// One CTA of the MTP verify kernel: its tile of the block's rows, each row
// r the single-token decode of its token (causal bound block_causal + r).
template <typename Loader, typename RangePolicy, typename OutputPolicy>
__device__ __forceinline__ void tq_verify_mma_wide_cta(
    const TqIoDtype* __restrict__ q,
    const uint8_t* __restrict__ cache,
    const typename Loader::LoaderTensors& lt,
    const int32_t* __restrict__ page_indices,
    const int32_t* __restrict__ page_indptr,
    const int32_t* __restrict__ last_page_len,
    float* __restrict__ partial_o,
    float* __restrict__ partial_lse,
    const int64_t token_stride, const int64_t page_stride,
    const int num_kv_heads, const int page_size,
    const int q_stride_seq, const int q_stride_tok, const int q_stride_h,
    const int num_splits,
    const int o_stride_batch, const int o_stride_split,
    const int o_stride_row, const int o_stride_head,
    const int lse_stride_batch, const int lse_stride_split,
    const int lse_stride_row, const int lse_stride_head,
    const int sliding_window,
    const float* __restrict__ q_prescale,
    float* __restrict__ aging_rows, int aging_window_start, int w_track, int num_qo_heads,
    const TqScoreMod& sm_base)
{
    constexpr int kRows = OutputPolicy::M;
    constexpr int M_TOTAL = OutputPolicy::M_TOTAL;
    constexpr int NUM_ROW_GROUPS = OutputPolicy::NUM_ROW_GROUPS;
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
    // verify, so every row tile partitions KV identically.
    const int block_causal = seq_len - M_TOTAL + 1;
    const int scan_lo = RangePolicy::scan_lo(seq_len, sliding_window, block_causal);
    const int scan_hi = RangePolicy::scan_hi(seq_len, sliding_window);
    const int scan_len = scan_hi - scan_lo;
    const int tokens_per_split = (scan_len > 0) ? (scan_len + num_splits - 1) / num_splits : 0;
    const int split_start = scan_lo + split_idx * tokens_per_split;
    const int split_end = (scan_len > 0) ? min(split_start + tokens_per_split, scan_hi) : scan_lo;
    const bool is_null = (seq_len == 0) || (scan_len <= 0) || (split_start >= scan_hi)
                         || (split_end <= split_start);

    extern __shared__ __align__(128) uint8_t smem_raw[];  // cp.async stage phase, see _turbo_attn_decode.cu
    float* codec_smem = reinterpret_cast<float*>(smem_raw + tq_verify_mma_wide_kv_bytes<Loader>());
    const int tid = threadIdx.y * BDX + threadIdx.x;
    Loader::template load_codec_smem<K_BIT_WIDTH, V_BIT_WIDTH>(
        codec_smem, lt, tid, tq_verify_mma_wide_block_size<Loader>());
    __syncthreads();

    TqWideRows io{};
    io.q_row_off = batch_idx * q_stride_seq + row_off * q_stride_tok + head0 * q_stride_h;
    io.q_stride_row = q_stride_tok;
    io.q_stride_h = q_stride_h;
    io.o_off = batch_idx * o_stride_batch + split_idx * o_stride_split + row_off * o_stride_row
             + head0 * o_stride_head;
    io.o_stride_row = o_stride_row;
    io.o_stride_head = o_stride_head;
    io.lse_off = batch_idx * lse_stride_batch + split_idx * lse_stride_split
               + row_off * lse_stride_row + head0 * lse_stride_head;
    io.lse_stride_row = lse_stride_row;
    io.lse_stride_head = lse_stride_head;
    io.causal0 = block_causal + row_off;
    io.has_sliding = sliding_window > 0;
    io.sliding_window = sliding_window;
    // aging_rows: [seq][row][qo head][w_track].
    io.aging_stride_row = num_qo_heads * w_track;
    io.aging_off = (batch_idx * M_TOTAL + row_off) * io.aging_stride_row + head0 * w_track;
    // Row r of the block is the token at block_causal + row_off + r - 1.
    io.sm = tq_score_mod_at(sm_base, io.causal0 - 1, batch_idx * M_TOTAL + row_off);
    tq_mma_wide_cta<Loader, RangePolicy, kRows>(
        q, io, cache, lt, page_indices, p_start, page_size, page_stride, token_stride,
        kv_head_idx, split_start, split_end, is_null, smem_raw, codec_smem, q_prescale,
        partial_o, partial_lse, aging_rows, aging_window_start, w_track);
}

// The verify aging emit's second step: out[seq][head][rel] is the sum over
// the block's rows, in row order from zero, of the scores the wide body wrote
// for the rows whose window holds the token -- the SIMT verify's running sum,
// over the same tokens (the scan range) and the same per-row predicate as the
// wide body's walk. Tokens outside the scan range keep what `out` held.
template <typename RangePolicy, int kMTotal>
__global__ void tq_verify_wide_aging_sum(
    const float* __restrict__ rows, float* __restrict__ out,
    const int32_t* __restrict__ page_indptr, const int32_t* __restrict__ last_page_len,
    int page_size, int num_qo_heads, int w_track, int aging_window_start, int sliding_window)
{
    const int b = blockIdx.x / num_qo_heads, h = blockIdx.x % num_qo_heads;
    const int num_pages = page_indptr[b + 1] - page_indptr[b];
    const int seq_len = num_pages > 0 ? (num_pages - 1) * page_size + last_page_len[b] : 0;
    const int block_causal = seq_len - kMTotal + 1;
    const int scan_lo = RangePolicy::scan_lo(seq_len, sliding_window, block_causal);
    const int scan_hi = RangePolicy::scan_hi(seq_len, sliding_window);
    if (seq_len == 0) return;
    const int64_t row_stride = (int64_t)num_qo_heads * w_track;
    const float* src = rows + (int64_t)b * kMTotal * row_stride + (int64_t)h * w_track;
    for (int rel = threadIdx.x; rel < w_track; rel += blockDim.x) {
        const int t = aging_window_start + rel;
        if (t < scan_lo || t >= scan_hi) continue;
        float sum = 0.0f;
        #pragma unroll
        for (int r = 0; r < kMTotal; ++r) {
            const int causal = block_causal + r;
            int lo = RangePolicy::row_lo_for(causal, sliding_window);
            if constexpr (RangePolicy::needs_window_mask) {
                if (sliding_window > 0) lo = max(lo, causal - sliding_window);
            }
            if (t >= lo && t < causal) sum = __fadd_rn(sum, src[r * row_stride + rel]);
        }
        out[((int64_t)b * num_qo_heads + h) * w_track + rel] = sum;
    }
}
