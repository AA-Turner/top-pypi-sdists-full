// SPDX-License-Identifier: Apache-2.0
// Tensor-core body of the single-token split-K decode (TQ_DECODE_MMA).
//
// Included by _turbo_attn_decode.cu after the kernel-wide constants; the
// kernel hands its split to tq_decode_mma_split once the prologue (codec
// tables, ring zone) is published.
//
// Why a different shape from the SIMT body: there every warp owns one query
// head and walks every staged token, so each K/V element is read from SMEM,
// widened and reduced once per head, and the per-token warp reductions and
// CTA barriers bind before DRAM does. Here one mma.m16n8k16 covers all eight
// query heads of the KV head at once, so a warp owns TOKENS instead: it
// stages its own 16-token sub-tiles through the Loader, keeps a private
// online-softmax state for all eight heads, and the CTA's warps merge their
// states once at the end, like splits. No CTA barrier runs inside the walk.
//
// Precision. K and V are staged in the loader's 16-bit tile type (the tile
// the SIMT path reads too: fp16 for the codec, the slab's own bf16 or fp16
// for bypass), so they enter the mma of that type exactly. A 16-bit Q is
// one exact term; a Q the prologue computes in fp32 (fused rotation, folded
// scale) is three (tq_mma::build_q_frags). The arithmetic is
// _turbo_attn_mma_core.cuh's; against fp64 the score dot and the output
// come out at or below the SIMT body's error
// (tests/kernels/test_decode_mma_numerics.py).
//
// Staging. The codec loader's code rows land in a per-warp cp.async ring
// and are decoded into one fp16 sub-tile, K then V. The bypass slab needs
// no decode, so its rows are copied by cp.async straight into per-stage
// K and V sub-tiles that the mma reads in place.
#pragma once

#ifndef TQ_DECODE_MMA
#define TQ_DECODE_MMA 0
#endif
// Whether a sliding-window build (the exact arm) reads a scalar side, vq2
// 2- and 3-bit codes and a fused-rotation sliced walk directly too
// (tkv.kernels._swa_direct_gate says which launches take that build).
#ifndef TQ_MMA_SWA_DIRECT
#define TQ_MMA_SWA_DIRECT 0
#endif
#ifndef TQ_DECODE_MMA_DIRECT
#define TQ_DECODE_MMA_DIRECT 1
#endif

#include "_turbo_attn_mma_core.cuh"
#include "_turbo_attn_mma_walk.cuh"
#include "_turbo_attn_decode_mma_wide.cuh"
#include "_turbo_attn_decode_mma_exact.cuh"

namespace tq_mma {
constexpr int kStages = 2;  // cp.async ring depth per warp: 2 keeps 2 CTAs of 4 warps per SM
// Resident warps a hinted build is held to: the most whose register share
// still holds the body without spilling (O is D / 4 registers per lane).
constexpr int kHintWarps = HEAD_DIM_V <= 128 ? 12 : 8;
// Dynamic SMEM a codec CTA of the tensor-core body may take (Q lead, warps'
// staging tiles and rings, codec tables): the build arch's opt-in
// (TKV_SMEM_OPTIN, _turbo_attn_decode_mma_wide.cuh) less 8 KB for the
// kernel's static SMEM. tq_decode_mma_warps keeps as many warps as fit it.
constexpr int kCodecSmemBudget = TKV_SMEM_OPTIN - 8 * 1024;
// A bypass CTA's Q lead and rings, which carry no codec tables: reserve 16 KB
// for the kernel's static SMEM (s_s + s_qf + s_m/s_d + launcher static SMEM can
// exceed 8 KB at wide heads like D=224, kWarps=4 on 99 KB sm_89).
constexpr int kBypassSmemBudget = TKV_SMEM_OPTIN - 16 * 1024;
// The sliding-window range's split floor, in sub-tiles per warp (see the
// kernel's split sizing): its scan is the window whatever the context.
#ifndef TQ_MMA_WINDOW_MIN_SUBTILES
#define TQ_MMA_WINDOW_MIN_SUBTILES 1
#endif
constexpr int kMinSubTilesWindow = TQ_MMA_WINDOW_MIN_SUBTILES;

// The direct walk's code fields. A side's codes are one LSB-first bitstream
// per row, dims (2p, 2p + 1) the 2 BW-bit field at bit 2 BW p: the vq2 pair
// index, or two scalar codes, low dim first.

// Code field of pair p of a BW-bit row (any byte alignment), assembled from
// the bytes it touches: the zone pass's rare per-pair read.
template <int BW>
__device__ __forceinline__ uint32_t pair_code(const uint8_t* row, int p)
{
    const int bit = 2 * BW * p;
    const uint8_t* b = row + (bit >> 3);
    uint32_t x = (uint32_t)b[0] | ((uint32_t)b[1] << 8);
    if constexpr (2 * BW + 7 > 16) x |= (uint32_t)b[2] << 16;
    return (x >> (bit & 7)) & ((1u << (2 * BW)) - 1u);
}
}  // namespace tq_mma

// Whether the single-token kernel runs the tensor-core body for `Loader`:
// the codec loader over an fp16 SMEM tile with rows it can stage
// asynchronously (TkvDecodeLoader::async_row_ok: any width 2..8), or the bypass loader over
// its 16-bit slab; up to 16 query heads per KV head (groups of eight, the
// mma's N; the last pads), no score tail. The codec at head_dim 64, 128 or
// 256 (the codec's own widths below 512), the bypass slab at any physical
// width 32..256 (O fragments stay in registers; the chunk tree and the
// m blocks take any multiple of 32 dims).
template <typename Loader>
__host__ __device__ constexpr bool tq_decode_mma_on()
{
    if constexpr (tq_decode_mma_wide_on<Loader>()) {
        return true;
    } else if constexpr (TQ_DECODE_MMA == 0) {
        return false;
    } else if constexpr (std::is_same_v<Loader, TkvDecodeLoader>) {
        // An fp32 SIMT tile runs the exact arm (tq_decode_mma_exact).
        return (std::is_same_v<typename Loader::SmemDtype, __half>
                || std::is_same_v<typename Loader::SmemDtype, float>)
            && Loader::template async_row_ok<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>()
            && TQ_VEC_SIZE_R == 0
            && BDY <= 2 * tq_mma::kHeads && (VEC_SIZE == 2 || VEC_SIZE == 4 || VEC_SIZE == 8);
    } else if constexpr (std::is_same_v<Loader, BypassDecodeLoader>) {
        // Any physical width up to 256 (the slab needs no vec-dequant
        // branch); a logical head of whole 4-byte words (tq_mma_bypass_chunk).
        return TQ_VEC_SIZE_R == 0 && LOGICAL_HEAD_DIM % 2 == 0
            && BDY <= 2 * tq_mma::kHeads && VEC_SIZE >= 1 && VEC_SIZE <= 8;
    } else {
        return false;
    }
}

template <typename Loader>
inline constexpr bool tq_mma_bypass_v = std::is_same_v<Loader, BypassDecodeLoader>;

// The cp.async chunk the bypass walk copies a head row in: 16 bytes where
// the logical row is whole 16-byte chunks, else 8, else 4 (an even logical
// head_dim; the host refuses an odd one). The slab's offsets and strides
// must be multiples of it (the launcher checks).
__host__ __device__ constexpr int tq_mma_bypass_chunk()
{
    return (LOGICAL_HEAD_DIM * 2) % 16 == 0 ? 16 : ((LOGICAL_HEAD_DIM * 2) % 8 == 0 ? 8 : 4);
}

// Terms of Q's fragments: one exact 16-bit term for a Q that arrives as its
// 16-bit input, three for a Q the prologue computes in fp32.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_qterms()
{
    return (TQ_FUSE_Q_ROT || Loader::folds_q_scale) ? 3 : 1;
}

// Whether the codec walk builds its mma fragments straight from the cp.async
// ring (TQ_DECODE_MMA_DIRECT): every lane reads its dim pairs' code fields
// out of the landed rows, at any K and V width. Otherwise each sub-tile is
// dequantised into an fp16 staging tile first and read back with ldmatrix. Reading the ring directly
// drops that tile (per-warp SMEM, which bounds residency) and its store /
// ldmatrix round trip; the fragments hold the same fp16 values.
template <typename Loader>
__host__ __device__ constexpr bool tq_decode_mma_direct()
{
    // The exact arm (an fp32 SIMT tile) reads its fragments straight from the
    // codes too: a vq2 side's entries are fp16 words, a scalar side's are
    // tabled as their fp16 terms (tq_mma::exact_term_store). Without
    // TQ_MMA_SWA_DIRECT only a 4-bit vq2 codebook on both sides.
    return TQ_DECODE_MMA_DIRECT != 0 && std::is_same_v<Loader, TkvDecodeLoader>
        && VEC_SIZE < 16
        && (!tq_decode_mma_exact<Loader>() || TQ_MMA_SWA_DIRECT
            || (K_BIT_WIDTH == 4 && V_BIT_WIDTH == 4 && VQ_MODE_K != 0 && VQ_MODE_V != 0));
}

// Whether the build runs the head-dim-sliced exact walk
// (_turbo_attn_decode_mma_sliced.cuh): the tile axis's width 2, on the exact
// direct walk, with one group of up to eight heads. Its slices copy their
// share of a code row as 16-byte chunks: an even code width a side.
template <typename Loader>
__host__ __device__ constexpr bool tq_decode_mma_sliced()
{
    // Its 64-dim slices read the code rows from global memory at the lane
    // width, so an exact head (stored rows narrower than that) walks whole.
    return TILE_TOKENS == 2 && tq_decode_mma_exact<Loader>() && tq_decode_mma_direct<Loader>()
        && K_BIT_WIDTH % 2 == 0 && V_BIT_WIDTH % 2 == 0
        && (TQ_MMA_SWA_DIRECT || !TQ_FUSE_Q_ROT)
        && !Loader::folds_q_scale && !EMIT_AGING_SCORES
        && BDY <= tq_mma::kHeads && HEAD_DIM_V % 64 == 0 && LOGICAL_HEAD_DIM == HEAD_DIM_V;
}

// Slices (warps) of the sliced walk: 64 head dims each.
__host__ __device__ constexpr int tq_decode_mma_slices()
{
    return HEAD_DIM_V / 64 > 0 ? HEAD_DIM_V / 64 : 1;
}

// A slice's staged code row (its K and V code bytes, then the norm words)
// and zone row (a ring row's K and V s8 values, then the scales), 16-byte
// rounded, and its warp's bytes: a cp.async ring of code rows, which the
// zone pass reuses once the walk has drained it.
__host__ __device__ constexpr int tq_decode_mma_slice_row_bytes()
{
    return (64 * K_BIT_WIDTH / 8 + 64 * V_BIT_WIDTH / 8 + 8 + 15) / 16 * 16;
}
__host__ __device__ constexpr int tq_decode_mma_slice_zone_row_bytes()
{
    return (2 * 64 + 8 + 15) / 16 * 16;
}
__host__ __device__ constexpr int tq_decode_mma_slice_region_bytes()
{
    constexpr int kRing = tq_mma::kStages * tq_mma::kSub * tq_decode_mma_slice_row_bytes();
    // A ring build's zone sub-tile holds a ring row and a code row per token
    // (see the sliced walk's zone pass).
    constexpr int kZone = TQ_RING
        ? tq_mma::kSub * (tq_decode_mma_slice_zone_row_bytes() + tq_decode_mma_slice_row_bytes())
        : 0;
    return kRing > kZone ? kRing : kZone;
}

// One cp.async ring stage. The codec's: a sub-tile of the loader's
// asynchronous code rows. Bypass: ONE side (K or V) of a sub-tile's rows.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_stage_bytes()
{
    if constexpr (tq_mma_bypass_v<Loader>)
        return tq_mma::kSub * (HEAD_DIM_V + tq_mma::kRowPad) * 2;
    else
        return tq_mma::kSub
             * TkvDecodeLoader::async_row_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
}

// Ring stages per warp. A bypass stage holds a side's rows themselves, so
// SMEM, not the bytes a DRAM rate needs in flight, is what bounds resident
// warps; it rings three half-sub-tiles (K_n, V_n and the next K landing)
// rather than two whole sub-tiles, a quarter less SMEM per warp at the same
// copy lead (see the bypass walk in tq_decode_mma_split).
template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_stages()
{
    return tq_mma_bypass_v<Loader> ? 3 : tq_mma::kStages;
}

// A ring-zone row as the zone pass lands it in a warp's ring region: a ring
// row's K and V s8 values, then both scales, or a code row (never wider).
__host__ __device__ constexpr int tq_decode_mma_zone_row_bytes()
{
    return (2 * HEAD_DIM_V + 8 + 15) / 16 * 16;
}

// A warp's cp.async ring region. A codec ring build lands each zone sub-tile
// in it (the zone pass: one round of dependent reads per sub-tile, both sides
// of a row in one copy), so it holds at least one such sub-tile. Narrow code
// rows (K + V under 8 bits at head_dim 128, K2V2 at 256) make the copy
// stages alone smaller than that; without the room the zone took the
// row-serial global path, one dependent chain per row and side.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_ring_region_bytes()
{
    constexpr int kStagesB = tq_decode_mma_stages<Loader>() * tq_decode_mma_stage_bytes<Loader>();
    if constexpr (!TQ_RING || tq_mma_bypass_v<Loader>) {
        return kStagesB;
    } else {
        constexpr int kZone = tq_mma::kSub * tq_decode_mma_zone_row_bytes();
        return kStagesB > kZone ? kStagesB : kZone;
    }
}

// The end merge's O row stride, in floats (see the merge in
// tq_decode_mma_split). A direct walk's O rows are dim pairs (pair_dim),
// which put a store's eight row groups 16 or 32 floats apart, on one bank:
// its row holds dim d at d + d / 32 in D + 3 D / 64 floats, so every store
// and every read of the merge lands on 32 distinct banks.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_merge_stride()
{
    return tq_decode_mma_direct<Loader>() ? HEAD_DIM_V + 3 * HEAD_DIM_V / 64 : HEAD_DIM_V + 4;
}

// One warp's share of the end merge: a row per query head, padded to whole
// groups of eight.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_merge_warp_bytes()
{
    return (BDY + tq_mma::kHeads - 1) / tq_mma::kHeads * tq_mma::kHeads
         * tq_decode_mma_merge_stride<Loader>() * 4;
}

// Bytes ahead of the warps' rings that the Q prologue writes its fp32 rows
// into. The walk's first loads are in flight while it runs, so its rows
// must not alias a ring: the staged codec's land in warp 0's staging
// sub-tile and bypass's in warp 0's third ring stage, neither of which a
// copy targets yet. A direct walk has neither, so a 3-term Q gets its own
// lead; a direct walk with a 16-bit Q reads each lane's dims from global
// memory and stages no rows.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_q_lead_bytes()
{
    return tq_decode_mma_direct<Loader>() && tq_decode_mma_qterms<Loader>() == 3
        ? tq_mma::kHeads * (HEAD_DIM_V + 8) * 4 : 0;
}

// Whether a direct walk keeps a scalar side's table as fp16 terms
// (tq_mma::exact_term_store) rather than fp32 entries.
template <typename Loader>
__host__ __device__ constexpr bool tq_decode_mma_term_tables()
{
    return tq_decode_mma_direct<Loader>() && tq_decode_mma_exact<Loader>()
        && (VQ_MODE_K == 0 || VQ_MODE_V == 0);
}

// Static SMEM an exact direct walk with a scalar side takes past the 8 KB
// tq_mma::kCodecSmemBudget leaves for it: a wide, three-term Q's fragments
// and the scalar tables' lo terms (s_qf, s_lo in tq_decode_mma_split) beside
// eight warps' score scratch.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_mma_terms_extra_static()
{
    if constexpr (tq_decode_mma_term_tables<Loader>()) {
        constexpr int kQf = (BDY + tq_mma::kHeads - 1) / tq_mma::kHeads
                          * tq_decode_mma_qterms<Loader>() * (HEAD_DIM_V / 8) * 32 * 4;
        constexpr int kLo = ((VQ_MODE_K ? 0 : 1 << K_BIT_WIDTH)
                             + (VQ_MODE_V ? 0 : 1 << V_BIT_WIDTH)) * 2;
        constexpr int kScratch = 8 * tq_mma::kScratchFloats * 4;
        constexpr int kOver = kQf + kLo + kScratch - 8 * 1024;
        return kOver > 0 ? kOver : 0;
    } else {
        return 0;
    }
}

// Warps per CTA of the tensor-core body. Its sub-tile is fixed at 16 tokens,
// so the autotuner's tile axis selects the CTA width instead: TILE_TOKENS / 4
// warps, each walking its own sub-tiles (the wide body: see
// tq_decode_mma_wide_groups). A bypass ring stage holds its sub-tile's K and
// V rows themselves, so at a wide head a CTA of that many rings outgrows the
// SM's shared memory: it keeps as many warps as fit tq_mma::kBypassSmemBudget.
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_decode_mma_warps()
{
    if constexpr (VEC_SIZE >= 16) {
        return tq_decode_mma_wide_slices() * tq_decode_mma_wide_groups<Loader>()
             * tq_wide_head_groups();
    } else if constexpr (tq_decode_mma_sliced<Loader>()) {
        return tq_decode_mma_slices();
    } else {
        constexpr int kTile =
            (TILE_TOKENS / 4) < 1 ? 1 : ((TILE_TOKENS / 4) > 8 ? 8 : (TILE_TOKENS / 4));
        if constexpr (tq_mma_bypass_v<Loader>) {
            constexpr int kFit = (tq_mma::kBypassSmemBudget - tq_decode_mma_q_lead_bytes<Loader>())
                               / (tq_decode_mma_stages<Loader>() * tq_decode_mma_stage_bytes<Loader>());
            return kTile < kFit ? kTile : (kFit < 1 ? 1 : kFit);
        } else {
            // The codec walk's warps each hold a staging sub-tile (a direct
            // walk has none) and a cp.async ring. At wide, deep codes those
            // outgrow a block: D=256 K8V8 at 4 warps is 101376 B before the
            // codec tables and the kernel's static SMEM, past a 99 KB opt-in,
            // so the launch failed as a bare "invalid argument". It
            // keeps as many warps as fit tq_mma::kCodecSmemBudget beside the
            // tables (the rest of the opt-in is the static SMEM's).
            constexpr int kStaged =
                (tq_decode_mma_direct<Loader>() ? 0
                    : tq_mma::kSub * (HEAD_DIM_V + tq_mma::kRowPad) * (int)sizeof(__half))
                + tq_decode_mma_ring_region_bytes<Loader>();
            // Two head groups' merge rows outgrow a staged warp of narrow
            // code rows: that warp is priced at them, and the static SMEM at
            // the two groups' Q fragments, which the 8 KB does not cover.
            constexpr bool kByMerge = TQ_BLOCK_M == 1 && !tq_decode_mma_direct<Loader>()
                                   && tq_decode_mma_merge_warp_bytes<Loader>() > kStaged;
            constexpr int kPerWarp = kByMerge ? tq_decode_mma_merge_warp_bytes<Loader>() : kStaged;
            constexpr int kQFrags = kByMerge
                ? 2 * tq_decode_mma_qterms<Loader>() * (HEAD_DIM_V / 8) * BDX * 4 : 0;
            constexpr int kFit = (tq_mma::kCodecSmemBudget - tq_decode_mma_q_lead_bytes<Loader>()
                                  - tq_decode_mma_terms_extra_static<Loader>()
                                  - TkvDecodeLoader::codec_smem_floats<K_BIT_WIDTH, V_BIT_WIDTH>()
                                        * (int)sizeof(float) - kQFrags)
                               / kPerWarp;
            return kTile < kFit ? kTile : (kFit < 1 ? 1 : kFit);
        }
    }
}

// Tokens a CTA walks per step, what the live-length split sizing counts in:
// a sub-tile per warp, or per token group of the wide body (its slices and
// head groups walk one sub-tile together, so counting them as warps would
// size its splits several times too long and idle most SMs at short
// context).
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_decode_mma_step_tokens()
{
    if constexpr (VEC_SIZE >= 16)
        return tq_decode_mma_wide_groups<Loader>() * tq_mma::kSub;
    else if constexpr (tq_decode_mma_sliced<Loader>())
        return tq_mma::kSub;  // the sliced walk's warps share each sub-tile
    else
        return tq_decode_mma_warps<Loader>() * tq_mma::kSub;
}

// Dynamic SMEM ahead of the codec tables: the Q lead, then per warp the
// cp.async ring and (staged codec) the fp16 staging sub-tile. The end merge
// reuses these bytes and can be what sizes them: a direct walk has no staging
// tile, and past eight query heads a warp merges two groups' rows, more than
// it stages of narrow codes.
template <typename Loader = TkvDecodeLoader>
__host__ __device__ constexpr int tq_decode_mma_kv_bytes()
{
    if constexpr (VEC_SIZE >= 16) {
        return tq_decode_mma_wide_kv_bytes<Loader>();
    } else if constexpr (tq_decode_mma_sliced<Loader>()) {
        return tq_decode_mma_slices() * tq_decode_mma_slice_region_bytes();
    } else {
        constexpr int kW = tq_decode_mma_warps<Loader>();
        constexpr int kTile = tq_mma_bypass_v<Loader> || tq_decode_mma_direct<Loader>()
            ? 0 : tq_mma::kSub * (HEAD_DIM_V + tq_mma::kRowPad) * (int)sizeof(__half);
        constexpr int kBytes = tq_decode_mma_q_lead_bytes<Loader>()
             + kW * (kTile + tq_decode_mma_ring_region_bytes<Loader>());
        // The end merge's buffer (a one-warp CTA stages its partial stores in
        // it too).
        constexpr int kMerge = kW * tq_decode_mma_merge_warp_bytes<Loader>();
        return kMerge > kBytes ? kMerge : kBytes;
    }
}

// What the CTA's prologue hands the walk once its barrier has passed: the
// ring's zone (TkvDecodeLoader::ring_zone; empty without the ring).
struct TqMmaZone {
    int win, lo, n;
};

// What the narrow body loads at the very top of the kernel, ahead of the
// page-table chain (page_indptr -> sequence length -> page_indices -> first
// ring copy). None of it depends on the sequence, so its round trip runs
// under that chain, and the tables and Q fragments are built while the first
// ring copies are in flight rather than after they land: a short split is
// mostly this prologue.
//   q:    this lane's Q pairs, head g, dims 8c + 2qd, +1 (a direct walk with
//         a 16-bit Q; see tq_decode_mma_split).
//   cent: both vq2 tables' entries of this thread.
//   tk, tv: a scalar side's (a direct walk's), in one round trip where the
//         loader's loop takes one per entry and side.
template <typename Loader>
struct TqMmaEarly {
    static constexpr bool kQ =
        tq_decode_mma_direct<Loader>() && tq_decode_mma_qterms<Loader>() == 1;
    static constexpr bool kCent =
        std::is_same_v<Loader, TkvDecodeLoader> && VQ_MODE_K != 0 && VQ_MODE_V != 0;
    static constexpr int kGroups = (BDY + tq_mma::kHeads - 1) / tq_mma::kHeads;
    static constexpr int kNK = tq_cent_smem_floats<K_BIT_WIDTH, (VQ_MODE_K != 0)>();
    static constexpr int kNV = tq_cent_smem_floats<V_BIT_WIDTH, (VQ_MODE_V != 0)>();
    // Each lane's Q pairs as their raw 16-bit elements, one word per pair:
    // widened only when the fragments are built (inside prep), so the loads
    // stay in flight under the page-table reads instead of stalling them.
    uint32_t q[kQ ? kGroups : 1][kQ ? HEAD_DIM_V / 8 : 1];
    TqVqCentPair<kCent ? kNK : 1, kCent ? kNV : 1> cent;
    // The exact walk builds its terms from them. Not the fp16 walk: behind a
    // full-attention ring zone they cost more than the round trips they save.
    static constexpr bool kTab =
        tq_decode_mma_direct<Loader>() && tq_decode_mma_exact<Loader>();
    static constexpr bool kTabK = kTab && VQ_MODE_K == 0;
    static constexpr bool kTabV = kTab && VQ_MODE_V == 0;
    static constexpr int kTabT = tq_decode_mma_warps<Loader>() * BDX;
    static constexpr int kTK = kTabK ? (kNK + kTabT - 1) / kTabT : 1;
    static constexpr int kTV = kTabV ? (kNV + kTabT - 1) / kTabT : 1;
    float tk[kTK], tv[kTV];
    // A three-term Q (built in fp32 by the prologue): this lane's elements
    // of each head row its warp builds, and with the Hadamard fusion its
    // prescale. Loaded at entry they are in flight ahead of the walk's first
    // copies; loaded by the prologue they queue behind them.
    static constexpr bool kQRows = tq_decode_mma_direct<Loader>()
        && tq_decode_mma_qterms<Loader>() == 3 && !tq_mma_bypass_v<Loader>
        && LOGICAL_HEAD_DIM == HEAD_DIM_V && Q_ROW_VEC_OK && VEC_SIZE % 2 == 0;
    static constexpr int kRowWarps = tq_decode_mma_warps<Loader>();
    static constexpr int kRowHeads = (tq_mma::kHeads + kRowWarps - 1) / kRowWarps;
    uint32_t qr[kQRows ? kGroups : 1][kQRows ? kRowHeads : 1][kQRows ? VEC_SIZE / 2 : 1];
    float ps[TQ_FUSE_Q_ROT ? VEC_SIZE : 1];

    // The pair a word holds, widened as the fragment build expects.
    __device__ __forceinline__ static float2 widen(uint32_t word)
    {
        const TqIoDtype* p = reinterpret_cast<const TqIoDtype*>(&word);
        return make_float2(tq_elem2float(p[0]), tq_elem2float(p[1]));
    }

    // Row k of group gr's rows (kQRows), widened as tq_load_gmem_elem_vec
    // widens them. The indices may be runtime values: the rows stay in
    // registers, picked by compare.
    __device__ __forceinline__ void q_row(int gr, int k, float (&qv)[VEC_SIZE]) const
    {
        if constexpr (kQRows) {
            uint32_t wd[VEC_SIZE / 2];
            #pragma unroll
            for (int i = 0; i < VEC_SIZE / 2; ++i) wd[i] = qr[0][0][i];
            #pragma unroll
            for (int a = 0; a < kGroups; ++a) {
                #pragma unroll
                for (int b = 0; b < kRowHeads; ++b) {
                    if (a == gr && b == k) {
                        #pragma unroll
                        for (int i = 0; i < VEC_SIZE / 2; ++i) wd[i] = qr[a][b][i];
                    }
                }
            }
            #pragma unroll
            for (int i = 0; i < VEC_SIZE / 2; ++i) {
                const float2 f = widen(wd[i]);
                qv[2 * i] = f.x;
                qv[2 * i + 1] = f.y;
            }
        } else {
            (void)gr; (void)k; (void)qv;
        }
    }
};

template <typename Loader>
__device__ __forceinline__ void tq_decode_mma_early_load(
    TqMmaEarly<Loader>& e, const TqIoDtype* __restrict__ q, int q_row_off, int q_stride_h,
    const typename Loader::LoaderTensors& lt, int tid, int block_size,
    const float* __restrict__ q_prescale)
{
    using E = TqMmaEarly<Loader>;
    (void)q_prescale;
    if constexpr (E::kQRows) {
        // The prologue's assignment: warp w builds heads w, w + kRowWarps, ...
        const int tx = threadIdx.x, w = threadIdx.y;
        #pragma unroll
        for (int gr = 0; gr < E::kGroups; ++gr) {
            #pragma unroll
            for (int k = 0; k < E::kRowHeads; ++k) {
                const int hh = w + k * E::kRowWarps;
                const int h = gr * tq_mma::kHeads + hh;
                #pragma unroll
                for (int i = 0; i < VEC_SIZE / 2; ++i) e.qr[gr][k][i] = 0u;
                if (hh < tq_mma::kHeads && h < BDY) {
                    const TqIoDtype* row = q + q_row_off + h * q_stride_h + tx * VEC_SIZE;
                    if constexpr (VEC_SIZE == 8) {
                        const uint4 v = *reinterpret_cast<const uint4*>(row);
                        e.qr[gr][k][0] = v.x; e.qr[gr][k][1] = v.y;
                        e.qr[gr][k][2] = v.z; e.qr[gr][k][3] = v.w;
                    } else if constexpr (VEC_SIZE == 4) {
                        const uint2 v = *reinterpret_cast<const uint2*>(row);
                        e.qr[gr][k][0] = v.x; e.qr[gr][k][1] = v.y;
                    } else {
                        #pragma unroll
                        for (int i = 0; i < VEC_SIZE / 2; ++i)
                            e.qr[gr][k][i] = reinterpret_cast<const uint32_t*>(row)[i];
                    }
                }
            }
        }
#if TQ_FUSE_Q_ROT
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) e.ps[i] = q_prescale[tx * VEC_SIZE + i];
#endif
    }
    if constexpr (E::kTabK) {
        #pragma unroll
        for (int j = 0; j < E::kTK; ++j)
            e.tk[j] = tid + j * E::kTabT < E::kNK ? __ldg(lt.k_centroids + tid + j * E::kTabT) : 0.0f;
    }
    if constexpr (E::kTabV) {
        #pragma unroll
        for (int j = 0; j < E::kTV; ++j)
            e.tv[j] = tid + j * E::kTabT < E::kNV ? __ldg(lt.v_centroids + tid + j * E::kTabT) : 0.0f;
    }
    if constexpr (E::kCent)
        tq_load_vq_centroid_pair_regs<E::kNK, E::kNV>(
            e.cent, lt.k_centroids, lt.v_centroids, tid, block_size);
    if constexpr (E::kQ) {
        const int tx = threadIdx.x, g = tx >> 2, qd = tx & 3;
        #pragma unroll
        for (int gr = 0; gr < E::kGroups; ++gr) {
            const int h = gr * tq_mma::kHeads + g;
            const TqIoDtype* q_row = q + q_row_off + h * q_stride_h;
            #pragma unroll
            for (int c = 0; c < HEAD_DIM_V / 8; ++c) {
                const int d = 8 * c + 2 * qd;
                // A padded head, or dims past the logical head, hold +0
                // elements (the zero bits widen to +0.0f).
                uint32_t word = 0u;
                if (h < BDY) {
                    if constexpr ((LOGICAL_HEAD_DIM == HEAD_DIM_V || TQ_FUSE_OSCAR_Q)
                                  && Q_ROW_VEC_OK) {
                        // The pair is one aligned word (the row contract
                        // tq_load_gmem_elem_vec reads Q under).
                        word = __ldg(reinterpret_cast<const unsigned int*>(q_row + d));
                    } else {
                        TqIoDtype pr[2];
                        const bool full = LOGICAL_HEAD_DIM == HEAD_DIM_V || TQ_FUSE_OSCAR_Q;
                        pr[0] = (full || d < LOGICAL_HEAD_DIM) ? q_row[d] : TqIoDtype{};
                        pr[1] = (full || d + 1 < LOGICAL_HEAD_DIM) ? q_row[d + 1] : TqIoDtype{};
                        word = *reinterpret_cast<const uint32_t*>(pr);
                    }
                }
                e.q[gr][c] = word;
            }
        }
    }
}

// load_codec_smem for a direct walk with a scalar side: that side's fp32
// entries are the early loads'. A build that keeps the side as terms stores
// it itself, ahead of the same barrier (tq_decode_mma_split).
template <typename Loader>
__device__ __forceinline__ void tq_decode_mma_store_tables(
    float* codec_smem, const TqMmaEarly<Loader>& e, const typename Loader::LoaderTensors& lt,
    int tid, int block_size)
{
    using E = TqMmaEarly<Loader>;
    constexpr bool kTerms = tq_decode_mma_term_tables<Loader>();
    auto put = [&](const auto& mine, int count, int n, float* at) {
        #pragma unroll
        for (int j = 0; j < count; ++j)
            if (tid + j * block_size < n) at[tid + j * block_size] = mine[j];
    };
    if constexpr (!E::kTabK)
        tq_load_vq_centroids_smem(codec_smem, lt.k_centroids, E::kNK, tid, block_size);
    else if constexpr (!kTerms)
        put(e.tk, E::kTK, E::kNK, codec_smem);
    if constexpr (!E::kTabV)
        tq_load_vq_centroids_smem(codec_smem + E::kNK, lt.v_centroids, E::kNV, tid, block_size);
    else if constexpr (!kTerms)
        put(e.tv, E::kTV, E::kNV, codec_smem + E::kNK);
}

// `prep(mid)` stages the codec tables (and, with the ring, parks its zone),
// runs `mid`, ends in the CTA barrier that publishes both, and returns the
// zone. The body calls it once its first ring copies are issued, with `mid`
// building the Q fragments from the early loads, so that work runs under the
// copies' DRAM round trip.
template <typename Loader, typename RangePolicy, typename Prep>
__device__ __forceinline__ void tq_decode_mma_split(
    const TqIoDtype* __restrict__ q, int q_row_off, int q_stride_h,
    const uint8_t* __restrict__ cache, const typename Loader::LoaderTensors& lt,
    const int32_t* __restrict__ page_indices, int p_start, int page_size,
    int64_t page_stride, int64_t token_stride,
    int kv_head_idx, int num_kv_heads, int head_dim,
    int split_start, int split_end, bool is_null, int seq_len,
    bool has_sliding, int sliding_lo,
    Prep&& prep, const TqMmaEarly<Loader>& early,
    uint8_t* smem_raw, const float* codec_smem,
    const float* __restrict__ q_prescale,
    float* __restrict__ partial_o, int o_off, int o_stride_head,
    float* __restrict__ partial_lse, int lse_off, int lse_stride_head,
    float* __restrict__ aging_out, int aging_row_off, int aging_window_start, int w_track,
    const TqScoreMod& sm)
{
    using namespace tq_mma;
    // The tile's element type is the mma's (see the precision note above).
    // The exact arm (an fp32 SIMT tile) stages fp16 codebook entries.
    constexpr bool kExact = tq_decode_mma_exact<Loader>();
    using MT = std::conditional_t<kExact, __half, typename Loader::SmemDtype>;
    static_assert(std::is_same_v<MT, __half> || std::is_same_v<MT, __nv_bfloat16>,
                  "the tensor-core body reads a 16-bit tile");
    constexpr bool kBypass = tq_mma_bypass_v<Loader>;
    // A Q the prologue computes in fp32 is carried as three terms.
    constexpr int kQTerms = tq_decode_mma_qterms<Loader>();
    // Fragments straight from the ring (tq_decode_mma_direct); a 16-bit Q is
    // then read from global memory, so no Q rows are staged.
    constexpr bool kDirect = tq_decode_mma_direct<Loader>();
    constexpr bool kQGlobal = kDirect && kQTerms == 1;
    constexpr int kWarps = tq_decode_mma_warps<Loader>();
    constexpr int D = HEAD_DIM_V;
    constexpr int kStride = D + kRowPad;  // elements per staged row
    constexpr int kChunks = D / 8;        // 8-dim k chunks of S^T = K Q^T
    constexpr int kMBlocks = D / 16;      // 16-dim m blocks of O^T = V^T P^T
    // Query heads run in groups of eight (the mma's N) against the same
    // staged K and V; the last group pads with zero heads.
    constexpr int kGroups = (BDY + kHeads - 1) / kHeads;
    constexpr int kHPad = kGroups * kHeads;
    // The staging bytes also carry the Q prologue's rows and the end merge.
    // (Never instantiated at VEC_SIZE 16, where the wide body runs.)
    // The prologue runs while the first sub-tiles' copies are in flight, so
    // its rows must stay inside warp 0's staging tile, clear of every ring.
    // (Bypass: in warp 0's third ring stage, which no copy targets until the
    // prologue is done; see the bypass walk. Direct: tq_decode_mma_q_lead_bytes.)
    static_assert(VEC_SIZE >= 16 || kBypass || kDirect
                      || kHeads * (D + 8) * 4 <= kSub * (D + kRowPad) * (int)sizeof(__half),
                  "Q prologue rows must not reach warp 0's cp.async ring");
    static_assert(VEC_SIZE >= 16
                  || (kQGlobal || kHeads * (D + 8) * 4 <= tq_decode_mma_kv_bytes<Loader>())
                  && kWarps * kHPad * tq_decode_mma_merge_stride<Loader>() * 4
                         <= tq_decode_mma_kv_bytes<Loader>(),
                  "Q prologue / merge must fit the staging SMEM");
    const int tx = threadIdx.x;
    const int w = threadIdx.y;
    const int g = tx >> 2;   // fragment row group
    const int qd = tx & 3;   // fragment column pair

    __shared__ __align__(16) float s_s[kWarps][kHeads][kSStride];
    __shared__ float s_m[kWarps][kHPad];
    __shared__ float s_d[kWarps][kHPad];

    if (is_null) {
        for (int h = w * BDX + tx; h < BDY; h += kWarps * BDX) {
            partial_lse[lse_off + h * lse_stride_head + 0] = -1e30f;
            partial_lse[lse_off + h * lse_stride_head + 1] = 0.0f;
        }
        return;
    }

    // One exact 16-bit term for a Q that arrives as its 16-bit input, three
    // for a Q the prologue computes in fp32. Built after the walk's first
    // loads are issued (below), so their DRAM latency runs under it.
    __shared__ uint32_t s_qf[kGroups][kQTerms * kChunks * BDX];
    float q_unscale[kGroups];

    // This warp's bytes: (codec) a staging sub-tile, a sub-tile's K and then
    // its V once Q.K^T has read K, so one buffer serves both; then the ring.
    constexpr int kStageBytes = tq_decode_mma_stage_bytes<Loader>();
    // A direct walk stages only the ring zone's rows, into its own ring
    // region once the walk has drained it.
    constexpr int kTileBytes = (kBypass || kDirect) ? 0 : kSub * kStride * 2;
    constexpr int kRing = tq_decode_mma_stages<Loader>();
    constexpr int kRegionBytes = tq_decode_mma_ring_region_bytes<Loader>();
    static_assert(!TQ_RING || kBypass || kSub * tq_decode_mma_zone_row_bytes() <= kRegionBytes,
                  "a ring zone sub-tile must fit the warp's ring region");
    static_assert(kRegionBytes % 16 == 0, "ring regions must stay 16-byte aligned");
    static_assert(kTileBytes % 16 == 0 && kStageBytes % 16 == 0
                      && tq_decode_mma_q_lead_bytes<Loader>() % 16 == 0,
                  "cp.async ring stages must stay 16-byte aligned");
    static_assert(!kBypass || kHeads * (D + 8) * 4 <= kStageBytes,
                  "the Q prologue rows fit warp 0's third bypass stage");
    uint8_t* warp_smem = smem_raw + tq_decode_mma_q_lead_bytes<Loader>()
                       + w * (kTileBytes + kRegionBytes);
    MT* kv_sub = reinterpret_cast<MT*>(warp_smem);
    uint8_t* ring = warp_smem + kTileBytes;

    // Online softmax state of head g (identical on the quad's four lanes;
    // d_run is this lane's share of the denominator) and O^T for heads
    // 2qd, 2qd + 1 over dims 16 mb + g (+ 8), scaled by kPScale.
    float o[kGroups][kMBlocks][4];
    float m_run[kGroups], d_run[kGroups];
    #pragma unroll
    for (int gr = 0; gr < kGroups; ++gr) {
        #pragma unroll
        for (int mb = 0; mb < kMBlocks; ++mb)
            o[gr][mb][0] = o[gr][mb][1] = o[gr][mb][2] = o[gr][mb][3] = 0.0f;
        m_run[gr] = -1e30f;
        d_run[gr] = 0.0f;
    }

    // Which of the sub-tile at t0's tokens the softmax takes, warp-uniform.
    // Warp w owns the sub-tiles whose absolute index t0 / 16 is w mod
    // kWarps, whatever the walk's start: which warp folds a token, and so
    // the order the end merge combines them in, is then a function of the
    // token alone and not of where a split (or a verify launch) begins.
    auto first_of = [&](int lo) -> int { return first_subtile<kWarps>(lo, w); };

    // The live tokens are one run [max(lo, window start), hi) of the sub-tile,
    // so the mask is two clamped shifts, not a test per token.
    auto live_bits = [&](int t0, int lo, int hi) -> unsigned {
        int a = lo;
        if constexpr (RangePolicy::needs_window_mask) {
            if (has_sliding) a = max(a, sliding_lo);
        }
        const int b0 = min(max(a - t0, 0), kSub);
        const int b1 = min(max(hi - t0, 0), kSub);
        return ((1u << b1) - 1u) & ~((1u << b0) - 1u);
    };

    // Q.K^T of the staged K and the online softmax update of (m, d), per
    // head group; then O += V^T P^T over the staged V.
    // The aging emit writes the pre-softmax scores the SIMT body writes:
    // head gr * 8 + g's at tokens 2qd, +1, +8, +9 of the sub-tile at t0.
    struct PFrags {
        PFragT<MT> f[kGroups];
    };
    // Score modifiers of group gr's head g (a padding head of the last group
    // is no head: its slope is never read).
    auto mod_scores = [&](int gr, float (&sc)[4], int t0) {
        score_mod4(sc, sm, kv_head_idx * BDY + gr * kHeads + g, gr * kHeads + g < BDY, t0);
    };
    auto finish_scores = [&](int gr, const float (&sc_in)[4], unsigned live, int t0,
                             bool emit_lse = false, float* clse_base = nullptr, int max_qh = 0) {
            float sc[4] = {sc_in[0], sc_in[1], sc_in[2], sc_in[3]};
            mod_scores(gr, sc, t0);
            if constexpr (EMIT_AGING_SCORES) {
                const int h = gr * kHeads + g;
                #pragma unroll
                for (int i = 0; i < 4; ++i) {
                    const int r = 2 * qd + (i & 1) + (i >> 1) * 8;
                    const int rel = t0 + r - aging_window_start;
                    if (h < BDY && ((live >> r) & 1u) && rel >= 0 && rel < w_track)
                        aging_out[aging_row_off + h * w_track + rel] = sc[i];
                }
            }
            float* clse_ptr = nullptr;
            if (emit_lse) {
                const int h_local = gr * kHeads + g;
                const int head_idx = kv_head_idx * BDY + h_local;
                if (h_local < BDY && head_idx < max_qh) clse_ptr = clse_base + head_idx;
            }
            return softmax_tile<MT>(sc, live, m_run[gr], d_run[gr], nullptr, nullptr,
                                    emit_lse, clse_ptr);
    };
    auto scores_sub = [&](const MT* k_tile, unsigned live, int t0,
                          bool emit_lse = false, float* clse_base = nullptr, int max_qh = 0) -> PFrags {
        PFrags pf;
        #pragma unroll
        for (int gr = 0; gr < kGroups; ++gr) {
            float sc[4];
            scores<D, kQTerms, MT>(k_tile, kStride, s_qf[gr], &s_s[w][0][0], q_unscale[gr], sc);
            pf.f[gr] = finish_scores(gr, sc, live, t0, emit_lse, clse_base, max_qh);
        }
        return pf;
    };
    if constexpr (!EMIT_AGING_SCORES) {
        (void)aging_out; (void)aging_row_off; (void)aging_window_start; (void)w_track;
    }
    // A direct walk's O rows are dim pairs: row r of m block mb is dim
    // pair_dim(mb, r), so the rows g and g + 8 a lane feeds are the two dims
    // of one code byte, and a lane's pairs over every m block are the
    // contiguous bytes [g kMBlocks, (g + 1) kMBlocks) of a V code row. Each
    // O element still sums the same products; only its place moves.
    auto pair_dim = [](int mb, int r) { return 2 * ((r & 7) * kMBlocks + mb) + (r >> 3); };
    auto accumulate_sub = [&](const MT* v_tile, const PFrags& pf) {
        if constexpr (kDirect) {
            // Staged V rows (the ring zone) in the pair layout: one half2 per
            // token and pair, split into the two rows' halves.
            const MT* vt = v_tile + 2 * qd * kStride;
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr)
                accumulate_pv_a<D, MT>([&](int mb, uint32_t (&r)[4]) {
                    const int d = 2 * (g * kMBlocks + mb);
                    const uint32_t u0 = *reinterpret_cast<const uint32_t*>(vt + d);
                    const uint32_t u1 = *reinterpret_cast<const uint32_t*>(vt + kStride + d);
                    const uint32_t u2 = *reinterpret_cast<const uint32_t*>(vt + 8 * kStride + d);
                    const uint32_t u3 = *reinterpret_cast<const uint32_t*>(vt + 9 * kStride + d);
                    r[0] = __byte_perm(u0, u1, 0x5410);
                    r[1] = __byte_perm(u0, u1, 0x7632);
                    r[2] = __byte_perm(u2, u3, 0x5410);
                    r[3] = __byte_perm(u2, u3, 0x7632);
                }, pf.f[gr], o[gr]);
        } else {
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr)
                accumulate_pv<D, MT>(v_tile, kStride, pf.f[gr], o[gr]);
        }
    };

    using KSide = std::integral_constant<bool, false>;
    using VSide = std::integral_constant<bool, true>;
    // ── Walk: this warp's sub-tiles w, w + kWarps, ... of the split. Each
    // sub-tile's rows are copied into a kStages-deep SMEM ring with
    // cp.async, so kStages - 1 sub-tiles of loads are in flight while one is
    // staged and computed. How many bytes a warp keeps in flight, not the
    // instructions it issues, is what sets the decode's DRAM rate; a
    // register prefetch buys depth only with registers, which cost resident
    // warps.
    // The split's end until the prologue's barrier; then, with the ring, the
    // zone's start. The first loads may so fetch rows of the zone; they
    // enter the walk as masked rows, as rows past its end do.
    int walk_hi = split_end;
#if TQ_RING
    // The exact arm's zone rows go through cp.async at this row stride (see
    // the zone pass), and its zone pass takes the whole sub-tile the zone
    // starts in, the codes rows ahead of the zone included: a split whose
    // walk would otherwise end in that sub-tile runs it twice, one chain
    // after the other.
    // The zone is a function of the sequence length and the split alone
    // (TkvDecodeLoader::ring_zone), so it is known before the first copy is
    // issued: the walk's first copies then stop at the zone, rather than
    // fetching code rows of zone tokens that the walk masks off, and a warp
    // whose split is all zone starts its first zone sub-tile's dependent
    // reads (page entry, ring map, ring tag, the rows) under the prologue.
    constexpr int kZRowB = tq_decode_mma_zone_row_bytes();
    constexpr bool kZoneAsync = !kBypass && kSub * kZRowB <= kRegionBytes;
    int zone_base = split_end, zone_top = split_end, zone_win = split_end;
    // The window ring's own build. A window zone sits whole on the launch's last
    // split and sets its time, so this build spends registers and code on that
    // sub-tile and compiles the comb's in-walk chunks out. The comb reads its
    // ring rows inside the walk, where every split would pay for the register
    // allocation, so its build (TQ_RING == 1) goes without them.
    constexpr bool kWindowRing = TQ_RING == 2 && kDirect && !kExact;
    // Whether a zone-only warp issues its first zone sub-tile ahead of the
    // prologue (below). It pays wherever the last split is all zone, which is
    // every short context: that split is the launch's longest, and the chain
    // of dependent reads is what it waits on. The TQ_RING == 1 build does so to
    // head_dim 128 only: at 256 its build is at the register limit, where the
    // zone computed ahead of the Q prologue costs the longer splits.
    constexpr bool kZoneEarly = kZoneAsync && !kBypass && (VEC_SIZE <= 4 || kWindowRing);
    // In comb_c16_s (ring_w < 0) with 16-aligned pages and p_start, every
    // 16-token sub-tile in the main walk is a single aligned 16-token chunk.
    // Walking the full split in the pipelined codec walk avoids running the
    // non-pipelined zone loop on the ~95% archival pure-code sub-tiles.
    // A build that cannot hold a comb compiles none of it: a chunk base known to
    // be -1 would still cost each walk step its shuffles and a spilled table.
    constexpr bool kComb = !kBypass && !kWindowRing;
    const bool comb_pipelined = kComb && (lt.ring_q != nullptr) && (lt.ring_w < 0)
                                && ((page_size & 15) == 0);
    (void)seq_len;
    if constexpr (kZoneEarly) {
        if (!comb_pipelined) {
            const auto rz = TkvDecodeLoader::ring_zone<kSub>(lt, seq_len, split_start, split_end);
            zone_base = (kExact && kZoneAsync && rz.n > 0)
                ? max(split_start, rz.lo / kSub * kSub) : rz.lo;
            walk_hi = zone_base;
            zone_top = rz.lo + rz.n;
            zone_win = rz.win;
        }
    }
#else
    (void)seq_len;
#endif
    const int walk_lo = split_start;
    constexpr int kStep = kWarps * kSub;
    // The codec walk resolves a sub-tile's page entries an iteration before
    // it issues its copies: with one warp per scheduler nothing else hides
    // the page table read, and a copy's address waits on it. Only lanes whose
    // token is in the walk read the table.
    struct PageRef {
        int pidx, entry;
        bool ok;
#if TQ_RING
        int ring_base;
#endif
    };
    auto resolve = [&](int t0) -> PageRef {
#if TQ_RING
        PageRef p{0, 0, false, -1};
#else
        PageRef p{0, 0, false};
#endif
        const int t = t0 + (tx & (kSub - 1));
        if (t >= walk_lo && t < walk_hi) {
            tq_compute_page_entry(t, p_start, page_size, page_indices, p.pidx, p.entry);
            p.ok = true;
        }
#if TQ_RING
        if (comb_pipelined) {
            int rb = p.ok ? TkvDecodeLoader::ring_chunk_base(
                lt, (int64_t)p.pidx * page_size + (p.entry & ~15)) : -1;
            rb = max(rb, __shfl_xor_sync(0xffffffffu, rb, 16));
            rb = max(rb, __shfl_xor_sync(0xffffffffu, rb, 8));
            rb = max(rb, __shfl_xor_sync(0xffffffffu, rb, 4));
            rb = max(rb, __shfl_xor_sync(0xffffffffu, rb, 2));
            rb = max(rb, __shfl_xor_sync(0xffffffffu, rb, 1));
            p.ring_base = rb;
        }
#endif
        return p;
    };
    // A sub-tile's copies go over the warp row-major: a row's code chunks on
    // consecutive lanes, so one copy instruction reads whole rows (at 4 bits,
    // D=128, 8 lanes take a row's two 64-byte runs), then its rows' norm
    // words, which sit side by side in a page tail. One chunk of 16 rows a
    // copy (two lanes a row) made every request a single sector: twice the
    // L2 requests for the bytes, which bound the walk's DRAM rate. Each
    // 8-lane phase writes one row's contiguous bytes, clear of bank
    // conflicts. Lane r < kSub resolved row r (resolve); the copying lanes
    // take its slot by shuffle, so the whole warp calls this.
    auto issue_ref = [&](const PageRef& p, int stage_i) {
        if constexpr (!kBypass) {
            constexpr int kRowB =
                Loader::template async_row_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
            constexpr int kCC =
                Loader::template async_code_chunks<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
            constexpr int kN = kSub * (kCC + 2);
            uint8_t* st = ring + stage_i * kStageBytes;
            // Where every lane copies one chunk of each row it copies (whole
            // rows per copy instruction, and one lane pair per row's norm
            // words), that chunk's offsets are the lane's own: each copy is
            // then its row's slot by shuffle plus a fixed offset. The slot
            // (-1: not in the walk) is formed here by the row's own lane, so
            // the page-table read it consumes has had the iteration since
            // `resolve` to land.
            constexpr bool kLaneChunk = BDX % kCC == 0 && (kSub * kCC) % BDX == 0
                                        && 2 * kSub == BDX;
            if constexpr (kLaneChunk) {
                const long long row_slot =
                    p.ok ? (long long)tq_slot_offset(p.pidx, page_stride, p.entry, token_stride)
                         : -1ll;
                constexpr int kCH =
                    Loader::template async_chunk<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
                constexpr int kRS = BDX / kCC;  // rows a copy instruction covers
                const int ci = tx % kCC;
                const int r0 = tx / kCC;
                uint8_t* dst = st + r0 * kRowB
                             + Loader::template async_copy_dst<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(ci);
                const int src = Loader::template async_copy_src<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                    ci, kv_head_idx, lt);
                #pragma unroll
                for (int j = 0; j < kSub / kRS; ++j) {
                    const long long slot = __shfl_sync(0xffffffffu, row_slot, r0 + j * kRS);
                    if (slot >= 0)
                        cp_async_bytes<kCH>(dst + j * kRS * kRowB, cache + slot + src);
                }
                const int nr = tx >> 1, ni = kCC + (tx & 1);
                const long long slot = __shfl_sync(0xffffffffu, row_slot, nr);
                const int entry = __shfl_sync(0xffffffffu, p.entry, nr);
                if (slot >= 0)
                    cp_async4(st + nr * kRowB
                                  + Loader::template async_copy_dst<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(ni),
                              cache + slot
                                  + (Loader::template async_copy_src<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                                         ni, kv_head_idx, lt)
                                     - entry * lt.norm_pull));
            } else if constexpr (kN > 9 * BDX) {
                // Past 9 copies a lane, a full unroll keeps every copy's row,
                // slot and address live at once: vec 8 at K7V6 (14 copies)
                // hit 255 registers and spilled. Unrolled four at a time it
                // holds 235-238 with no spill. Same copies into the same SMEM
                // bytes either way.
                #pragma unroll 4
                for (int j = 0; j < kN; j += BDX) {
                    const int c = j + tx;
                    const bool code = c < kSub * kCC;
                    const int row = code ? c / kCC : ((c - kSub * kCC) >> 1) & (kSub - 1);
                    const int i = code ? c % kCC : kCC + (c & 1);
                    const int pidx = __shfl_sync(0xffffffffu, p.pidx, row);
                    const int entry = __shfl_sync(0xffffffffu, p.entry, row);
                    const bool ok = __shfl_sync(0xffffffffu, p.ok, row);
                    if (ok && c < kN)
                        Loader::template issue_async_copy<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                            st + row * kRowB,
                            cache + tq_slot_offset(pidx, page_stride, entry, token_stride),
                            entry, kv_head_idx, i, lt);
                }
            } else {
                #pragma unroll
                for (int j = 0; j < kN; j += BDX) {
                    const int c = j + tx;
                    const bool code = c < kSub * kCC;
                    const int row = code ? c / kCC : ((c - kSub * kCC) >> 1) & (kSub - 1);
                    const int i = code ? c % kCC : kCC + (c & 1);
                    const int pidx = __shfl_sync(0xffffffffu, p.pidx, row);
                    const int entry = __shfl_sync(0xffffffffu, p.entry, row);
                    const bool ok = __shfl_sync(0xffffffffu, p.ok, row);
                    if (ok && c < kN)
                        Loader::template issue_async_copy<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                            st + row * kRowB,
                            cache + tq_slot_offset(pidx, page_stride, entry, token_stride),
                            entry, kv_head_idx, i, lt);
                }
            }
        } else {
            (void)p; (void)stage_i;
        }
    };
    // Bypass: one side's rows of the sub-tile at t0 into ring stage `slot`,
    // 16 bytes per lane per copy; rows of the logical head beyond its bytes
    // and rows outside the walk zero-filled. Lane r < kSub resolves token
    // t0 + r's slot and the lanes copying its row read it.
    auto issue_side = [&](int t0, bool is_v, int slot_i) {
      if constexpr (kBypass) {
        constexpr int kCh = tq_mma_bypass_chunk();
        constexpr int kCpr = D * 2 / kCh;
        constexpr int kLogicalB = LOGICAL_HEAD_DIM * 2;
        static_assert((kSub * kCpr) % BDX == 0, "a warp copies whole sub-tiles");
        static_assert(kLogicalB % kCh == 0, "the logical row is whole chunks");
        const int tr = t0 + (tx & (kSub - 1));
        long long slot = 0;
        if (tr >= walk_lo && tr < walk_hi) {
            int pidx, entry;
            tq_compute_page_entry(tr, p_start, page_size, page_indices, pidx, entry);
            slot = (long long)tq_slot_offset(pidx, page_stride, entry, token_stride);
        }
        const int base = is_v ? lt.v_off + kv_head_idx * lt.v_dim_bytes
                              : lt.k_off + kv_head_idx * lt.k_dim_bytes;
        MT* st = reinterpret_cast<MT*>(ring + slot_i * kStageBytes);
        #pragma unroll 4
        for (int j = 0; j < kSub * kCpr / BDX; ++j) {
            const int idx = j * BDX + tx;
            const int r = idx / kCpr;
            const int ch = idx % kCpr;
            const long long sl = __shfl_sync(kFull, slot, r);
            const int t = t0 + r;
            const bool in = t >= walk_lo && t < walk_hi;
            // A chunk past the logical row (the physical tile's pad) lands
            // as zeros: the logical row is whole chunks.
            const int nb = ch * kCh < kLogicalB ? kCh : 0;
            cp_async_zfill<kCh>(st + r * kStride + ch * (kCh / 2),
                                in ? cache + sl + base + ch * kCh : cache, in ? nb : 0);
        }
      } else {
        (void)t0; (void)is_v; (void)slot_i;
      }
    };
    // One side of a landed sub-tile, as the tile the mma reads. Codec: the
    // side decoded into the staging rows, rows outside [walk_lo, walk_hi)
    // zeroed so a masked token adds 0 * finite. Bypass: the stage's own rows.
    auto stage = [&](auto side, int t0, int stage_i) -> const MT* {
        constexpr bool kIsV = decltype(side)::value;
        const uint8_t* st = ring + stage_i * kStageBytes;
        if constexpr (kBypass) {
            (void)t0;
            return reinterpret_cast<const MT*>(st);
        } else {
            constexpr int kRowB =
                Loader::template async_row_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
            #pragma unroll
            for (int r = 0; r < kSub; ++r) {
                const int t = t0 + r;
                MT* row = kv_sub + r * kStride;
                if (t >= walk_lo && t < walk_hi)
                    Loader::template store_side_from_async_row<kIsV, K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                        row, tx, st + r * kRowB, kv_head_idx, codec_smem, lt);
                else
                    tq_zero_smem_slice<VEC_SIZE>(row, tx);
            }
            return kv_sub;
        }
    };
    // ── Direct walk (tq_decode_mma_direct): a landed sub-tile's fragments
    // straight from its ring stage. Each code byte is one dim pair, decoded
    // exactly as the staging store does (centroid pair times the token's
    // norm in fp32, rounded to fp16). Rows outside the walk hold no landed
    // bytes and enter as zeros, as the staging tile's zeroed rows do.
    auto direct_sub = [&](int t0, int stage_i, unsigned live) {
        if constexpr (kDirect) {
            constexpr int kRowB =
                Loader::template async_row_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
            constexpr int kKB = Loader::template async_code_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(false);
            constexpr int kVB = Loader::template async_code_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(true);
            constexpr int kNKCent = tq_cent_smem_floats<K_BIT_WIDTH, (VQ_MODE_K != 0)>();
            constexpr int KBW = K_BIT_WIDTH, VBW = V_BIT_WIDTH;
            using Rows = TqDirectRows<D, LOGICAL_HEAD_DIM, KBW, VBW, VQ_MODE_K != 0,
                                      VQ_MODE_V != 0, kKB, kVB, kRowB,
                                      Loader::template exact_head<VEC_SIZE>()>;
            const Rows rw{codec_smem, codec_smem + kNKCent, (kv_head_idx & 1) * 16, g, qd};
            auto in_walk = [&](int r) { return t0 + r >= walk_lo && t0 + r < walk_hi; };
            const uint8_t* st = ring + stage_i * kStageBytes;
            // A row outside the walk is not masked here: its bytes (stale or
            // never landed, so possibly a NaN norm) reach only that token's
            // own scores, which the softmax drops by select (off `live`).
            const uint8_t* ka = st + g * kRowB;
            const uint8_t* kb = st + (g + 8) * kRowB;
            const float na = rw.norm(ka, 0), nbm = rw.norm(kb, 0);
            auto af = [&](int j, uint32_t (&a)[4][2]) { rw.k_frag(ka, kb, na, nbm, j, a); };
            PFrags pf;
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) {
                float sum[4], err[4], sc[4];
                score_tree_a<D, kQTerms, MT>(
                    af, [&](int i) { return s_qf[gr][i * 32 + tx]; }, sum, err);
                scores_finish(sum, err, &s_s[w][0][0], q_unscale[gr], sc);
                pf.f[gr] = finish_scores(gr, sc, live, t0);
            }
            typename Rows::V vr;
            rw.v_load(st, vr);
            const uint32_t m01 = (in_walk(2 * qd) ? 0x0000FFFFu : 0u)
                               | (in_walk(2 * qd + 1) ? 0xFFFF0000u : 0u);
            const uint32_t m23 = (in_walk(2 * qd + 8) ? 0x0000FFFFu : 0u)
                               | (in_walk(2 * qd + 9) ? 0xFFFF0000u : 0u);
            auto vf = [&](int mb, uint32_t (&r)[4]) { rw.v_frag(vr, mb, m01, m23, r); };
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) accumulate_pv_a<D, MT>(vf, pf.f[gr], o[gr]);
        } else {
            (void)t0; (void)stage_i; (void)live;
        }
    };


    // ── Exact arm (tq_decode_mma_exact, _turbo_attn_decode_mma_exact.cuh):
    // codebook entries without the norm, the norms as per-token factors.
    constexpr bool kVqK = VQ_MODE_K != 0, kVqV = VQ_MODE_V != 0;
    using Term0 = std::integral_constant<int, 0>;
    using Term1 = std::integral_constant<int, 1>;
    using Term2 = std::integral_constant<int, 2>;
    __half* xt = reinterpret_cast<__half*>(kv_sub);  // the exact arm's tile
    // A scalar side's table scale, read once the prologue has staged the
    // tables (after prep).
    float k_tsc = 1.0f, v_tsc = 1.0f;
    // Whether a scalar side's table is fp16-exact once scaled
    // (exact_table_one_term): its hi term alone is then the entry, and the
    // mid and lo passes, which would add exact zeros, are skipped. Uniform
    // over the CTA (every warp reads the same table).
    bool k_one = false, v_one = false;
    // The exact direct walk's lo terms of its scalar sides, K's then V's (the
    // hi and mid terms take the fp32 table's own words: exact_term_store).
    constexpr bool kTermTables = tq_decode_mma_term_tables<Loader>();
    constexpr int kLoK = kVqK || !kLoTermK ? 0 : N_K_CENT;
    constexpr int kLoN = kLoK + (kVqV || !kLoTermV ? 0 : N_V_CENT);
    __shared__ uint16_t s_lo[kTermTables && kLoN > 0 ? kLoN : 1];
    // Per side and warp: the largest |entry| of its share of a scalar table,
    // and whether that share is fp16-exact once scaled.
    __shared__ float s_tmax[2][kTermTables ? kWarps : 1];
    __shared__ bool s_tone[2][kTermTables ? kWarps : 1];
    // One sub-tile through the exact arm. stage_x(side, term) stages that
    // term of its rows into xt (Term0: hi; a scalar side then Term1: mid and
    // Term2: lo); factor_x(is_v, live, f) gives this lane's four tokens'
    // factors (tokens 2qd + (i & 1) + 8 (i >> 1), 0 off `live`).
    auto exact_sub = [&](unsigned live, int t0, auto&& stage_x, auto&& factor_x) {
        stage_x(KSide{}, Term0{});
        __syncwarp();
        float sum[kGroups][4], err[kGroups][4];
        #pragma unroll
        for (int gr = 0; gr < kGroups; ++gr)
            score_tree<D, kQTerms>(xt, kStride, s_qf[gr], sum[gr], err[gr]);
        if constexpr (!kVqK) if (!k_one) {
            // The mid and lo terms' dots join as the wide body's do: mid
            // through one more error-free add, lo into the error term.
            float s2[kGroups][4], e2[kGroups][4];
            __syncwarp();
            stage_x(KSide{}, Term1{});
            __syncwarp();
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr)
                score_tree<D, kQTerms>(xt, kStride, s_qf[gr], s2[gr], e2[gr]);
            __syncwarp();
            stage_x(KSide{}, Term2{});
            __syncwarp();
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) {
                float s3[4], e3[4];
                score_tree<D, kQTerms>(xt, kStride, s_qf[gr], s3, e3);
                #pragma unroll
                for (int i = 0; i < 4; ++i) {
                    float e;
                    sum[gr][i] = two_sum(sum[gr][i], s2[gr][i], e);
                    err[gr][i] = __fadd_rn(err[gr][i],
                                           __fadd_rn(e, __fadd_rn(e2[gr][i], __fadd_rn(s3[i], e3[i]))));
                }
            }
        }
        float fk[4], fv[4];
        factor_x(false, live, fk);
        factor_x(true, live, fv);
        const float up = exact_v_normalise(fv);
        PFrag3 pf[kGroups];
        #pragma unroll
        for (int gr = 0; gr < kGroups; ++gr) {
            float sc[4];
            scores_finish(sum[gr], err[gr], &s_s[w][0][0], q_unscale[gr], sc);
            #pragma unroll
            for (int i = 0; i < 4; ++i) sc[i] *= fk[i];
            mod_scores(gr, sc, t0);
            if constexpr (EMIT_AGING_SCORES) {
                const int h = gr * kHeads + g;
                #pragma unroll
                for (int i = 0; i < 4; ++i) {
                    const int r = 2 * qd + (i & 1) + (i >> 1) * 8;
                    const int rel = t0 + r - aging_window_start;
                    if (h < BDY && ((live >> r) & 1u) && rel >= 0 && rel < w_track)
                        aging_out[aging_row_off + h * w_track + rel] = sc[i];
                }
            }
            pf[gr] = softmax_tile3<__half>(sc, live, m_run[gr], d_run[gr], fv);
        }
        __syncwarp();
        stage_x(VSide{}, Term0{});
        __syncwarp();
        #pragma unroll
        for (int gr = 0; gr < kGroups; ++gr)
            accumulate_pv3<D, __half, false>(xt, xt, kStride, pf[gr], up, true, o[gr]);
        if constexpr (!kVqV) if (!v_one) {
            __syncwarp();
            stage_x(VSide{}, Term1{});
            __syncwarp();
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr)
                exact_accumulate_mid<D>(xt, kStride, pf[gr], up, o[gr]);
            __syncwarp();
            stage_x(VSide{}, Term2{});
            __syncwarp();
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr)
                accumulate_pv3<D, __half, false>(xt, xt, kStride, pf[gr], up, false, o[gr]);
        }
    };
    constexpr int kKCodeB = kBypass ? 0
        : TkvDecodeLoader::async_code_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(false);
    constexpr int kVCodeB = kBypass ? 0
        : TkvDecodeLoader::async_code_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(true);
    constexpr int kXRowB = kBypass ? 0
        : TkvDecodeLoader::async_row_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
    // A landed sub-tile's rows through the exact arm: entries from the codes
    // the ring holds, factors from its norm words.
    auto stage_exact = [&](auto side, auto term, int t0, const uint8_t* st) {
        constexpr bool kIsV = decltype(side)::value;
        constexpr int kTerm = decltype(term)::value;
        constexpr int BW = kIsV ? V_BIT_WIDTH : K_BIT_WIDTH;
        constexpr bool VQ = kIsV ? kVqV : kVqK;
        const float* cent = codec_smem + (kIsV ? N_K_CENT : 0);
        const float tsc = kIsV ? v_tsc : k_tsc;
        #pragma unroll
        for (int r = 0; r < kSub; ++r) {
            const int t = t0 + r;
            const bool in = t >= walk_lo && t < walk_hi;
            exact_codec_row<BW, VQ, kTerm, VEC_SIZE>(
                xt + r * kStride + tx * VEC_SIZE,
                in ? st + r * kXRowB + (kIsV ? kKCodeB : 0) : nullptr, tx * VEC_SIZE, cent, tsc);
        }
    };
    auto walk_factors = [&](const uint8_t* st, bool is_v, unsigned live, float (&f)[4]) {
        const float inv = is_v ? 1.0f / v_tsc : 1.0f / k_tsc;
        #pragma unroll
        for (int i = 0; i < 4; ++i) {
            const int r = 2 * qd + (i & 1) + 8 * (i >> 1);
            float x = 0.0f;
            if ((live >> r) & 1u) {
                const uint32_t word = *reinterpret_cast<const uint32_t*>(
                    st + r * kXRowB + kKCodeB + kVCodeB + (is_v ? 4 : 0));
                const uint16_t nb = (uint16_t)(word >> ((kv_head_idx & 1) * 16));
                x = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&nb)) * inv;
            }
            f[i] = x;
        }
    };
    // ── Exact direct walk (kExact && kDirect): the fragments straight from a
    // sub-tile's rows, as the direct walk takes them, but exact: a code
    // row's fragment words ARE its codebook entries (no norm; a scalar side's
    // in up to three terms, whose lower products join the accumulators that
    // carry Q's and P's own lower terms), a ring
    // row's are its s8 values; the norms and ring scales are the per-token
    // factors of the exact arm. kind_of(r): 0 no row (zeros), 1 a ring row
    // (K s8, V s8, then the two scales), 2 a code row (K codes, V codes,
    // then the norm words); row_of(r): its bytes. `mixed` (a bool constant)
    // says ring rows can occur (the zone); the walk's rows are codes or
    // nothing, and it keeps that branch out of its fragment build.
    auto exact_direct_sub = [&](unsigned live, int t0, auto mixed, auto&& kind_of, auto&& row_of) {
        constexpr bool kMixed = decltype(mixed)::value;
        if constexpr (kExact && kDirect) {
            const __half2* ck = reinterpret_cast<const __half2*>(codec_smem);
            const __half2* cv = reinterpret_cast<const __half2*>(codec_smem + N_K_CENT);
            // Two s8 values (the low 16 bits of u16) as an fp16 pair, exactly:
            // v + 128 is the mantissa of fp16 1024 + (v + 128), less 1152.
            auto s8_word = [](uint32_t u16) -> uint32_t {
                const uint32_t bits = __byte_perm(u16 ^ 0x8080u, 0x64646464u, 0x4140);
                const __half2 h = __hsub2(*reinterpret_cast<const __half2*>(&bits),
                                          __float2half2_rn(1152.0f));
                return h2_bits(h);
            };
            // The 4-bit vq2 sides read a byte a pair; any other side goes
            // through its code fields (exact_pair_words).
            constexpr bool kByteK = kVqK && K_BIT_WIDTH == 4;
            constexpr bool kByteV = kVqV && V_BIT_WIDTH == 4;
            auto s8_pair = [&](const uint8_t* at) -> uint32_t {
                return s8_word(*reinterpret_cast<const uint16_t*>(at));
            };
            // K: tokens g and g + 8; chunk c's pair is 4c + qd.
            const uint8_t* ka = row_of(g);
            const uint8_t* kb = row_of(g + 8);
            const int kda = kind_of(g), kdb = kind_of(g + 8);
            const int sh = 8 * qd;
            // Chunk group j of token row `row`: pair 16 j + 4 x + qd of each
            // x. A code row holds it in byte 4 x + qd of its j-th 16 bytes, a
            // ring row as the s8 halfword at 2 (4 x + qd) of its j-th 32.
            auto k_group = [&](const uint8_t* row, int kind, int j, uint32_t (&wd)[4]) {
                // (4-bit vq2 K.)
                const uint4 wc = kind == 2 ? *reinterpret_cast<const uint4*>(row + 16 * j)
                                           : make_uint4(0u, 0u, 0u, 0u);
                const uint32_t xc[4] = {wc.x, wc.y, wc.z, wc.w};
                #pragma unroll
                for (int x = 0; x < 4; ++x) wd[x] = kind == 2 ? h2_bits(ck[(xc[x] >> sh) & 0xFFu]) : 0u;
                if constexpr (kMixed) {
                    if (kind == 1) {
                        const uint4 r0 = *reinterpret_cast<const uint4*>(row + 32 * j);
                        const uint4 r1 = *reinterpret_cast<const uint4*>(row + 32 * j + 16);
                        const uint32_t xr[8] = {r0.x, r0.y, r0.z, r0.w, r1.x, r1.y, r1.z, r1.w};
                        #pragma unroll
                        for (int x = 0; x < 4; ++x)
                            wd[x] = s8_word(((qd >> 1) ? xr[2 * x + 1] : xr[2 * x]) >> (16 * (qd & 1)));
                    }
                }
            };
            // The same of a K of any other width: pair 16 j + 4 x + qd is the
            // 2 BW-bit field at bit 8 BW x + 2 BW qd of the j-th 4 BW code
            // bytes (TqDirectRows::k_frag). A row with no code (`kind` 0)
            // reads stale bytes: finite entries the softmax drops off `live`.
            uint32_t k_low[2][4][2];  // the group's mid and lo words
            auto k_group_terms = [&](const uint8_t* row, int kind, int j, int side,
                                     uint32_t (&wd)[4]) {
                constexpr int BW = K_BIT_WIDTH;
                constexpr int kAl = (4 * BW) % 16 == 0 ? 16 : ((4 * BW) % 8 == 0 ? 8 : 4);
                if (!kMixed || kind != 1) {
                    uint32_t xc[BW];
                    lds_words<BW, kAl>(xc, row + 4 * BW * j);
                    #pragma unroll
                    for (int x = 0; x < 4; ++x) {
                        const int lo = 8 * BW * x;
                        uint32_t t[3];
                        exact_pair_words<BW, kVqK, kLoTermK>(
                            field_at<2 * BW>(xc, lo + 2 * BW * qd, lo, lo + 6 * BW), codec_smem,
                            s_lo, k_one, t);
                        wd[x] = t[0];
                        k_low[0][x][side] = t[1];
                        k_low[1][x][side] = t[2];
                    }
                } else {
                    const uint32_t* at = reinterpret_cast<const uint32_t*>(row + 32 * j);
                    #pragma unroll
                    for (int x = 0; x < 4; ++x) {
                        wd[x] = s8_word(at[2 * x + (qd >> 1)] >> (16 * (qd & 1)));
                        k_low[0][x][side] = k_low[1][x][side] = 0u;
                    }
                }
            };
            auto af = [&](int j, uint32_t (&a)[4][2]) {
                uint32_t wa[4], wb[4];
                if constexpr (kByteK) {
                    k_group(ka, kda, j, wa);
                    k_group(kb, kdb, j, wb);
                } else {
                    k_group_terms(ka, kda, j, 0, wa);
                    k_group_terms(kb, kdb, j, 1, wb);
                }
                #pragma unroll
                for (int x = 0; x < 4; ++x) {
                    a[x][0] = wa[x];
                    a[x][1] = wb[x];
                }
            };
            // The chunk trees first: the factors are not live across them.
            float sum[kGroups][4], err[kGroups][4];
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) {
                auto qf = [&](int i) { return s_qf[gr][i * 32 + tx]; };
                if constexpr (kVqK) {
                    score_tree_a<D, kQTerms, __half>(af, qf, sum[gr], err[gr]);
                } else {
                    // K's mid against Q's hi and mid, K's lo against Q's hi:
                    // the products down to 2^-22 of the leading one.
                    auto low = [&](int j, float (&res)[4]) {
                        if (k_one) return;
                        #pragma unroll
                        for (int h = 0; h < 2; ++h) {
                            const int c = 4 * j + 2 * h;
                            const uint32_t(&m0)[2] = k_low[0][2 * h];
                            const uint32_t(&m1)[2] = k_low[0][2 * h + 1];
                            mma_t<__half>(res, m0[0], m0[1], m1[0], m1[1], qf(c), qf(c + 1));
                            if constexpr (kLoTermK) {
                                const uint32_t(&l0)[2] = k_low[1][2 * h];
                                const uint32_t(&l1)[2] = k_low[1][2 * h + 1];
                                if constexpr (kQTerms == 3)
                                    mma_t<__half>(res, m0[0], m0[1], m1[0], m1[1],
                                                  qf(kChunks + c), qf(kChunks + c + 1));
                                mma_t<__half>(res, l0[0], l0[1], l1[0], l1[1], qf(c), qf(c + 1));
                            }
                        }
                    };
                    score_tree_a<D, kQTerms, __half>(af, qf, sum[gr], err[gr], low);
                }
            }
            // This lane's four tokens' factors (s[]'s layout), 0 off `live`.
            float fk[4], fv[4];
            #pragma unroll
            for (int i = 0; i < 4; ++i) {
                const int r = 2 * qd + (i & 1) + 8 * (i >> 1);
                const int kind = ((live >> r) & 1u) ? kind_of(r) : 0;
                const uint8_t* row = row_of(r);
                fk[i] = fv[i] = 0.0f;
                if (kMixed && kind == 1) {
                    fk[i] = *reinterpret_cast<const float*>(row + 2 * D);
                    fv[i] = *reinterpret_cast<const float*>(row + 2 * D + 4);
                } else if (kind == 2) {
                    const int hs = (kv_head_idx & 1) * 16;
                    const uint32_t wk = *reinterpret_cast<const uint32_t*>(row + kKCodeB + kVCodeB);
                    const uint32_t wv = *reinterpret_cast<const uint32_t*>(row + kKCodeB + kVCodeB + 4);
                    const uint16_t bk = (uint16_t)(wk >> hs), bv = (uint16_t)(wv >> hs);
                    fk[i] = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&bk));
                    fv[i] = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&bv));
                    // A scalar table's scale (a power of two) comes back out.
                    if constexpr (!kVqK) fk[i] *= 1.0f / k_tsc;
                    if constexpr (!kVqV) fv[i] *= 1.0f / v_tsc;
                }
            }
            const float up = exact_v_normalise(fv);
            PFrag3 pf[kGroups];
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) {
                float sc[4];
                scores_finish(sum[gr], err[gr], &s_s[w][0][0], q_unscale[gr], sc);
                #pragma unroll
                for (int i = 0; i < 4; ++i) sc[i] *= fk[i];
                mod_scores(gr, sc, t0);
                if constexpr (EMIT_AGING_SCORES) {
                    const int h = gr * kHeads + g;
                    #pragma unroll
                    for (int i = 0; i < 4; ++i) {
                        const int r = 2 * qd + (i & 1) + (i >> 1) * 8;
                        const int rel = t0 + r - aging_window_start;
                        if (h < BDY && ((live >> r) & 1u) && rel >= 0 && rel < w_track)
                            aging_out[aging_row_off + h * w_track + rel] = sc[i];
                    }
                }
                pf[gr] = softmax_tile3<__half>(sc, live, m_run[gr], d_run[gr], fv);
            }
            // V: tokens 2qd, +1, +8, +9 in the pair layout (pair_dim): this
            // lane's pairs are g kMBlocks + mb over the m blocks mb.
            // A code row's pairs for this lane are the kMBlocks contiguous V
            // code bytes from g kMBlocks: one vector load per token, bytes
            // picked per m block (the direct walk's gather).
            // Any other V's are the same pairs' code fields (v_words).
            using VWords = std::conditional_t<(kMBlocks > 8), uint4,
                                              std::conditional_t<(kMBlocks > 4), uint2, uint32_t>>;
            constexpr int kVW = kByteV ? (int)sizeof(VWords) / 4
                                       : (kMBlocks * 2 * V_BIT_WIDTH + 31) / 32;
            uint32_t vc[4][kVW];
            uint32_t vk = 0u;  // the four tokens' kinds, two bits each
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const int r = 2 * qd + (k & 1) + (k >> 1) * 8;
                const int kind = kind_of(r);
                vk |= (uint32_t)kind << (2 * k);
                if constexpr (kByteV) {
                    VWords wv{};
                    if (kind == 2)
                        wv = *reinterpret_cast<const VWords*>(row_of(r) + kKCodeB + g * kMBlocks);
                    #pragma unroll
                    for (int i = 0; i < kVW; ++i)
                        vc[k][i] = reinterpret_cast<const uint32_t*>(&wv)[i];
                } else {
                    exact_run_words<V_BIT_WIDTH, kMBlocks>(row_of(r) + kKCodeB, g, vc[k]);
                }
            }
            // The four tokens' pairs of m block mb, term by term. A token off
            // `live` weighs 0, so the stale bytes of a row with no code only
            // have to decode to finite entries.
            auto vf_terms = [&](int mb, uint32_t (&r)[3][4]) {
                uint32_t p[4][3];
                #pragma unroll
                for (int k = 0; k < 4; ++k) {
                    if (kMixed && ((vk >> (2 * k)) & 3u) == 1u) {
                        p[k][0] = s8_pair(row_of(2 * qd + (k & 1) + (k >> 1) * 8) + D
                                          + 2 * (g * kMBlocks + mb));
                        p[k][1] = p[k][2] = 0u;
                    } else {
                        const int at = mb * 2 * V_BIT_WIDTH;
                        exact_pair_words<V_BIT_WIDTH, kVqV, kLoTermV>(
                            field_at<2 * V_BIT_WIDTH>(vc[k], at, at, at), codec_smem + N_K_CENT,
                            s_lo + kLoK, v_one, p[k]);
                    }
                }
                #pragma unroll
                for (int n = 0; n < 3; ++n) {
                    r[n][0] = __byte_perm(p[0][n], p[1][n], 0x5410);
                    r[n][1] = __byte_perm(p[0][n], p[1][n], 0x7632);
                    r[n][2] = __byte_perm(p[2][n], p[3][n], 0x5410);
                    r[n][3] = __byte_perm(p[2][n], p[3][n], 0x7632);
                }
            };
            auto vf = [&](int mb, uint32_t (&r)[4]) {
                __half2 p[4];
                #pragma unroll
                for (int k = 0; k < 4; ++k) {
                    const uint32_t kind = (vk >> (2 * k)) & 3u;
                    uint32_t wd = kind == 2u
                        ? h2_bits(cv[(vc[k][mb >> 2] >> (8 * (mb & 3))) & 0xFFu]) : 0u;  // 4-bit vq2
                    if constexpr (kMixed) {
                        if (kind == 1u)
                            wd = s8_pair(row_of(2 * qd + (k & 1) + (k >> 1) * 8) + D
                                         + 2 * (g * kMBlocks + mb));
                    }
                    p[k] = *reinterpret_cast<const __half2*>(&wd);
                }
                r[0] = h2_bits(__lows2half2(p[0], p[1]));
                r[1] = h2_bits(__highs2half2(p[0], p[1]));
                r[2] = h2_bits(__lows2half2(p[2], p[3]));
                r[3] = h2_bits(__highs2half2(p[2], p[3]));
            };
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) {
                if constexpr (kByteV)
                    exact_accumulate_pv3_a<D>(vf, pf[gr], up, o[gr]);
                else
                    exact_accumulate_pv33_a<D>(vf_terms, pf[gr], up, kVqV || v_one, o[gr]);
            }
        } else {
            (void)live; (void)t0; (void)mixed; (void)kind_of; (void)row_of;
        }
    };
#if TQ_RING
    // The exact arm's ring zone goes through cp.async (see the zone pass):
    // one zone sub-tile fills the warp's ring at a row stride that fits a
    // ring row (K and V s8, then both scales) or a code row, two lanes
    // resolving and issuing each row.
    // Row t's source: its ring row (>= 0), -1 with its slot's byte offset
    // (codes), or -2 outside the zone.
    auto zone_resolve = [&](int t, long long& slot, int& entry) -> int {
        if (t < zone_base || t >= zone_top) return -2;
        int pidx;
        tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
        slot = (long long)tq_slot_offset(pidx, page_stride, entry, token_stride);
        int ri = -1;
        if (t >= zone_win) {
            if (!kWindowRing && lt.ring_w < 0 && (page_size & 15) == 0) {
                // Each lane probes its own row's chunk. A broadcast from one lane
                // would wait for the lanes whose rows lie outside the zone, and
                // those have already returned.
                const int base = TkvDecodeLoader::ring_chunk_base(
                    lt, (int64_t)pidx * page_size + (entry & ~15));
                ri = base >= 0 ? (base + (entry & 15)) : -1;
            } else {
                ri = (int)TkvDecodeLoader::ring_entry(lt, (int64_t)pidx * page_size + entry);
            }
        }
        return ri >= 0 ? ri : -1;
    };
    // Every codec arm stages its zone this way when a ring row fits the warp's
    // ring: each row fetched once, for both sides, one round of dependent reads
    // per sub-tile instead of one per row and side.
    constexpr bool kZoneSmem = kZoneAsync && !kBypass;
    __shared__ int s_zkind[kZoneSmem ? kWarps : 1][kSub];
    // A warp's zone sub-tiles are resolved two at a time: lane l resolves row
    // l % kSub of the pair's sub-tile l / kSub, so the second sub-tile's
    // dependent reads (page entry, ring map, ring tag) run under the first's
    // instead of after its compute. A narrow CTA walks several zone sub-tiles
    // per warp (tile 8: up to two, tile 4: up to four), each of which paid that
    // chain on its own. The copies and kinds are the one-at-a-time ones. The
    // pair lives in the zone pass (zpair there), not across the walk.
    static_assert(2 * kSub == BDX, "a zone pair is one row per lane");
    struct ZonePair {
        int t0, ri, entry;
        long long slot;
    };
    auto zone_issue = [&](int t0, ZonePair& zp) {
        if (t0 != zp.t0 && t0 != zp.t0 + kStep) {
            zp.t0 = t0;
            zp.ri = zone_resolve(t0 + (tx >= kSub ? kStep : 0) + (tx & (kSub - 1)), zp.slot,
                                 zp.entry);
        }
        const int r = tx >> 1, part = tx & 1;
        const int src = (t0 == zp.t0 ? 0 : kSub) + r;
        const int ri = __shfl_sync(0xffffffffu, zp.ri, src);
        const long long slot = __shfl_sync(0xffffffffu, zp.slot, src);
        const int zentry = __shfl_sync(0xffffffffu, zp.entry, src);
        uint8_t* dst = ring + r * kZRowB;
        int kind = 0;  // 0: outside the zone, 1: ring row, 2: codes
        if (ri != -2) {
            if (ri >= 0) {
                kind = 1;
                const int64_t rk = (int64_t)ri * num_kv_heads + kv_head_idx;
                const int64_t rv = ((int64_t)lt.ring_entries + ri) * num_kv_heads + kv_head_idx;
                constexpr int kC = D / 16;
                for (int i = part; i < 2 * kC + 2; i += 2) {
                    if (i < kC)
                        cp_async16(dst + i * 16, lt.ring_q + rk * head_dim + i * 16);
                    else if (i < 2 * kC)
                        cp_async16(dst + i * 16, lt.ring_q + rv * head_dim + (i - kC) * 16);
                    else
                        cp_async4(dst + 2 * D + (i - 2 * kC) * 4,
                                  lt.ring_s + (i == 2 * kC ? rk : rv));
                }
            } else {
                kind = 2;
                Loader::template issue_async_row<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                    dst, cache + slot, zentry, kv_head_idx, part, 2, lt);
            }
        }
        if (part == 0) s_zkind[kZoneSmem ? w : 0][r] = kind;
    };
    // The direct walk's zone sub-tile from its landed rows (zone_issue): the
    // fragments the staged zone tile would hand the mma, built in registers,
    // since that tile would alias the rows it is staged from. A ring row's
    // value is its s8 times its scale rounded to fp16, a code row's is the
    // walk's decode, a row outside the zone is +0 in V (its K reaches only
    // its own scores, which the softmax drops by select).
    auto direct_zone_sub = [&](int t0, unsigned live) {
        if constexpr (kDirect && kZoneSmem) {
            constexpr int kKB = Loader::template async_code_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(false);
            constexpr int kVB = Loader::template async_code_bytes<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(true);
            constexpr int kNKCent = tq_cent_smem_floats<K_BIT_WIDTH, (VQ_MODE_K != 0)>();
            auto cent_pair = [&](auto side, uint32_t b) -> float2 {
                constexpr bool kIsV = decltype(side)::value;
                constexpr bool kVq = kIsV ? (VQ_MODE_V != 0) : (VQ_MODE_K != 0);
                const float* cent = kIsV ? codec_smem + kNKCent : codec_smem;
                constexpr int BW = kIsV ? V_BIT_WIDTH : K_BIT_WIDTH;
                if constexpr (kVq)
                    return __half22float2(reinterpret_cast<const __half2*>(cent)[b]);
                else
                    return make_float2(cent[b & ((1u << BW) - 1u)], cent[b >> BW]);
            };
            auto row_of = [&](int r) -> const uint8_t* { return ring + r * kZRowB; };
            auto kind_of = [&](int r) -> int { return s_zkind[w][r]; };
            // Row r's factor for a side: its ring scale, or its code norm.
            auto factor = [&](int r, int side_off) -> float {
                const uint8_t* row = row_of(r);
                if (kind_of(r) == 1)
                    return *reinterpret_cast<const float*>(row + 2 * D + side_off);
                const uint32_t word = *reinterpret_cast<const uint32_t*>(row + kKB + kVB + side_off);
                const uint16_t nb = (uint16_t)(word >> ((kv_head_idx & 1) * 16));
                return __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&nb));
            };
            if constexpr (kWindowRing) {
                // Dims (2p, 2p + 1) of a row as an fp16 pair: the values the staging
                // store would round. A ring row's come from the halfword that holds
                // them, a code row's from its codes.
                // `x` is a word of the row's s8 values with their sign bits flipped,
                // `sel` picks its low or high two. The byte b + 128 under the high
                // byte 0x64 is fp16 1024 + (b + 128), so less 1152 it is b, exactly:
                // one half2 subtract instead of two int-to-float casts.
                auto s8_bits = [](uint32_t x, uint32_t sel, float f) -> uint32_t {
                    const uint32_t bits = __byte_perm(x, 0x64646464u, sel);
                    const float2 v = __half22float2(__hsub2(
                        *reinterpret_cast<const __half2*>(&bits), __float2half2_rn(1152.0f)));
                    return h2_bits(__floats2half2_rn(v.x * f, v.y * f));
                };
                constexpr uint32_t kFlip = 0x80808080u, kSelLo = 0x4140u, kSelHi = 0x4342u;
                auto code_bits = [&](auto side, const uint8_t* row, int p, float f) -> uint32_t {
                    constexpr bool kIsV = decltype(side)::value;
                    const float2 c = cent_pair(
                        side, pair_code<kIsV ? V_BIT_WIDTH : K_BIT_WIDTH>(row + (kIsV ? kKB : 0), p));
                    return h2_bits(__floats2half2_rn(c.x * f, c.y * f));
                };
                // The conversions below are loops on purpose. Only the splits that
                // hold a zone run this, a few SMs a launch, so its first pass is
                // fetched into a cold instruction cache, and a launch lasts as long
                // as that split: a short body run several times costs less than a
                // straight one run once. A pass appends its values to the end of
                // the array and shifts the rest down, so every index is a constant
                // and the arrays stay in registers.
                // A pass asks once whether its row holds codes, so lanes whose rows
                // differ in kind take turns once. A dead row (kind 0) reads as a
                // ring row; no value of it is used.
                // K: rows g and g + 8, half a row a pass. Chunk c holds dims
                // 8c + 2qd, +1: pair 4c + qd, a ring row's halfword at 8c + 2qd.
                constexpr int kH = kChunks / 2;
                uint32_t kw[2][kChunks] = {};
                #pragma unroll 1
                for (int pass = 0; pass < 4; ++pass) {
                    #pragma unroll
                    for (int c = 0; c < kH; ++c) {
                        kw[0][c] = kw[0][kH + c];
                        kw[0][kH + c] = kw[1][c];
                        kw[1][c] = kw[1][kH + c];
                    }
                    const int r = g + 8 * (pass >> 1), half = pass & 1;
                    const uint8_t* row = row_of(r);
                    const float f = factor(r, 0);
                    if (kind_of(r) == 2) {
                        #pragma unroll
                        for (int c = 0; c < kH; ++c)
                            kw[1][kH + c] = code_bits(KSide{}, row, 4 * (half * kH + c) + qd, f);
                    } else {
                        const uint32_t sel = (qd & 1) ? kSelHi : kSelLo;
                        #pragma unroll
                        for (int j = 0; j < kH / 2; ++j) {
                            const uint4 u = reinterpret_cast<const uint4*>(row)[half * (kH / 2) + j];
                            kw[1][kH + 2 * j] = s8_bits(((qd >> 1) ? u.y : u.x) ^ kFlip, sel, f);
                            kw[1][kH + 2 * j + 1] = s8_bits(((qd >> 1) ? u.w : u.z) ^ kFlip, sel, f);
                        }
                    }
                }
                auto af = [&](int j, uint32_t (&a)[4][2]) {
                    #pragma unroll
                    for (int x = 0; x < 4; ++x) {
                        a[x][0] = kw[0][4 * j + x];
                        a[x][1] = kw[1][4 * j + x];
                    }
                };
                PFrags pf;
                #pragma unroll
                for (int gr = 0; gr < kGroups; ++gr) {
                    float sum[4], err[4], sc[4];
                    score_tree_a<D, kQTerms, MT>(
                        af, [&](int i) { return s_qf[gr][i * 32 + tx]; }, sum, err);
                    scores_finish(sum, err, &s_s[w][0][0], q_unscale[gr], sc);
                    pf.f[gr] = finish_scores(gr, sc, live, t0);
                }
                // V: this lane's four P tokens, a row a pass. V rows g, g + 8 of m
                // block mb are the dims of pair g kMBlocks + mb, so a row's kMBlocks
                // pairs are adjacent.
                uint32_t vb[4][kMBlocks] = {};
                uint32_t vlive = 0;
                #pragma unroll 1
                for (int k = 0; k < 4; ++k) {
                    #pragma unroll
                    for (int mb = 0; mb < kMBlocks; ++mb) {
                        vb[0][mb] = vb[1][mb];
                        vb[1][mb] = vb[2][mb];
                        vb[2][mb] = vb[3][mb];
                    }
                    const int r = 2 * qd + (k & 1) + (k >> 1) * 8;
                    const uint8_t* row = row_of(r);
                    const float f = factor(r, 4);
                    const int kind = kind_of(r);
                    vlive |= (kind ? 1u : 0u) << k;
                    if (kind == 2) {
                        #pragma unroll
                        for (int mb = 0; mb < kMBlocks; ++mb)
                            vb[3][mb] = code_bits(VSide{}, row, g * kMBlocks + mb, f);
                    } else {
                        const uint32_t* at = reinterpret_cast<const uint32_t*>(row + D + 2 * g * kMBlocks);
                        if constexpr (kMBlocks % 8 == 0) {
                            #pragma unroll
                            for (int i = 0; i < kMBlocks / 8; ++i) {
                                const uint4 u = reinterpret_cast<const uint4*>(at)[i];
                                const uint32_t uw[4] = {u.x, u.y, u.z, u.w};
                                #pragma unroll
                                for (int m = 0; m < 8; ++m)
                                    vb[3][8 * i + m] = s8_bits(uw[m >> 1] ^ kFlip,
                                                               (m & 1) ? kSelHi : kSelLo, f);
                            }
                        } else {
                            const uint16_t* h = reinterpret_cast<const uint16_t*>(at);
                            #pragma unroll
                            for (int mb = 0; mb < kMBlocks; ++mb)
                                vb[3][mb] = s8_bits(h[mb] ^ kFlip, kSelLo, f);
                        }
                    }
                }
                const uint32_t m01 = ((vlive & 1u) ? 0x0000FFFFu : 0u) | ((vlive & 2u) ? 0xFFFF0000u : 0u);
                const uint32_t m23 = ((vlive & 4u) ? 0x0000FFFFu : 0u) | ((vlive & 8u) ? 0xFFFF0000u : 0u);
                auto vf = [&](int mb, uint32_t (&r)[4]) {
                    r[0] = __byte_perm(vb[0][mb], vb[1][mb], 0x5410) & m01;
                    r[1] = __byte_perm(vb[0][mb], vb[1][mb], 0x7632) & m01;
                    r[2] = __byte_perm(vb[2][mb], vb[3][mb], 0x5410) & m23;
                    r[3] = __byte_perm(vb[2][mb], vb[3][mb], 0x7632) & m23;
                };
                #pragma unroll
                for (int gr = 0; gr < kGroups; ++gr) accumulate_pv_a<D, MT>(vf, pf.f[gr], o[gr]);
            } else {
                // Dims (2p, 2p + 1) of a row as an fp16 pair: the values the staging
                // store would round. A ring row's come from the halfword that holds
                // them, a code row's from its codes.
                auto s8_bits = [](uint32_t u16, float f) -> uint32_t {
                    return h2_bits(__floats2half2_rn((float)(int8_t)(u16 & 0xFFu) * f,
                                                     (float)(int8_t)((u16 >> 8) & 0xFFu) * f));
                };
                auto code_bits = [&](auto side, const uint8_t* row, int p, float f) -> uint32_t {
                    constexpr bool kIsV = decltype(side)::value;
                    const float2 c = cent_pair(
                        side, pair_code<kIsV ? V_BIT_WIDTH : K_BIT_WIDTH>(row + (kIsV ? kKB : 0), p));
                    return h2_bits(__floats2half2_rn(c.x * f, c.y * f));
                };
                // Whether a row holds codes is asked once per row and group of
                // pairs, never per pair: lanes whose rows differ in kind then take
                // turns once, and a ring row is read in 16-byte words. A dead row
                // (kind 0) reads as a ring row; no value of it is used.
                const int ra = g, rb = g + 8;
                const float fa = factor(ra, 0), fb = factor(rb, 0);
                const bool ca = kind_of(ra) == 2, cb = kind_of(rb) == 2;
                // K chunk c holds dims 8c + 2qd, +1: pair 4c + qd. Group j's four
                // are the halfwords at 2 (4x + qd) of the row's j-th 32 bytes.
                auto k_group = [&](int r, bool codes, float f, int j, uint32_t (&wd)[4]) {
                    const uint8_t* row = row_of(r);
                    if (codes) {
                        #pragma unroll
                        for (int x = 0; x < 4; ++x) wd[x] = code_bits(KSide{}, row, 4 * (4 * j + x) + qd, f);
                    } else {
                        const uint4* at = reinterpret_cast<const uint4*>(row + 32 * j);
                        const uint4 u0 = at[0], u1 = at[1];
                        const uint32_t xr[8] = {u0.x, u0.y, u0.z, u0.w, u1.x, u1.y, u1.z, u1.w};
                        #pragma unroll
                        for (int x = 0; x < 4; ++x)
                            wd[x] = s8_bits(((qd >> 1) ? xr[2 * x + 1] : xr[2 * x]) >> (16 * (qd & 1)), f);
                    }
                };
                auto af = [&](int j, uint32_t (&a)[4][2]) {
                    uint32_t wa[4], wb[4];
                    k_group(ra, ca, fa, j, wa);
                    k_group(rb, cb, fb, j, wb);
                    #pragma unroll
                    for (int x = 0; x < 4; ++x) {
                        a[x][0] = wa[x];
                        a[x][1] = wb[x];
                    }
                };
                // Rolled: only the splits that hold a zone run this, a few SMs a
                // launch, so it is rarely in their instruction cache and its first
                // pass is fetched; a body one chunk group long fetches less.
                PFrags pf;
                #pragma unroll
                for (int gr = 0; gr < kGroups; ++gr) {
                    float sum[4], err[4], sc[4];
                    score_tree_a<D, kQTerms, MT, true>(
                        af, [&](int i) { return s_qf[gr][i * 32 + tx]; }, sum, err);
                    scores_finish(sum, err, &s_s[w][0][0], q_unscale[gr], sc);
                    pf.f[gr] = finish_scores(gr, sc, live, t0);
                }
                int rv[4];
                float fv[4];
                #pragma unroll
                for (int k = 0; k < 4; ++k) {
                    rv[k] = 2 * qd + (k & 1) + (k >> 1) * 8;
                    fv[k] = factor(rv[k], 4);
                }
                const uint32_t m01 = (kind_of(rv[0]) ? 0x0000FFFFu : 0u) | (kind_of(rv[1]) ? 0xFFFF0000u : 0u);
                const uint32_t m23 = (kind_of(rv[2]) ? 0x0000FFFFu : 0u) | (kind_of(rv[3]) ? 0xFFFF0000u : 0u);
                // V rows g, g + 8 of m block mb are the dims of pair g kMBlocks + mb,
                // so a row's kMBlocks pairs are adjacent.
                uint32_t vb[4][kMBlocks];
                #pragma unroll
                for (int k = 0; k < 4; ++k) {
                    const uint8_t* row = row_of(rv[k]);
                    if (kind_of(rv[k]) == 2) {
                        #pragma unroll
                        for (int mb = 0; mb < kMBlocks; ++mb)
                            vb[k][mb] = code_bits(VSide{}, row, g * kMBlocks + mb, fv[k]);
                    } else {
                        const uint32_t* at = reinterpret_cast<const uint32_t*>(row + D + 2 * g * kMBlocks);
                        if constexpr (kMBlocks % 8 == 0) {
                            #pragma unroll
                            for (int i = 0; i < kMBlocks / 8; ++i) {
                                const uint4 u = reinterpret_cast<const uint4*>(at)[i];
                                const uint32_t uw[4] = {u.x, u.y, u.z, u.w};
                                #pragma unroll
                                for (int m = 0; m < 8; ++m)
                                    vb[k][8 * i + m] = s8_bits(uw[m >> 1] >> (16 * (m & 1)), fv[k]);
                            }
                        } else {
                            const uint16_t* h = reinterpret_cast<const uint16_t*>(at);
                            #pragma unroll
                            for (int mb = 0; mb < kMBlocks; ++mb) vb[k][mb] = s8_bits(h[mb], fv[k]);
                        }
                    }
                }
                auto vf = [&](int mb, uint32_t (&r)[4]) {
                    r[0] = __byte_perm(vb[0][mb], vb[1][mb], 0x5410) & m01;
                    r[1] = __byte_perm(vb[0][mb], vb[1][mb], 0x7632) & m01;
                    r[2] = __byte_perm(vb[2][mb], vb[3][mb], 0x5410) & m23;
                    r[3] = __byte_perm(vb[2][mb], vb[3][mb], 0x7632) & m23;
                };
                #pragma unroll
                for (int gr = 0; gr < kGroups; ++gr) accumulate_pv_a<D, MT>(vf, pf.f[gr], o[gr]);
            }
        } else {
            (void)t0; (void)live;
        }
    };
    // Pure-s8 16-token sub-tile for comb_c16_s hits inside the pipelined walk.
    // Reads directly from lt.ring_q / lt.ring_s via __ldg without touching the
    // cp.async ring buffer (keeping kStages - 1 archival stages in flight), and
    // optionally emits per-(chunk, head) LSE into lt.ring_mass for on-device fold.
    auto comb_ring_sub = [&](int rbase, unsigned live, int t0) {
        const bool emit_lse = (lt.ring_mass != nullptr);
        const int max_qh = emit_lse ? lt.ring_mass[1] : 0;
        const int total_ch = emit_lse ? (lt.ring_mass[2] * lt.ring_mass[0]) : 0;
        const int max_s = emit_lse ? lt.ring_mass[3] : 0;
        float* clse_base = emit_lse
            ? reinterpret_cast<float*>(lt.ring_mass + 4 + 2 * total_ch + max_s)
              + (int64_t)(rbase >> TQ_RING_CHUNK_LOG2) * max_qh
            : nullptr;
        if constexpr (kExact && kDirect) {
            auto s8_word = [](uint32_t u16) -> uint32_t {
                const uint32_t bits = __byte_perm(u16 ^ 0x8080u, 0x64646464u, 0x4140);
                const __half2 h = __hsub2(*reinterpret_cast<const __half2*>(&bits),
                                          __float2half2_rn(1152.0f));
                return h2_bits(h);
            };
            const int8_t* ka = lt.ring_q + ((int64_t)(rbase + g) * num_kv_heads + kv_head_idx) * head_dim;
            const int8_t* kb = lt.ring_q + ((int64_t)(rbase + g + 8) * num_kv_heads + kv_head_idx) * head_dim;
            auto k_group = [&](const int8_t* row, int j, uint32_t (&wd)[4]) {
                const uint4 r0 = __ldg(reinterpret_cast<const uint4*>(row + 32 * j));
                const uint4 r1 = __ldg(reinterpret_cast<const uint4*>(row + 32 * j + 16));
                const uint32_t xr[8] = {r0.x, r0.y, r0.z, r0.w, r1.x, r1.y, r1.z, r1.w};
                #pragma unroll
                for (int x = 0; x < 4; ++x)
                    wd[x] = s8_word(((qd >> 1) ? xr[2 * x + 1] : xr[2 * x]) >> (16 * (qd & 1)));
            };
            auto af = [&](int j, uint32_t (&a)[4][2]) {
                uint32_t wa[4], wb[4];
                k_group(ka, j, wa);
                k_group(kb, j, wb);
                #pragma unroll
                for (int x = 0; x < 4; ++x) { a[x][0] = wa[x]; a[x][1] = wb[x]; }
            };
            float sum[kGroups][4], err[kGroups][4];
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr)
                score_tree_a<D, kQTerms, __half>(
                    af, [&](int i) { return s_qf[gr][i * 32 + tx]; }, sum[gr], err[gr]);
            float fk[4], fv[4];
            #pragma unroll
            for (int i = 0; i < 4; ++i) {
                const int r = 2 * qd + (i & 1) + (i >> 1) * 8;
                const bool ok = (live >> r) & 1u;
                fk[i] = ok ? __ldg(lt.ring_s + (int64_t)(rbase + r) * num_kv_heads + kv_head_idx) : 0.0f;
                fv[i] = ok ? __ldg(lt.ring_s + ((int64_t)lt.ring_entries + rbase + r) * num_kv_heads + kv_head_idx) : 0.0f;
            }
            const float up = exact_v_normalise(fv);
            PFrag3 pf[kGroups];
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) {
                float sc[4];
                scores_finish(sum[gr], err[gr], &s_s[w][0][0], q_unscale[gr], sc);
                #pragma unroll
                for (int i = 0; i < 4; ++i) sc[i] *= fk[i];
                mod_scores(gr, sc, t0);
                float* clse_ptr = nullptr;
                if (emit_lse) {
                    const int h_local = gr * kHeads + g;
                    const int head_idx = kv_head_idx * BDY + h_local;
                    if (h_local < BDY && head_idx < max_qh) clse_ptr = clse_base + head_idx;
                }
                pf[gr] = softmax_tile3<__half>(sc, live, m_run[gr], d_run[gr], fv, emit_lse, clse_ptr);
            }
            const int8_t* vp[4];
            unsigned vlive = 0u;
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const int r = 2 * qd + (k & 1) + (k >> 1) * 8;
                vp[k] = lt.ring_q + (((int64_t)lt.ring_entries + rbase + r) * num_kv_heads + kv_head_idx) * head_dim;
                if ((live >> r) & 1u) vlive |= (1u << k);
            }
            auto vf = [&](int mb, uint32_t (&r)[4]) {
                __half2 p[4];
                #pragma unroll
                for (int k = 0; k < 4; ++k) {
                    uint32_t wd = 0u;
                    if ((vlive >> k) & 1u) {
                        const uint16_t u = __ldg(reinterpret_cast<const uint16_t*>(
                            vp[k] + 2 * (g * kMBlocks + mb)));
                        wd = s8_word(u);
                    }
                    p[k] = *reinterpret_cast<const __half2*>(&wd);
                }
                r[0] = h2_bits(__lows2half2(p[0], p[1]));
                r[1] = h2_bits(__highs2half2(p[0], p[1]));
                r[2] = h2_bits(__lows2half2(p[2], p[3]));
                r[3] = h2_bits(__highs2half2(p[2], p[3]));
            };
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) exact_accumulate_pv3_a<D>(vf, pf[gr], up, o[gr]);
        } else if constexpr (kDirect) {
            auto s8_bits = [](uint32_t u16, float f) -> uint32_t {
                return h2_bits(__floats2half2_rn((float)(int8_t)(u16 & 0xFFu) * f,
                                                 (float)(int8_t)((u16 >> 8) & 0xFFu) * f));
            };
            const int64_t rka = (int64_t)(rbase + g) * num_kv_heads + kv_head_idx;
            const int64_t rkb = (int64_t)(rbase + g + 8) * num_kv_heads + kv_head_idx;
            const int8_t* ka = lt.ring_q + rka * head_dim;
            const int8_t* kb = lt.ring_q + rkb * head_dim;
            const float fa = __ldg(lt.ring_s + rka);
            const float fb = __ldg(lt.ring_s + rkb);
            auto k_group = [&](const int8_t* row, float f, int j, uint32_t (&wd)[4]) {
                const uint4 u0 = __ldg(reinterpret_cast<const uint4*>(row + 32 * j));
                const uint4 u1 = __ldg(reinterpret_cast<const uint4*>(row + 32 * j + 16));
                const uint32_t xr[8] = {u0.x, u0.y, u0.z, u0.w, u1.x, u1.y, u1.z, u1.w};
                #pragma unroll
                for (int x = 0; x < 4; ++x)
                    wd[x] = s8_bits(((qd >> 1) ? xr[2 * x + 1] : xr[2 * x]) >> (16 * (qd & 1)), f);
            };
            auto af = [&](int j, uint32_t (&a)[4][2]) {
                uint32_t wa[4], wb[4];
                k_group(ka, fa, j, wa);
                k_group(kb, fb, j, wb);
                #pragma unroll
                for (int x = 0; x < 4; ++x) { a[x][0] = wa[x]; a[x][1] = wb[x]; }
            };
            PFrags pf;
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) {
                float sum[4], err[4], sc[4];
                score_tree_a<D, kQTerms, MT, true>(
                    af, [&](int i) { return s_qf[gr][i * 32 + tx]; }, sum, err);
                scores_finish(sum, err, &s_s[w][0][0], q_unscale[gr], sc);
                pf.f[gr] = finish_scores(gr, sc, live, t0, emit_lse, clse_base, max_qh);
            }
            int rv[4];
            float fv[4];
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                rv[k] = 2 * qd + (k & 1) + (k >> 1) * 8;
                fv[k] = __ldg(lt.ring_s + ((int64_t)lt.ring_entries + rbase + rv[k]) * num_kv_heads + kv_head_idx);
            }
            const uint32_t m01 = (((live >> rv[0]) & 1u) ? 0x0000FFFFu : 0u)
                               | (((live >> rv[1]) & 1u) ? 0xFFFF0000u : 0u);
            const uint32_t m23 = (((live >> rv[2]) & 1u) ? 0x0000FFFFu : 0u)
                               | (((live >> rv[3]) & 1u) ? 0xFFFF0000u : 0u);
            uint32_t vb[4][kMBlocks];
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                const int8_t* vrow = lt.ring_q
                    + (((int64_t)lt.ring_entries + rbase + rv[k]) * num_kv_heads + kv_head_idx) * head_dim
                    + 2 * g * kMBlocks;
                if constexpr (kMBlocks % 8 == 0) {
                    #pragma unroll
                    for (int i = 0; i < kMBlocks / 8; ++i) {
                        const uint4 u = __ldg(reinterpret_cast<const uint4*>(vrow) + i);
                        const uint32_t uw[4] = {u.x, u.y, u.z, u.w};
                        #pragma unroll
                        for (int m = 0; m < 8; ++m)
                            vb[k][8 * i + m] = s8_bits(uw[m >> 1] >> (16 * (m & 1)), fv[k]);
                    }
                } else {
                    const uint16_t* h = reinterpret_cast<const uint16_t*>(vrow);
                    #pragma unroll
                    for (int mb = 0; mb < kMBlocks; ++mb) vb[k][mb] = s8_bits(__ldg(h + mb), fv[k]);
                }
            }
            auto vf = [&](int mb, uint32_t (&r)[4]) {
                r[0] = __byte_perm(vb[0][mb], vb[1][mb], 0x5410) & m01;
                r[1] = __byte_perm(vb[0][mb], vb[1][mb], 0x7632) & m01;
                r[2] = __byte_perm(vb[2][mb], vb[3][mb], 0x5410) & m23;
                r[3] = __byte_perm(vb[2][mb], vb[3][mb], 0x7632) & m23;
            };
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) accumulate_pv_a<D, MT>(vf, pf.f[gr], o[gr]);
        } else if constexpr (kExact) {
            #pragma unroll 1
            for (int r = 0; r < kSub; ++r) {
                __half* row = xt + r * kStride + tx * VEC_SIZE;
                if ((live >> r) & 1u) {
                    typename TkvDecodeLoader::template RingRaw<VEC_SIZE> rr;
                    TkvDecodeLoader::fetch_ring_raw<VEC_SIZE>(
                        rr, lt, rbase + r, kv_head_idx, num_kv_heads, head_dim, tx);
                    exact_ring_row<0, VEC_SIZE>(row, rr.k);
                } else {
                    exact_codec_row<K_BIT_WIDTH, kVqK, 0, VEC_SIZE>(row, nullptr, 0, codec_smem, k_tsc);
                }
            }
            __syncwarp();
            float sum[kGroups][4], err[kGroups][4];
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr)
                score_tree<D, kQTerms>(xt, kStride, s_qf[gr], sum[gr], err[gr]);
            float fk[4], fv[4];
            #pragma unroll
            for (int i = 0; i < 4; ++i) {
                const int r = 2 * qd + (i & 1) + 8 * (i >> 1);
                const bool ok = (live >> r) & 1u;
                fk[i] = ok ? __ldg(lt.ring_s + (int64_t)(rbase + r) * num_kv_heads + kv_head_idx) : 0.0f;
                fv[i] = ok ? __ldg(lt.ring_s + ((int64_t)lt.ring_entries + rbase + r) * num_kv_heads + kv_head_idx) : 0.0f;
            }
            const float up = exact_v_normalise(fv);
            PFrag3 pf[kGroups];
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) {
                float sc[4];
                scores_finish(sum[gr], err[gr], &s_s[w][0][0], q_unscale[gr], sc);
                #pragma unroll
                for (int i = 0; i < 4; ++i) sc[i] *= fk[i];
                mod_scores(gr, sc, t0);
                float* clse_ptr = nullptr;
                if (emit_lse) {
                    const int h_local = gr * kHeads + g;
                    const int head_idx = kv_head_idx * BDY + h_local;
                    if (h_local < BDY && head_idx < max_qh) clse_ptr = clse_base + head_idx;
                }
                pf[gr] = softmax_tile3<__half>(sc, live, m_run[gr], d_run[gr], fv, emit_lse, clse_ptr);
            }
            __syncwarp();
            #pragma unroll 1
            for (int r = 0; r < kSub; ++r) {
                __half* row = xt + r * kStride + tx * VEC_SIZE;
                if ((live >> r) & 1u) {
                    typename TkvDecodeLoader::template RingRaw<VEC_SIZE> rr;
                    TkvDecodeLoader::fetch_ring_raw<VEC_SIZE>(
                        rr, lt, rbase + r, kv_head_idx, num_kv_heads, head_dim, tx);
                    exact_ring_row<0, VEC_SIZE>(row, rr.v);
                } else {
                    exact_codec_row<V_BIT_WIDTH, kVqV, 0, VEC_SIZE>(row, nullptr, 0, codec_smem + N_K_CENT, v_tsc);
                }
            }
            __syncwarp();
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr)
                accumulate_pv3<D, __half, false>(xt, xt, kStride, pf[gr], up, true, o[gr]);
        } else {
            #pragma unroll 1
            for (int r = 0; r < kSub; ++r) {
                MT* row = kv_sub + r * kStride;
                if ((live >> r) & 1u) {
                    typename TkvDecodeLoader::template RingRaw<VEC_SIZE> rr;
                    TkvDecodeLoader::fetch_ring_raw<VEC_SIZE>(
                        rr, lt, rbase + r, kv_head_idx, num_kv_heads, head_dim, tx);
                    TkvDecodeLoader::store_ring_side_from_raw<false, VEC_SIZE>(row, tx, rr);
                } else {
                    tq_zero_smem_slice<VEC_SIZE>(row, tx);
                }
            }
            __syncwarp();
            const PFrags pf = scores_sub(kv_sub, live, t0, emit_lse, clse_base, max_qh);
            __syncwarp();
            #pragma unroll 1
            for (int r = 0; r < kSub; ++r) {
                MT* row = kv_sub + r * kStride;
                if ((live >> r) & 1u) {
                    typename TkvDecodeLoader::template RingRaw<VEC_SIZE> rr;
                    TkvDecodeLoader::fetch_ring_raw<VEC_SIZE>(
                        rr, lt, rbase + r, kv_head_idx, num_kv_heads, head_dim, tx);
                    TkvDecodeLoader::store_ring_side_from_raw<true, VEC_SIZE>(row, tx, rr);
                } else {
                    tq_zero_smem_slice<VEC_SIZE>(row, tx);
                }
            }
            __syncwarp();
            accumulate_sub(kv_sub, pf);
        }
    };
#endif
    TqMmaZone zone;
#if TQ_RING
    // A warp with no codec sub-tile in this split (a zone-only split, as the
    // last split of a short context is) issues its first live zone sub-tile
    // here, ahead of the prologue: its dependent reads and copies then run
    // under the Q build and the codec tables' staging instead of after the
    // prologue's barrier. The zone pass skips that sub-tile's issue (and
    // resolves the next one afresh: the pair resolved here is not kept, as
    // parking it would cost the ring build SMEM or registers).
    int zone_hoisted = -(1 << 30);
#endif
    {
        const int first = first_of(walk_lo);
#if TQ_RING
        if constexpr (kZoneEarly) {
            if (first >= walk_hi) {
                int tz = first_of(zone_base);
                while (tz < zone_top && !live_bits(tz, zone_base, zone_top)) tz += kStep;
                if (tz < zone_top) {
                    ZonePair zp{-(1 << 30), -2, 0, 0};
                    zone_issue(tz, zp);
                    cp_async_commit();
                    zone_hoisted = tz;
                }
            }
        }
#endif
#if TQ_RING
        int stage_rbase[kComb ? kStages : 1];
        if constexpr (kComb) {
            #pragma unroll
            for (int i = 0; i < kStages; ++i) stage_rbase[i] = -1;
        }
#endif
        if constexpr (kBypass) {
            // K_0, V_0 land under the prologue; K_1 follows it, into the
            // stage the prologue's Q rows use.
            if (first < walk_hi) issue_side(first, false, 0);
            cp_async_commit();
            if (first < walk_hi) issue_side(first, true, 1);
            cp_async_commit();
        } else {
            // An exact head's copies stop at its stored codes; the rest of each
            // ring row is zeroed once and stays so (zero_async_row_tails).
            Loader::template zero_async_row_tails<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                ring, kRing * kSub, tx, BDX);
            if constexpr (Loader::template exact_head<VEC_SIZE>()) __syncwarp();
            #pragma unroll
            for (int i = 0; i < kStages - 1; ++i) {
                if (first + i * kStep < walk_hi) {
                    const PageRef pr = resolve(first + i * kStep);
#if TQ_RING
                    if constexpr (kComb) {
                        const int rb0 = __shfl_sync(0xffffffffu, pr.ring_base, 0);
                        stage_rbase[i] = rb0;
                        if (rb0 < 0) issue_ref(pr, i);
                    } else {
                        issue_ref(pr, i);
                    }
#else
                    issue_ref(pr, i);
#endif
                }
                cp_async_commit();
            }
        }
        // ── Q: each head's row into SMEM, then this lane's B fragments: head
        // g, dims 8c + 2qd, +1 of every chunk c. A direct walk with a 16-bit
        // Q has no room for the rows (see tq_decode_mma_q_lead_bytes), so
        // each lane reads its own dims from global memory: the same
        // elements, widened the same way.
        // This lane's Q pairs came in with the kernel's early loads
        // (TqMmaEarly); the fragments are built from them inside prep, before
        // its barrier publishes them.
        auto build_q_global = [&]() {
            if constexpr (kQGlobal) {
                #pragma unroll
                for (int gr = 0; gr < kGroups; ++gr)
                    q_unscale[gr] = build_q_frags_from<D, 1, MT>(
                        [&](int c) -> float2 { return TqMmaEarly<Loader>::widen(early.q[gr][c]); },
                        [&](int i, uint32_t word) {
                            if (w == 0) s_qf[gr][i * 32 + tx] = word;
                        });
            }
        };
        if constexpr (kTermTables) {
            // Published by the Q rows' first barrier (a 16-bit Q has none).
            if constexpr (!kVqK) s_tmax[0][w] = exact_warp_max(early.tk);
            if constexpr (!kVqV) s_tmax[1][w] = exact_warp_max(early.tv);
            if constexpr (kQGlobal) __syncthreads();
        }
        #pragma unroll 1
        for (int gr = 0; gr < (kQGlobal ? 0 : kGroups); ++gr) {
            constexpr int kQStride = D + 8;
            float* s_q = reinterpret_cast<float*>(kBypass ? smem_raw + 2 * kStageBytes : smem_raw);
            #pragma unroll 1
            for (int hh = w; hh < kHeads; hh += kWarps) {
                const int h = gr * kHeads + hh;
                float qv[VEC_SIZE];
                const TqIoDtype* q_row = q + q_row_off + h * q_stride_h;
                if (h >= BDY) {
                    // The last group pads the mma's N with zero heads; their
                    // scores are 0 and their outputs are never written.
                    #pragma unroll
                    for (int i = 0; i < VEC_SIZE; ++i) qv[i] = 0.0f;
                } else if constexpr (TqMmaEarly<Loader>::kQRows) {
                    early.q_row(gr, (hh - w) / kWarps, qv);
                } else if constexpr (LOGICAL_HEAD_DIM == HEAD_DIM_V || TQ_FUSE_OSCAR_Q) {
                    tq_load_gmem_elem_vec<VEC_SIZE, Q_ROW_VEC_OK>(qv, q_row + tx * VEC_SIZE);
                } else {
                    #pragma unroll
                    for (int i = 0; i < VEC_SIZE; ++i) {
                        const int d = tx * VEC_SIZE + i;
                        qv[i] = d < LOGICAL_HEAD_DIM ? tq_elem2float(q_row[d]) : 0.0f;
                    }
                }
                Loader::template apply_q_scale<VEC_SIZE>(qv, lt);
#if TQ_FUSE_Q_ROT
                // Every lane joins the butterfly's shuffles; a padded head
                // stays zero.
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i)
                    qv[i] *= TqMmaEarly<Loader>::kQRows ? early.ps[i] : q_prescale[tx * VEC_SIZE + i];
                {
                    constexpr int LOG_D = (VEC_SIZE == 2) ? 6 : (VEC_SIZE == 4) ? 7 : 8;
                    tq_q_wht_butterfly<VEC_SIZE, LOG_D>(qv);
                }
                {
                    const float inv_sqrt_d = rsqrtf((float)(VEC_SIZE * 32));
                    #pragma unroll
                    for (int i = 0; i < VEC_SIZE; ++i) qv[i] *= inv_sqrt_d;
                }
#else
                (void)q_prescale;
#endif
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i) s_q[hh * kQStride + tx * VEC_SIZE + i] = qv[i];
            }
            __syncthreads();
            q_unscale[gr] = build_q_frags<D, kQTerms, MT>(s_q + g * kQStride, s_qf[gr], w == 0);
            // The next group's rows, then the walk's staging, reuse s_q's
            // bytes; s_qf[gr] is published.
            __syncthreads();
        }
        if constexpr (kTermTables) {
            // A scalar side's table goes to SMEM as its terms, prep's barrier
            // publishing them with the rest.
            const int tid = w * BDX + tx;
            float* tab = const_cast<float*>(codec_smem);
            if constexpr (!kVqK) {
                k_tsc = exact_scale_of<kWarps>(s_tmax[0]);
                s_tone[0][w] = exact_term_store<kLoTermK>(early.tk, tab, s_lo, N_K_CENT, k_tsc,
                                                          tid, kWarps * BDX);
            }
            if constexpr (!kVqV) {
                v_tsc = exact_scale_of<kWarps>(s_tmax[1]);
                s_tone[1][w] = exact_term_store<kLoTermV>(early.tv, tab + N_K_CENT, s_lo + kLoK,
                                                          N_V_CENT, v_tsc, tid, kWarps * BDX);
            }
        }
        zone = prep(build_q_global);
        if constexpr (kTermTables) {
            k_one = v_one = true;
            #pragma unroll
            for (int ww = 0; ww < kWarps; ++ww) {
                if constexpr (!kVqK) k_one = k_one && s_tone[0][ww];
                if constexpr (!kVqV) v_one = v_one && s_tone[1][ww];
            }
        } else {
            if constexpr (kExact && !kVqK) {
                k_tsc = exact_table_scale(codec_smem, N_K_CENT);
                k_one = exact_table_one_term(codec_smem, N_K_CENT, k_tsc);
            }
            if constexpr (kExact && !kVqV) {
                v_tsc = exact_table_scale(codec_smem + N_K_CENT, N_V_CENT);
                v_one = exact_table_one_term(codec_smem + N_K_CENT, N_V_CENT, v_tsc);
            }
        }
#if TQ_RING
        if constexpr (!kZoneEarly) {
            if (!comb_pipelined) {
                zone_top = zone.lo + zone.n;
                zone_win = zone.win;
                zone_base = (kExact && kZoneAsync && zone.n > 0)
                    ? max(split_start, zone.lo / kSub * kSub) : zone.lo;
                walk_hi = zone_base;
            }
        }
#endif

        if constexpr (kBypass) {
            // Half-stage ring: the sides of sub-tile n are copies 2n (K) and
            // 2n + 1 (V) into stage copy % 3. While n computes, K_{n+1} is in
            // flight; V_{n+1} is issued into K_n's stage once Q.K^T has read
            // it, and K_{n+2} into V_n's once P.V has.
            if (first + kStep < walk_hi) issue_side(first + kStep, false, 2);
            cp_async_commit();
            int n = 0;
            for (int t0 = first; t0 < walk_hi; t0 += kStep, ++n) {
                cp_async_wait<1>();
                __syncwarp();
                const unsigned live = live_bits(t0, walk_lo, walk_hi);
                const int sk = (2 * n) % 3, sv = (2 * n + 1) % 3;
                PFrags pf;
                if (live) pf = scores_sub(stage(KSide{}, t0, sk), live, t0);
                __syncwarp();
                if (t0 + kStep < walk_hi) issue_side(t0 + kStep, true, sk);
                cp_async_commit();
                if (live) accumulate_sub(stage(VSide{}, t0, sv), pf);
                __syncwarp();
                if (t0 + 2 * kStep < walk_hi) issue_side(t0 + 2 * kStep, false, sv);
                cp_async_commit();
            }
            cp_async_wait<0>();
        } else {
        int n = 0;
        PageRef next_ref = resolve(first + (kStages - 1) * kStep);
        for (int t0 = first; t0 < walk_hi; t0 += kStep, ++n) {
            const int ahead = t0 + (kStages - 1) * kStep;
            const int ahead_stage = (n + kStages - 1) % kStages;
            if (ahead < walk_hi) {
#if TQ_RING
                if constexpr (kComb) {
                    const int rb_ahead = __shfl_sync(0xffffffffu, next_ref.ring_base, 0);
                    stage_rbase[ahead_stage] = rb_ahead;
                    if (rb_ahead < 0) issue_ref(next_ref, ahead_stage);
                } else {
                    issue_ref(next_ref, ahead_stage);
                }
#else
                issue_ref(next_ref, ahead_stage);
#endif
            }
            next_ref = resolve(ahead + kStep);
            cp_async_commit();
            cp_async_wait<kStages - 1>();
            __syncwarp();
            const unsigned live = live_bits(t0, walk_lo, walk_hi);
#if TQ_RING
            if constexpr (kComb) {
                const int cur_rbase = __shfl_sync(0xffffffffu, stage_rbase[n % kStages], 0);
                if (cur_rbase >= 0) {
                    if (live) comb_ring_sub(cur_rbase, live, t0);
                    __syncwarp();
                    continue;
                }
            }
#endif
            if constexpr (kExact && kDirect) {
                if (live) {
                    const uint8_t* st = ring + (n % kStages) * kStageBytes;
                    exact_direct_sub(
                        live, t0, std::false_type{},
                        [&](int r) { return (t0 + r >= walk_lo && t0 + r < walk_hi) ? 2 : 0; },
                        [&](int r) { return st + r * kXRowB; });
                }
            } else if constexpr (kExact) {
                if (live) {
                    const uint8_t* st = ring + (n % kStages) * kStageBytes;
                    exact_sub(
                        live, t0, [&](auto side, auto term) { stage_exact(side, term, t0, st); },
                        [&](bool is_v, unsigned lv, float (&f)[4]) { walk_factors(st, is_v, lv, f); });
                }
            } else if constexpr (kDirect) {
                if (live) direct_sub(t0, n % kStages, live);
            } else if (live) {
                const MT* kt = stage(KSide{}, t0, n % kStages);
                __syncwarp();
                const PFrags pf = scores_sub(kt, live, t0);
                __syncwarp();
                const MT* vt = stage(VSide{}, t0, n % kStages);
                __syncwarp();
                accumulate_sub(vt, pf);
            }
            // The ring slot this sub-tile used is refilled next iteration.
            __syncwarp();
        }
        cp_async_wait<0>();
        }
    }

#if TQ_RING
    static_assert(!kBypass, "the s8 ring is the codec loader's");
    // ── The ring's zone (see TkvDecodeLoader::ring_zone): each in-window
    // position from its ring row when the row holds its slot, else its codes.
    // Rare and short, so each side re-reads its row rather than holding
    // both in registers.
    {
        const int zlo = zone_base, zhi = zone_top;
        ZonePair zpair{-(1 << 30), -2, 0, 0};
        (void)zpair;
        // The sub-tile the prologue issued (zone_hoisted) has landed or is in
        // flight: its pass waits for it and issues nothing.
        auto zone_issue_once = [&](int t0) {
            if (t0 != zone_hoisted) zone_issue(t0, zpair);
        };
        auto stage_zone = [&](auto side, int t0) {
            constexpr bool kIsV = decltype(side)::value;
            #pragma unroll 1
            for (int r = 0; r < kSub; ++r) {
                const int t = t0 + r;
                MT* row = kv_sub + r * kStride;
                if (t >= zlo && t < zhi) {
                    int pidx, entry;
                    tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
                    // In the window, the ring row the slot maps to when its
                    // tag names the slot; otherwise the codes.
                    const int ri = t >= zone_win
                        ? (int)TkvDecodeLoader::ring_entry(lt, (int64_t)pidx * page_size + entry)
                        : -1;
                    if (ri >= 0) {
                        typename TkvDecodeLoader::template RingRaw<VEC_SIZE> rr;
                        TkvDecodeLoader::fetch_ring_raw<VEC_SIZE>(
                            rr, lt, ri, kv_head_idx, num_kv_heads, head_dim, tx);
                        TkvDecodeLoader::store_ring_side_from_raw<kIsV, VEC_SIZE>(row, tx, rr);
                    } else {
                        Loader::template store_side_from_cache<kIsV, K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                            row, tx, cache, pidx, page_stride, entry, token_stride,
                            kv_head_idx, codec_smem, lt);
                    }
                } else {
                    tq_zero_smem_slice<VEC_SIZE>(row, tx);
                }
            }
        };
        // The staged arm's zone rows from their landed copies (zone_issue):
        // the loader's own ring and code-row stores, so the tile holds what
        // stage_zone would have staged from global memory.
        auto stage_zone_smem = [&](auto side) {
            constexpr bool kIsV = decltype(side)::value;
            if constexpr (kZoneSmem && !kDirect) {
                #pragma unroll 1
                for (int r = 0; r < kSub; ++r) {
                    const uint8_t* zr = ring + r * kZRowB;
                    const int kind = s_zkind[w][r];
                    MT* row = kv_sub + r * kStride;
                    if (kind == 1) {
                        typename TkvDecodeLoader::template RingRaw<VEC_SIZE> rr;
                        #pragma unroll
                        for (int j = 0; j < VEC_SIZE; ++j) {
                            rr.k[j] = reinterpret_cast<const int8_t*>(zr)[tx * VEC_SIZE + j];
                            rr.v[j] = reinterpret_cast<const int8_t*>(zr)[D + tx * VEC_SIZE + j];
                        }
                        rr.ks = *reinterpret_cast<const float*>(zr + 2 * D);
                        rr.vs = *reinterpret_cast<const float*>(zr + 2 * D + 4);
                        TkvDecodeLoader::store_ring_side_from_raw<kIsV, VEC_SIZE>(row, tx, rr);
                    } else if (kind == 2) {
                        Loader::template store_side_from_async_row<kIsV, K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                            row, tx, zr, kv_head_idx, codec_smem, lt);
                    } else {
                        tq_zero_smem_slice<VEC_SIZE>(row, tx);
                    }
                }
            } else {
                (void)side;
            }
        };
        // The exact arm's zone rows: a ring row's s8 values with its scale as
        // the factor, a miss's codebook entries with its norm; the factors
        // are parked per row as the K side is staged.
        __shared__ float s_fac[kExact ? kWarps : 1][2][kSub];
        auto stage_zone_exact = [&](auto side, auto term, int t0) {
            constexpr bool kIsV = decltype(side)::value;
            constexpr int kTerm = decltype(term)::value;
            constexpr int BW = kIsV ? V_BIT_WIDTH : K_BIT_WIDTH;
            constexpr bool VQ = kIsV ? kVqV : kVqK;
            const float* cent = codec_smem + (kIsV ? N_K_CENT : 0);
            const float tsc = kIsV ? v_tsc : k_tsc;
            // Rows in batches whose gmem reads are all issued before any is
            // used: a zone row is a dependent read (its page entry, then its
            // ring row or codes), and one row at a time serialises those
            // latencies over the sub-tile.
            constexpr int kZB = 4;
            #pragma unroll 1
            for (int r0 = 0; r0 < kSub; r0 += kZB) {
                typename TkvDecodeLoader::template RingRaw<VEC_SIZE> rr[kZB];
                const uint8_t* tbase[kZB];
                int kind[kZB];  // 0: outside the zone, 1: ring row, 2: codes
                int pidx[kZB], entry[kZB];
                #pragma unroll
                for (int j = 0; j < kZB; ++j) {
                    const int t = t0 + r0 + j;
                    kind[j] = 0;
                    if (t >= zlo && t < zhi)
                        tq_compute_page_entry(t, p_start, page_size, page_indices, pidx[j], entry[j]);
                }
                #pragma unroll
                for (int j = 0; j < kZB; ++j) {
                    const int t = t0 + r0 + j;
                    if (t >= zlo && t < zhi) {
                        const int ri = t >= zone_win
                            ? (int)TkvDecodeLoader::ring_entry(lt, (int64_t)pidx[j] * page_size + entry[j])
                            : -1;
                        if (ri >= 0) {
                            kind[j] = 1;
                            TkvDecodeLoader::fetch_ring_raw<VEC_SIZE>(
                                rr[j], lt, ri, kv_head_idx, num_kv_heads, head_dim, tx);
                        } else {
                            kind[j] = 2;
                            // The token's slot, read by bit offset below (any
                            // width, as the SIMT path reads the cache).
                            tbase[j] = cache + tq_slot_offset(pidx[j], page_stride, entry[j],
                                                              token_stride);
                        }
                    }
                }
                #pragma unroll
                for (int j = 0; j < kZB; ++j) {
                    const int r = r0 + j;
                    __half* row = xt + r * kStride + tx * VEC_SIZE;
                    float fk = 0.0f, fv = 0.0f;
                    if (kind[j] == 1) {
                        exact_ring_row<kTerm, VEC_SIZE>(row, kIsV ? rr[j].v : rr[j].k);
                        fk = rr[j].ks;
                        fv = rr[j].vs;
                    } else if (kind[j] == 2) {
                        const uint8_t* tb = tbase[j];
                        exact_codec_row<BW, VQ, kTerm, VEC_SIZE>(
                            row,
                            tb + (kIsV ? lt.v_packed_off + kv_head_idx * lt.v_packed_dim
                                       : lt.k_packed_off + kv_head_idx * lt.k_packed_dim),
                            tx * VEC_SIZE, cent, tsc);
                        fk = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(
                                 tb + lt.k_norm_off - entry[j] * lt.norm_pull
                                 + kv_head_idx * 2)) / k_tsc;
                        fv = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(
                                 tb + lt.v_norm_off - entry[j] * lt.norm_pull
                                 + kv_head_idx * 2)) / v_tsc;
                    } else {
                        exact_codec_row<BW, VQ, kTerm, VEC_SIZE>(row, nullptr, 0, cent, tsc);
                    }
                    if (!kIsV && kTerm == 0 && tx == 0) {
                        s_fac[kExact ? w : 0][0][r] = fk;
                        s_fac[kExact ? w : 0][1][r] = fv;
                    }
                }
            }
        };
        auto zone_factors = [&](bool is_v, unsigned live, float (&f)[4]) {
            #pragma unroll
            for (int i = 0; i < 4; ++i) {
                const int r = 2 * qd + (i & 1) + 8 * (i >> 1);
                f[i] = ((live >> r) & 1u) ? s_fac[kExact ? w : 0][is_v ? 1 : 0][r] : 0.0f;
            }
        };
        // The exact arm's zone through cp.async: the walk is done, so the
        // warp's cp.async ring holds one zone sub-tile at a row stride that
        // fits a ring row (K and V s8, then both scales) or a code row (codes,
        // then the norm words). Two lanes resolve each row (page entry, ring
        // tag) and issue its copies, so a sub-tile costs one round of
        // dependent reads rather than one per row. Where a ring row does not
        // fit the ring's bytes, the batched register fetch above stands.
        auto stage_zone_async = [&](auto side, auto term) {
            constexpr bool kIsV = decltype(side)::value;
            constexpr int kTerm = decltype(term)::value;
            constexpr int BW = kIsV ? V_BIT_WIDTH : K_BIT_WIDTH;
            constexpr bool VQ = kIsV ? kVqV : kVqK;
            const float* cent = codec_smem + (kIsV ? N_K_CENT : 0);
            const float tsc = kIsV ? v_tsc : k_tsc;
            #pragma unroll
            for (int r = 0; r < kSub; ++r) {
                const uint8_t* zr = ring + r * kZRowB;
                const int kind = s_zkind[kZoneSmem ? w : 0][r];
                __half* row = xt + r * kStride + tx * VEC_SIZE;
                                if (kind == 1)
                    exact_ring_row<kTerm, VEC_SIZE>(
                        row, reinterpret_cast<const int8_t*>(zr) + (kIsV ? D : 0) + tx * VEC_SIZE);
                else
                    exact_codec_row<BW, VQ, kTerm, VEC_SIZE>(
                        row, kind == 2 ? zr + (kIsV ? kKCodeB : 0) : nullptr, tx * VEC_SIZE,
                        cent, tsc);
            }
        };
        auto zone_async_factors = [&](bool is_v, unsigned live, float (&f)[4]) {
            #pragma unroll
            for (int i = 0; i < 4; ++i) {
                const int r = 2 * qd + (i & 1) + 8 * (i >> 1);
                const uint8_t* zr = ring + r * kZRowB;
                const int kind = s_zkind[kZoneSmem ? w : 0][r];
                float x = 0.0f;
                if (((live >> r) & 1u) && kind == 1) {
                    x = *reinterpret_cast<const float*>(zr + 2 * D + (is_v ? 4 : 0));
                } else if (((live >> r) & 1u) && kind == 2) {
                    const uint32_t word = *reinterpret_cast<const uint32_t*>(
                        zr + kKCodeB + kVCodeB + (is_v ? 4 : 0));
                    const uint16_t nb = (uint16_t)(word >> ((kv_head_idx & 1) * 16));
                    x = __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&nb))
                      / (is_v ? v_tsc : k_tsc);
                }
                f[i] = x;
            }
        };
        #pragma unroll 1
        for (int t0 = first_of(zlo); t0 < zhi; t0 += kStep) {
            const unsigned live = live_bits(t0, zlo, zhi);
            if (!live) continue;
            if constexpr (kExact && kDirect) {
                zone_issue_once(t0);
                cp_async_commit();
                cp_async_wait<0>();
                __syncwarp();
                exact_direct_sub(
                    live, t0, std::true_type{}, [&](int r) { return s_zkind[w][r]; },
                    [&](int r) { return (const uint8_t*)(ring + r * kZRowB); });
                __syncwarp();
                continue;
            } else if constexpr (kExact && kZoneAsync) {
                zone_issue_once(t0);
                cp_async_commit();
                cp_async_wait<0>();
                __syncwarp();
                exact_sub(live, t0, [&](auto side, auto term) { stage_zone_async(side, term); },
                          zone_async_factors);
                __syncwarp();
                continue;
            } else if constexpr (kExact) {
                exact_sub(live, t0, [&](auto side, auto term) { stage_zone_exact(side, term, t0); },
                          zone_factors);
                __syncwarp();
                continue;
            }
            if constexpr (kDirect && kZoneSmem) {
                zone_issue_once(t0);
                cp_async_commit();
                cp_async_wait<0>();
                __syncwarp();
                direct_zone_sub(t0, live);
                __syncwarp();
                continue;
            } else if constexpr (kZoneSmem) {
                zone_issue_once(t0);
                cp_async_commit();
                cp_async_wait<0>();
                __syncwarp();
                stage_zone_smem(KSide{});
                __syncwarp();
                const PFrags pf = scores_sub(kv_sub, live, t0);
                __syncwarp();
                stage_zone_smem(VSide{});
                __syncwarp();
                accumulate_sub(kv_sub, pf);
                __syncwarp();
                continue;
            }
            stage_zone(KSide{}, t0);
            __syncwarp();
            const PFrags pf = scores_sub(kv_sub, live, t0);
            __syncwarp();
            stage_zone(VSide{}, t0);
            __syncwarp();
            accumulate_sub(kv_sub, pf);
            __syncwarp();
        }
    }
#else
    (void)zone; (void)num_kv_heads;
#endif

    // ── Merge the warps' states, as the split reduce merges splits.
    #pragma unroll
    for (int gr = 0; gr < kGroups; ++gr) d_run[gr] = quad_sum(d_run[gr]);
    if constexpr (kWarps == 1) {
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 1200
        // On SM120, the Bypass fragments plus the coalesced merge-buffer
        // staging exceed ptxas's register budget for this one-warp kernel.
        // Keep the direct fragment stores here; other architectures retain
        // the faster coalesced path below.
        if constexpr (kBypass && D == 256 && VEC_SIZE == 8) {
            #pragma unroll
            for (int gr = 0; gr < kGroups; ++gr) {
                #pragma unroll
                for (int mb = 0; mb < kMBlocks; ++mb) {
                    #pragma unroll
                    for (int i = 0; i < 4; ++i) {
                        const int dim = kDirect ? pair_dim(mb, g + (i >> 1) * 8)
                                                : mb * 16 + g + (i >> 1) * 8;
                        const int h = gr * kHeads + 2 * qd + (i & 1);
                        if (h < BDY)
                            partial_o[o_off + h * o_stride_head
                                      + (dim % VEC_SIZE) * BDX + dim / VEC_SIZE] =
                                o[gr][mb][i] * kPUnscale;
                    }
                }
                const int h = gr * kHeads + g;
                if (qd == 0 && h < BDY) {
                    partial_lse[lse_off + h * lse_stride_head + 0] = m_run[gr];
                    partial_lse[lse_off + h * lse_stride_head + 1] = d_run[gr];
                }
            }
            return;
        }
#endif
        // One warp: its state is the split's. O goes to the lane-strided row
        // (position (dim % VEC) * 32 + dim / VEC) through the merge buffer:
        // each value is staged once, times kPUnscale, then written in whole
        // rows, so the stores coalesce (scattered straight from the fragments
        // they cost a 32-way split per store; 1.9 us of a D=256 split).
        __syncwarp();
        constexpr int kOStride1 = tq_decode_mma_merge_stride<Loader>();
        auto merge_pos1 = [](int d) { return kDirect ? d + (d >> 5) : d; };
        float* s_o1 = reinterpret_cast<float*>(smem_raw);
        #pragma unroll
        for (int gr = 0; gr < kGroups; ++gr) {
            if constexpr (kDirect)
                store_o_map<D>(o[gr], 1.0f, 1.0f, s_o1 + gr * kHeads * kOStride1, kOStride1,
                               [&](int mb, int r) { return merge_pos1(pair_dim(mb, r)); });
            else
                store_o<D>(o[gr], 1.0f, 1.0f, s_o1 + gr * kHeads * kOStride1, kOStride1);
        }
        __syncwarp();
        for (int h = 0; h < BDY; ++h) {
            const float* row = s_o1 + h * kOStride1 + merge_pos1(tx * VEC_SIZE);
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i)
                partial_o[o_off + h * o_stride_head + i * BDX + tx] = row[i];
        }
        #pragma unroll
        for (int gr = 0; gr < kGroups; ++gr) {
            const int h = gr * kHeads + g;
            if (qd == 0 && h < BDY) {
                partial_lse[lse_off + h * lse_stride_head + 0] = m_run[gr];
                partial_lse[lse_off + h * lse_stride_head + 1] = d_run[gr];
            }
        }
        return;
    }
    if (qd == 0) {
        #pragma unroll
        for (int gr = 0; gr < kGroups; ++gr) {
            s_m[w][gr * kHeads + g] = m_run[gr];
            s_d[w][gr * kHeads + g] = d_run[gr];
        }
    }
    // Every warp's walk is done: the staging bytes become the merge buffer.
    __syncthreads();
    constexpr int kOStride = tq_decode_mma_merge_stride<Loader>();
    // Where dim d sits in a merge row (see tq_decode_mma_merge_stride).
    auto merge_pos = [](int d) { return kDirect ? d + (d >> 5) : d; };
    float* s_o = reinterpret_cast<float*>(smem_raw);
    #pragma unroll
    for (int gr = 0; gr < kGroups; ++gr) {
        auto m_of = [&](int ww, int lh) { return s_m[ww][gr * kHeads + lh]; };
        float* dst = s_o + (w * kHPad + gr * kHeads) * kOStride;
        if constexpr (kDirect)
            store_o_merge_map<D, kWarps>(o[gr], w, m_of, dst, kOStride,
                                         [&](int mb, int r) { return merge_pos(pair_dim(mb, r)); });
        else
            store_o_merge<D, kWarps>(o[gr], w, m_of, dst, kOStride);
    }
    __syncthreads();
    // partial_o's lane-strided row: position i * 32 + lane holds dim
    // lane * VEC_SIZE + i (the layout the split reduce reads).
    // Warp w writes heads w, w + kWarps, ...: lane tx's positions i * 32 + tx
    // are its VEC_SIZE contiguous dims, read as vectors and summed over the
    // warps in the same order as one element at a time.
    const int tid = w * BDX + tx;
    for (int h = w; h < BDY; h += kWarps) {
        float sum[VEC_SIZE];
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) sum[i] = 0.0f;
        #pragma unroll
        for (int ww = 0; ww < kWarps; ++ww) {
            const float* row = s_o + (ww * kHPad + h) * kOStride + merge_pos(tx * VEC_SIZE);
            if constexpr (kDirect) {
                // Lane tx's dims share one d / 32, so they stay contiguous;
                // the shift leaves them off 8-byte alignment.
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i) sum[i] += row[i];
            } else if constexpr (VEC_SIZE % 2 != 0) {
                // An odd lane width (a bypass slab of 32 x odd dims) leaves
                // every other lane's dims off 8-byte alignment.
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i) sum[i] += row[i];
            } else {
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; i += 2) {
                    const float2 v = *reinterpret_cast<const float2*>(row + i);
                    sum[i] += v.x;
                    sum[i + 1] += v.y;
                }
            }
        }
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) partial_o[o_off + h * o_stride_head + i * BDX + tx] = sum[i];
    }
    for (int h = tid; h < BDY; h += kWarps * BDX) {
        merge_lse<kWarps>([&](int ww) { return s_m[ww][h]; },
                          [&](int ww) { return s_d[ww][h]; },
                          partial_lse + lse_off + h * lse_stride_head);
    }
}

#include "_turbo_attn_decode_mma_sliced.cuh"
