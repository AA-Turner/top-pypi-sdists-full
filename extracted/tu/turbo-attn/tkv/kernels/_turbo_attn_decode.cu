// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Unified template-policy split-K paged decode kernel.
//
// Collapses every paged decode shape (full-attention BLOCK_M=1, SWA
// BLOCK_M=1, MTP BLOCK_M=2..12, GQA/MQA and MLA) into ONE template kernel
// parameterized over policies:
//
//   Loader        — per-token K/V SMEM-fill body, one cell of two
//                   INDEPENDENT axes. Geometry: per-head K and V
//                   (TkvDecodeLoader, BypassDecodeLoader) vs one shared
//                   latent that is both (MlaDecodeLoader,
//                   BypassLatentMqaDecodeLoader). Codec: tkv, our
//                   calibrated codec, vs bypass, the model's own format
//                   stored and read back unchanged. Each Loader carries
//                   `v_aliases_k` and the Q-scale prologue hook
//   RangePolicy   — full attention vs sliding-window scan range
//   OutputPolicy  — single-token vs MTP register state + Q/partial layout
//   TQ_VEC_SIZE_R — per-lane width of the SCORE-ONLY tail of K (0 for
//                   every GQA-family shape; ceil(qk_rope_head_dim/32)
//                   for MLA, with TQ_TAIL_DIM carrying the exact width)
//
// MLA is the (GQA_RATIO = Q heads per CTA over ONE shared KV entry,
// v_aliases_k, VEC_SIZE_R > 0) point of that space, not a separate
// kernel: the NoPE tile is both K and V, the RoPE tail scores against Q
// but never enters the V accumulation, and `num_kv_heads` counts Q-head
// GROUPS over the single shared latent.
//
// partial-O / partial-LSE use the gmem-sector R3 split-buffer layout
// (lane-strided body store + (B,S,[M,]H,D) dense O + (B,S,[M,]H,2) dense
// LSE). The matching ``tq_splitk_reduce_kernel_split{,_mtp}`` lives in
// this file and serves every Loader.
//
// Bodies. The default
// per-split body is the tensor-core mma.sync one (TQ_DECODE_MMA=1:
// _turbo_attn_decode_mma*.cuh, _turbo_attn_mma_latent.cuh). The SIMT
// (CUDA-core, one warp per query head) body in this file is the legacy
// alternative that is being retired; it is built only when a flag forces it
// (TKV_DECODE_MMA=0, TKV_VERIFY_MMA=0, or the head-pack flags
// TKV_DECODE_HPW / TKV_DECODE_HEADPACK, which exist only on that body)
// and the launcher warns.

// tkv/kernels/_devmod.py also builds this file device-only (TQ_DEVICE_ONLY:
// the kernels with no torch and no host wrappers). The single-token codec
// and bypass entries then run from the once-per-torch launch pipeline
// (_turbo_attn_decode_host.h), which the in-process entries below share.
#if !defined(TQ_DEVICE_ONLY)
#include <torch/extension.h>
#endif
#include <cuda_bf16.h>
#include <cuda_runtime.h>
#if !defined(TQ_DEVICE_ONLY)
#include <c10/cuda/CUDAStream.h>
#endif
#include <cmath>
#include <cfloat>
#include "_turbo_attn_decode_meta.h"

#ifndef TQ_GQA_RATIO
#define TQ_GQA_RATIO 4
#endif
#ifndef TQ_VEC_SIZE
#define TQ_VEC_SIZE 4
#endif
#ifndef TQ_LOGICAL_HEAD_DIM
#define TQ_LOGICAL_HEAD_DIM (TQ_VEC_SIZE * 32)
#endif
#ifndef TQ_COMPILE_CODEC
#define TQ_COMPILE_CODEC 1
#endif
#ifndef TQ_COMPILE_BYPASS
#define TQ_COMPILE_BYPASS 1
#endif
// `TQ_IO_FP16` (see `_turbo_attn_decode_core.cuh`) moves the element type of Q,
// O and the raw K/V slab. Only the bypass arm carries the model's own bytes
// that far — every codec path reconstructs through fp32 centroids and takes
// bf16 rotation matrices the wrapper type-checks — so the codec entry points
// below are bf16 by construction and a TU that compiled both under fp16 would
// hand one of them the wrong pointer type. The dispatch refuses the
// combination in Python; this is the same refusal where it cannot be skipped.
// The spill probe, which compiles both arms in one TU, never sets it.
#if TQ_IO_FP16 && TQ_COMPILE_CODEC
#error "TQ_IO_FP16 is a bypass-only axis; the codec entry points are bf16."
#endif
// The latent-MQA entry shares TQ_VEC_SIZE_R == 0 with the GQA-family
// wrappers rather than being excluded by the tail policy the way the MLA
// entry is, so it defaults OFF: a translation unit that compiled it
// alongside them would add a third kernel instantiation to every GQA
// decode build.
#ifndef TQ_COMPILE_LATENT_MQA
#define TQ_COMPILE_LATENT_MQA 0
#endif
// Per-lane width of the SCORE-ONLY tail of K — the part of the key that
// contributes to Q.K but has no V counterpart. 0 (every GQA-family
// shape) means K and V span the same head_dim and the tail is compiled
// out entirely. MLA sets it to ceil(qk_rope_head_dim/32): the RoPE tail
// scores against Q but never enters the V accumulation, and V aliases
// the NoPE tile (Loader::v_aliases_k).
#ifndef TQ_VEC_SIZE_R
#define TQ_VEC_SIZE_R 0
#endif
// Elements the score-only tail actually carries. TQ_VEC_SIZE_R * 32
// rounds this up to the lane grid; the two differ exactly when
// qk_rope_head_dim is not a multiple of the warp width, and then the
// trailing lanes hold a partial slice that is bounds-checked at both
// gmem reads (K slot tail, Q tail) and zero-filled in SMEM.
#ifndef TQ_TAIL_DIM
#define TQ_TAIL_DIM (TQ_VEC_SIZE_R * 32)
#endif
#ifndef TQ_K_BIT_WIDTH
#define TQ_K_BIT_WIDTH 4
#endif
#ifndef TQ_V_BIT_WIDTH
#define TQ_V_BIT_WIDTH 4
#endif
// TQ_USE_NSMEM is not a build axis: head_dim 512 runs the wide tensor-core
// body, and a build line that asks for the register-only walk must not
// compile as something else.
#if defined(TQ_USE_NSMEM) && TQ_USE_NSMEM
#error "TQ_USE_NSMEM was removed; head_dim 512 runs the tensor-core body"
#endif
#ifndef TQ_EMIT_AGING_SCORES
#define TQ_EMIT_AGING_SCORES 0
#endif
#ifndef TQ_EMIT_LSE
#define TQ_EMIT_LSE 0
#endif
#ifndef TQ_FUSE_Q_ROT
#define TQ_FUSE_Q_ROT 0
#endif
#ifndef TQ_FUSE_OSCAR_Q
#define TQ_FUSE_OSCAR_Q 0
#endif
#ifndef TQ_FUSE_OSCAR_OUT
#define TQ_FUSE_OSCAR_OUT 0
#endif
#if TQ_FUSE_Q_ROT && TQ_FUSE_OSCAR_Q
#error "Hadamard and OSCAR Q fusion are mutually exclusive"
#endif
#ifndef TQ_BLOCK_M
#define TQ_BLOCK_M 1
#endif
// Compile-time RangePolicy selector. 0 = full-attention (sliding_window
// is a runtime per-iter mask). 1 = SWA (loop start bounded to
// seq_floor = max(0, base_causal - sliding_window)). SWA's win over a
// runtime-masked full-attention scan is the loop-start hoist, which is
// what this policy bakes in.
#ifndef TQ_RANGE_POLICY
#define TQ_RANGE_POLICY 0
#endif
// Optional second arg to __launch_bounds__ — minBlocksPerMultiprocessor.
// 0 == omit (let ptxas choose freely). The Python wrapper
// (_compile_unified_splitk in turbo_attn_decode.py) pins a non-zero
// value for the single-token (BLOCK_M=1) cell; MTP (BLOCK_M>1) leaves
// this unset (0) because the per-row register pressure is higher and an
// occupancy floor there only trades registers the body needs.
#ifndef TQ_DECODE_MIN_BLOCKS_PER_SM
#define TQ_DECODE_MIN_BLOCKS_PER_SM 0
#endif
// TQ_TILE_TOKENS decouples TILE_TOKENS from BDY*BDZ. The Python launcher
// (see `turbo_attn_decode.py::_compile_unified_splitk`) is REQUIRED to
// supply this define — production callers route through the autotune
// table (`tkv/runtime/autotune.py::_run_autotune`) which sweeps
// {4, 8, 16} per (fingerprint, batch) cell jointly with `num_splits`
// and bakes the winning value into the kernel's .so cache key. No
// silent default — if the define is missing the compile errors out
// loudly, surfacing the launcher misconfiguration immediately rather
// than producing a binary at TT=BDY that drifts from the autotune
// table's expectation.
#ifndef TQ_TILE_TOKENS
#  error "TQ_TILE_TOKENS must be defined by the Python launcher."
#endif
// TQ_REDUCE_NWARPS — warps per block in the MTP phase-2 reduce. The
// single-token reduce hardcodes 8 warps for latency hiding (see
// tq_splitk_reduce_kernel_split); the MTP reduce exposes this as a
// compile-time tuning axis so a sweep can pick {1, 4, 8} per cell.
// Default 1 is one warp per row: NWARPS=1 collapses the inter-warp
// SMEM merge to a single self-round-trip — same float ops in the same
// order as a merge-free reduce. Values >1 must be powers of two.
#ifndef TQ_REDUCE_NWARPS
#define TQ_REDUCE_NWARPS 1
#endif

// TQ_PREFETCH — register-prefetch software pipeline for the single-
// token SMEM staging loop (TkvDecodeLoader only; loaders without a
// raw fast path constexpr-fall back to direct staging). See the
// kUsePrefetch branch in the kernel body.
#ifndef TQ_PREFETCH
#define TQ_PREFETCH 0
#endif

// minBlocks==0 still passes an explicit floor of 1 rather than omitting
// the __launch_bounds__ arg outright. Omitting it hands ptxas an
// unconstrained occupancy search: absent any hint it will trade
// registers for a THEORETICAL extra resident CTA/SM whenever doing so
// crosses a 256-register-per-warp allocation bucket (SpillProfile's
// ctas_per_sm granularity), even when the trim leaves the kernel a
// register or two short and it buys the difference back from local
// memory. That trade is not driven by genuine register pressure — it
// reverses under the tiniest unrelated codegen perturbation, flipping
// in both directions across (shape, tile_tokens) cells — so it is not a
// real occupancy/spill tradeoff worth keeping. A
// minBlocksPerMultiprocessor floor of 1 is not a cap: at these thread-
// block sizes it permits far more registers/thread than the hardware
// max (255), so it costs nothing where ptxas would have kept every
// register anyway, and it only removes the self-inflicted spill where
// ptxas was trimming below what the kernel body actually needs.
// TQ_RING_MINB: the minimum-blocks hint that holds a ring build (TQ_RING)
// at the ring-free build's occupancy. The host reads the ring-free build's
// register count and derives it (tkv.kernels._ring_occupancy); it overrides
// TQ_DECODE_MIN_BLOCKS_PER_SM, which it is never below.
#if defined(TQ_RING_MINB)
#  define TQ_DECODE_MINB_BASE TQ_RING_MINB
#elif TQ_DECODE_MIN_BLOCKS_PER_SM == 0
#  define TQ_DECODE_MINB_BASE 1
#else
#  define TQ_DECODE_MINB_BASE TQ_DECODE_MIN_BLOCKS_PER_SM
#endif

// Independent of TQ_DECODE_MIN_BLOCKS_PER_SM: the MTP kernel's per-row
// register footprint is a different regime from the single-token cell.
#ifndef TQ_MTP_MIN_BLOCKS_PER_SM
#define TQ_MTP_MIN_BLOCKS_PER_SM 0
#endif
#if TQ_MTP_MIN_BLOCKS_PER_SM == 0
#  define TQ_MTP_LAUNCH_BOUNDS(block_sz) __launch_bounds__(block_sz)
#else
// (Expanded where the kernel's Loader is in scope: tq_mtp_min_blocks.)
#  define TQ_MTP_LAUNCH_BOUNDS(block_sz) \
       __launch_bounds__(block_sz, tq_mtp_min_blocks<Loader>())
#endif

#ifndef TQ_MTP_TARGET_BLOCKS
#define TQ_MTP_TARGET_BLOCKS 1
#endif

// TQ_MTP_ROW_TILE — verify rows per CTA. 0 (default) gives one CTA the
// whole TQ_BLOCK_M-row block. A smaller value splits the block's rows
// over TQ_BLOCK_M / TQ_MTP_ROW_TILE CTA groups that each walk the same
// KV range, trading one extra KV pass per group for the per-row register
// state (q, o, s, m, d) that makes a full-width CTA spill. Must divide
// TQ_BLOCK_M.
#ifndef TQ_MTP_ROW_TILE
#define TQ_MTP_ROW_TILE 0
#endif


// TQ_RING: the build that reads the s8 ring (a TkvDecodeLoader with ring
// tensors). Every other build compiles no ring code at all, so a
// deployment without a ring runs exactly the kernel it ran before.
#ifndef TQ_RING
#define TQ_RING 0
#endif
// TQ_HEADPACK: phase 1 of the single-token codec decode runs
// tq_decode_headpack_splitk_kernel (_turbo_attn_decode_headpack.cuh), one warp
// per split for every query head of its KV head, instead of one warp per
// query head. Bit-identical output; the host decides which builds qualify.
#ifndef TQ_HEADPACK
#define TQ_HEADPACK 0
#endif
// TQ_DECODE_HPW: query heads per warp in the single-token split-K kernel.
// 1 is one warp per query head. At 2 or 4 a CTA carries GQA / HPW warps,
// each owning HPW heads of the KV head, so a staged K/V element is loaded
// and widened once per warp and reused for every head the warp owns. See
// tq_decode_hpw for which loaders and builds take it.
#ifndef TQ_DECODE_HPW
#define TQ_DECODE_HPW 1
#endif
// The ring's chunk (log2 positions) and chunk-map size: tkv.kernels.loaders.ring
// CHUNK and MAP, which tests/test_ring_lanes.py holds equal.
#define TQ_RING_CHUNK_LOG2 4
#define TQ_RING_MAP 65536
// The single-token kernel walks the ring's zone in a pass after the codec
// walk; MTP verify overwrites a tile's ring rows after its codec fill.

#include "_turbo_attn_decode_core.cuh"
#include "_turbo_attn_decode_loader_tkv.cuh"
#include "_turbo_attn_decode_loader_bypass.cuh"
#include "_turbo_attn_decode_loader_mla.cuh"
#include "_turbo_attn_decode_loader_bypass_latent_mqa.cuh"
#include "_turbo_attn_decode_loader_contract.cuh"
#include "_oscar_rotate.cuh"

// Every shipped Loader, checked here rather than at its launch site:
// the bake point instantiates the kernel for ONE of them, so the
// other three are parsed and otherwise never proved. Host-visible
// surface only, so this adds no kernel and no JIT time.
TQ_ASSERT_DECODE_LOADER(TkvDecodeLoader);
TQ_ASSERT_DECODE_LOADER(BypassDecodeLoader);
TQ_ASSERT_DECODE_LOADER(MlaDecodeLoader);
TQ_ASSERT_DECODE_LOADER(BypassLatentMqaDecodeLoader);

#if TQ_WINDOW_SPAN
// A verify step's window span (TQ_WINDOW_SPAN builds). Under sequence-sharded
// KV each rank attends only the keys it owns, position-ordered, and merges by
// log-sum-exp. Of the block's last M positions (the verify window, offsets
// 0..M-1) the rank owns a contiguous run, offsets [o, o + n), and they end its
// local key list. Row r's global bound covers window offsets 0..r, so it sees
// seq_len - clamp(o + n - 1 - r, 0, n) local keys:
//     causal_r = clamp(seq_len - o - n + 1 + r, seq_len - n, seq_len).
// (0, M) is the unsharded bound seq_len - M + 1 + r; n = 0 sees every local
// key. The bound is non-decreasing in r and the last row's is seq_len, so a
// scan of [0, seq_len) still covers every row and the per-row masks bound it.
static_assert(TQ_VEC_SIZE_R > 0 && TQ_BLOCK_M > 1, "window_span is an MLA verify build");
static_assert(TQ_RANGE_POLICY == 0, "window_span does not compose with a sliding window");
static_assert(!TQ_ALIBI && !TQ_RELBIAS,
              "a score mod reads the row's global position, which a span does not carry");
struct TqWindowSpan {
    int base, lo, hi;  // row r's bound: clamp(base + r, lo, hi)
};
__device__ __forceinline__ TqWindowSpan tq_window_span(const int32_t* __restrict__ span, int b,
                                                       int seq_len)
{
    const int o = span[2 * b], n = span[2 * b + 1];
    return {seq_len - o - n + 1, seq_len - n, seq_len};
}
__device__ __forceinline__ int tq_span_causal(const TqWindowSpan& s, int r)
{
    return min(max(s.base + r, s.lo), s.hi);
}
#endif

static constexpr int BDX = 32;
static constexpr int BDY = TQ_GQA_RATIO;
static constexpr int BDZ = 1;
static constexpr int BLOCK_SIZE = BDX * BDY * BDZ;
static constexpr int VEC_SIZE = TQ_VEC_SIZE;
static constexpr int VEC_R = TQ_VEC_SIZE_R;
// Output / V head_dim and the width of the score-only tail beside it.
// The Q row a tail-carrying shape supplies is [HEAD_DIM_V | TAIL_DIM].
static constexpr int HEAD_DIM_V = VEC_SIZE * BDX;
static constexpr int LOGICAL_HEAD_DIM = TQ_LOGICAL_HEAD_DIM;
static constexpr int HEAD_DIM_R = VEC_R * BDX;
// Tail elements the shapes actually carry (<= HEAD_DIM_R) and whether the
// Q row's [HEAD_DIM_V | TAIL_DIM] stride keeps the NoPE half's vectorised
// LDG container-aligned.
static constexpr int TAIL_DIM = TQ_TAIL_DIM;
static constexpr bool Q_ROW_VEC_OK =
    (TQ_VEC_SIZE_R == 0) || (((HEAD_DIM_V + TAIL_DIM) % VEC_SIZE) == 0);
static_assert(TQ_VEC_SIZE_R == 0
                  || (TAIL_DIM > HEAD_DIM_R - BDX && TAIL_DIM <= HEAD_DIM_R),
              "TQ_VEC_SIZE_R must be ceil(TQ_TAIL_DIM / 32)");
// A raw bypass head's tail sits in the final physical warp tile
// (resolve_bypass_vec_size). A codec head narrower than its tile is an exact
// head (tkv.core.EXACT_HEAD_DIMS): stored at its own width in whole lane
// slices of the next power of two, with no ring, no fused Q rotation and no
// OSCAR fusion (each of those reads or writes the full tile).
static_assert(LOGICAL_HEAD_DIM == HEAD_DIM_V
                  || (TQ_COMPILE_CODEC == 0 && LOGICAL_HEAD_DIM > HEAD_DIM_V - BDX
                      && LOGICAL_HEAD_DIM < HEAD_DIM_V)
                  || (TQ_COMPILE_BYPASS == 0 && LOGICAL_HEAD_DIM > HEAD_DIM_V / 2
                      && LOGICAL_HEAD_DIM < HEAD_DIM_V && LOGICAL_HEAD_DIM % VEC_SIZE == 0),
              "logical head_dim must occupy the final physical warp tile (bypass) "
              "or whole lane slices past half of it (an exact codec head)");
static_assert(LOGICAL_HEAD_DIM == HEAD_DIM_V || TQ_COMPILE_CODEC == 0
                  || (TQ_RING == 0 && TQ_FUSE_Q_ROT == 0 && TQ_FUSE_OSCAR_Q == 0
                      && TQ_FUSE_OSCAR_OUT == 0),
              "an exact codec head runs without the ring, the fused Q rotation and "
              "OSCAR fusion");
static_assert(TQ_VEC_SIZE_R == 0 || TQ_FUSE_Q_ROT == 0,
              "the fused Q-rotation prologue and the score tail are "
              "mutually exclusive: a tail-carrying shape rotates Q on "
              "the host");
static constexpr int K_BIT_WIDTH = TQ_K_BIT_WIDTH;
static constexpr int V_BIT_WIDTH = TQ_V_BIT_WIDTH;
// Per-side centroid-table sizing in SMEM WORDS — the unit `codec_smem` is
// indexed in, and the offset the V-side table starts at (VQ_MODE_K /
// VQ_MODE_V compile defaults live in _turbo_attn_decode_core.cuh). A vq2 side occupies
// 4**BW words because it packs each (x,y) pair into one __half2 word on the
// way in; a scalar side occupies (1<<BW) fp32 Lloyd centroids. Both sides
// read the one sizing helper the Loader's own `codec_smem_floats` reads, so
// the offset here cannot disagree with the allocation the host made.
static constexpr int N_K_CENT =
    tq_cent_smem_floats<K_BIT_WIDTH, (VQ_MODE_K != 0)>();
static constexpr int N_V_CENT =
    tq_cent_smem_floats<V_BIT_WIDTH, (VQ_MODE_V != 0)>();
// Decoupled from BDY*BDZ via the TQ_TILE_TOKENS define — autotuned per
// (fingerprint, batch) cell. Candidate set {4, 8, 16}; at TT == BDY
// the cooperative-load loop runs exactly once.
static constexpr int TILE_TOKENS = TQ_TILE_TOKENS;
static constexpr int SMEM_PAD_FLOATS = 0;
static constexpr bool EMIT_AGING_SCORES = (TQ_EMIT_AGING_SCORES != 0);
static constexpr bool EMIT_LSE = (TQ_EMIT_LSE != 0);
// Verify rows per CTA (see TQ_MTP_ROW_TILE). The aging-score emit sums
// Q.K over ALL rows of the block into one gmem slot per key, so a
// row-split grid would race on it: that build pins the tile to the full
// block. The head_dim 512 tensor-core verify (tq_verify_mma_wide_on, which
// kTqWideVerifyBuild mirrors from the defines) writes each row's scores to
// a buffer of its own and sums them in a second step, so its rows tile.
#ifndef TQ_DECODE_MMA
#define TQ_DECODE_MMA 0
#endif
static constexpr bool kTqWideVerifyBuild =
    TQ_DECODE_MMA != 0 && TQ_VEC_SIZE == 16 && TQ_RING == 0 && TQ_VEC_SIZE_R == 0
    && TQ_BLOCK_M > 1 && TQ_GQA_RATIO >= 1 && TQ_GQA_RATIO <= 16;
static constexpr int MTP_ROW_TILE =
    ((TQ_EMIT_AGING_SCORES != 0 && !kTqWideVerifyBuild) || TQ_MTP_ROW_TILE <= 0
     || TQ_MTP_ROW_TILE > TQ_BLOCK_M) ? TQ_BLOCK_M : TQ_MTP_ROW_TILE;
static_assert(TQ_BLOCK_M % MTP_ROW_TILE == 0,
              "TQ_MTP_ROW_TILE must divide TQ_BLOCK_M");
// Tuning axis for the MTP phase-2 reduce (see TQ_REDUCE_NWARPS note).
static constexpr int REDUCE_NWARPS = TQ_REDUCE_NWARPS;
static_assert((REDUCE_NWARPS & (REDUCE_NWARPS - 1)) == 0,
              "TQ_REDUCE_NWARPS must be a power of two");

// Query heads per warp of the single-token split-K kernel for `Loader`.
// Several heads per warp run only on the reduce-scatter score path (a
// tile-softmax loader over the SMEM tile, no aging emit, no score tail):
// that path reduces every (head, token) dot with the same butterfly
// whichever lane keeps it, so the heads a warp shares reproduce the
// one-head-per-warp floats bit for bit. Every other build takes 1.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_hpw()
{
    constexpr int h = TQ_DECODE_HPW;
    static_assert(h == 1 || h == 2 || h == 4, "TQ_DECODE_HPW must be 1, 2 or 4");
    return (h > 1 && Loader::tile_softmax && !EMIT_AGING_SCORES
            && TQ_VEC_SIZE_R == 0
            && BDY % h == 0
            && TILE_TOKENS <= BDX && (TILE_TOKENS & (TILE_TOKENS - 1)) == 0)
        ? h : 1;
}
#include "_turbo_attn_decode_mma.cuh"
#include "_turbo_attn_mma_latent.cuh"
#include "_turbo_attn_decode_streamk.cuh"
static_assert(kTqWideVerifyBuild == tq_verify_mma_wide_on<TkvDecodeLoader>(),
              "MTP_ROW_TILE's wide-verify rule must name exactly the wide verify builds");

// Threads per CTA of the single-token split-K kernel for `Loader`.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_block_size()
{
    if constexpr (tq_decode_mma_on<Loader>()) return BDX * tq_decode_mma_warps<Loader>();
    if constexpr (tq_decode_latent_mma_on<Loader>()) return BDX * TqLatentMma<1>::kW;
    return BDX * (BDY / tq_decode_hpw<Loader>()) * BDZ;
}
// The single-token kernel's minimum-blocks hint for `Loader`. The
// tensor-core body's CTA is 1-8 warps, so a hint sized for one warp per
// query head says nothing there; its hinted builds target
// tq_mma::kHintWarps resident warps instead.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_min_blocks()
{
    if constexpr (tq_decode_mma_on<Loader>()) {
        // Only the codec body at head_dim <= 256 has registers to trade; the
        // bf16 bypass body and the wide body spill under any hint.
        if constexpr (!std::is_same_v<Loader, TkvDecodeLoader> || tq_decode_mma_wide_on<Loader>())
            return 1;
#if defined(TQ_RING_MINB)
        // A ring build's hint is already in blocks of THIS CTA: the host read
        // it off the ring-free build's registers at the same warps per CTA.
        // Re-deriving it from kHintWarps would hold an unhinted ring-free
        // build's ring sibling to the hinted register budget, and spill.
        return TQ_RING_MINB;
#else
        return TQ_DECODE_MINB_BASE > 1 ? tq_mma::kHintWarps / tq_decode_mma_warps<Loader>() : 1;
#endif
    }
    if constexpr (tq_decode_latent_mma_on<Loader>()) return TqLatentMma<1>::min_blocks();
    return TQ_DECODE_MINB_BASE;
}
// Dynamic SMEM ahead of the codec tables of the single-token kernel for
// `Loader`: the K/V tile, or the tensor-core body's per-warp sub-tiles.
template <typename Loader>
__host__ __device__ constexpr int tq_decode_kv_smem_bytes()
{
    if constexpr (tq_decode_mma_on<Loader>()) return tq_decode_mma_kv_bytes<Loader>();
    return (Loader::v_aliases_k ? 1 : 2) * TILE_TOKENS * (HEAD_DIM_V + SMEM_PAD_FLOATS)
         * (int)sizeof(typename Loader::SmemDtype);
}


#if TQ_VEC_SIZE_R > 0
// LDS read of one lane's VEC_R bf16 score-tail values, converted to
// fp32. Kept local to this TU (and to the TQ_VEC_SIZE_R > 0 builds) so
// the tail policy cannot perturb the codegen of any shape that does not
// use it. The tail row base is `TILE_TOKENS`-strided at width
// `VEC_R * 32`, so lane tx's slice is `VEC_R * 2`-byte aligned.
template <int VEC>
__device__ __forceinline__ void tq_load_smem_tail(
    float (&dst)[VEC], const __nv_bfloat16* smem_row, int tx)
{
    const __nv_bfloat16* base = smem_row + tx * VEC;
    if constexpr (VEC == 2) {
        uint32_t packed = *reinterpret_cast<const uint32_t*>(base);
        const __nv_bfloat16* p = reinterpret_cast<const __nv_bfloat16*>(&packed);
        dst[0] = __bfloat162float(p[0]);
        dst[1] = __bfloat162float(p[1]);
    } else if constexpr (VEC == 4) {
        uint2 packed = *reinterpret_cast<const uint2*>(base);
        const __nv_bfloat16* p = reinterpret_cast<const __nv_bfloat16*>(&packed);
        #pragma unroll
        for (int i = 0; i < 4; ++i) dst[i] = __bfloat162float(p[i]);
    } else if constexpr (VEC == 8) {
        uint4 packed = *reinterpret_cast<const uint4*>(base);
        const __nv_bfloat16* p = reinterpret_cast<const __nv_bfloat16*>(&packed);
        #pragma unroll
        for (int i = 0; i < 8; ++i) dst[i] = __bfloat162float(p[i]);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) dst[i] = __bfloat162float(base[i]);
    }
}

// LDG of one lane's slice of the Q score-tail. `row` is the tail base of
// the Q row (past HEAD_DIM_V). Past D_R the lane takes a zero instead of
// reading the next head's Q, which pairs with the zero the Loader stages
// in the matching SMEM slot.
template <int VEC, int D_R, typename Elem>
__device__ __forceinline__ void tq_load_gmem_q_tail(
    float (&dst)[VEC], const Elem* __restrict__ row, int tx)
{
    if constexpr (D_R == VEC * 32) {
        tq_load_gmem_elem_vec<VEC>(dst, row + tx * VEC);
    } else {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            const int d = tx * VEC + i;
            dst[i] = (d < D_R) ? tq_elem2float(row[d]) : 0.0f;
        }
    }
}
#endif  // TQ_VEC_SIZE_R > 0


// ════════════════════════════════════════════════════════════════════
// Range policies. Each returns `[scan_lo, scan_hi)` — the absolute
// token range the WHOLE GRID covers. The per-CTA slice is
// `[split_start, split_end) = clip([scan_lo + s*tps, ...), scan_hi)`
// where `tps = ceil((scan_hi - scan_lo) / num_splits)`.
//
// ── SWA scan_lo widening for MTP composability ────────────────────────
// For single-token decode the SWA loop start can hoist to
// `scan_lo = max(0, seq_len - sw)` because the one output row's window
// ends at seq_len. MTP has M output rows with causal upper bounds
// spanning [base_causal, seq_len) where `base_causal = seq_len - M + 1`;
// the EARLIEST row's window starts at `max(0, base_causal - sw)`, which
// is M-1 tokens earlier than `max(0, seq_len - sw)`. Using the
// single-token lower bound would skip the leftmost (M-1) tokens of row
// 0's window, breaking MTP × SWA composition.
//
// So the SWA scan_lo takes a `base_causal` arg: `seq_len - M + 1` for
// MTP and `seq_len` for single-token. FullAttention ignores it.
//
// FullAttention: scan_lo = 0, scan_hi = seq_len. SWA is then a
// per-iter predicate (`abs_t >= row_lo_for(causal_r, sw)`) per output
// row.
//
// SWA: scan_lo = max(0, base_causal - sw), scan_hi = seq_len. The
// loop start is bounded to scan_lo so we don't dequant the prefix
// outside ANY row's window. Per-row windows still need the per-row
// `row_lo_for(causal_r, sw)` mask in the kernel body because rows >0
// have a HIGHER row_lo than row 0.
// ════════════════════════════════════════════════════════════════════
struct RangePolicy_FullAttention {
    // Unified scan_lo for single-token decode: when sliding_window == 0,
    // scan_lo returns 0; when sliding_window > 0, it hoists the window start
    // before the K-loop with zero per-iter mask.
    // row_lo_for stays compile-time 0 so full-attention MTP verify decode
    // pays zero register/spill overhead; SWA MTP verify dispatches to the
    // sibling RangePolicy_SWA entry point in the same .so (meta ABI 10).
    static constexpr bool needs_window_mask = false;

    __device__ __forceinline__ static int scan_lo(
        int /*seq_len*/, int sw, int base_causal)
    {
        return (sw > 0) ? max(0, base_causal - sw) : 0;
    }
    __device__ __forceinline__ static int scan_lo_mtp(
        int /*seq_len*/, int /*sw*/, int /*base_causal*/)
    {
        return 0;
    }
    __device__ __forceinline__ static int scan_hi(int seq_len, int /*sw*/) {
        return seq_len;
    }
    __device__ __forceinline__ static int row_lo_for(
        int /*causal_r*/, int /*sw*/)
    {
        return 0;
    }
};

struct RangePolicy_SWA {
    // SWA bounds the GRID scan range to the union of per-row windows
    // (`base_causal - sw` is the leftmost row's lower bound). For the
    // single-token kernel this is `max(0, seq_len - sw)` (caller passes
    // base_causal = seq_len). For MTP the kernel body still needs the
    // per-row mask because rows >0 have HIGHER row_lo than row 0.
    static constexpr bool needs_window_mask = false;

    __device__ __forceinline__ static int scan_lo(
        int /*seq_len*/, int sw, int base_causal)
    {
        return (sw > 0) ? max(0, base_causal - sw) : 0;
    }
    __device__ __forceinline__ static int scan_lo_mtp(
        int seq_len, int sw, int base_causal)
    {
        return scan_lo(seq_len, sw, base_causal);
    }
    __device__ __forceinline__ static int scan_hi(int seq_len, int /*sw*/) {
        return seq_len;
    }
    // Per-row lower bound: row r's window is [max(0, causal_r - sw), causal_r).
    __device__ __forceinline__ static int row_lo_for(
        int causal_r, int sw)
    {
        return (sw > 0) ? max(0, causal_r - sw) : 0;
    }
};


// ════════════════════════════════════════════════════════════════════
// Output policies. Encode register-state replication factor M, the
// Q-load offset, the partial-write offset, and the per-row causal
// upper bound for MTP.
//
// SingleToken: M=1, q strides (q_stride_n, q_stride_h), partial
// strides (partial_stride_batch, partial_stride_split,
// partial_stride_head). Per-row causal upper = seq_len.
//
// MTP<M_TOTAL, ROW_TILE>: M_TOTAL=block_m (compile-time; the host accepts 2.._MTP_BLOCK_M_HARD_MAX = 12) is the
// verify block's row count and sets every row's causal bound; ROW_TILE
// is how many of those rows one CTA carries in registers, so the grid
// gains a M_TOTAL / ROW_TILE row-group axis. q gains a row stride
// (q_stride_seq, q_stride_tok, q_stride_h). partial gains a row
// stride (partial_stride_batch, partial_stride_split,
// partial_stride_row, partial_stride_head). Per-row causal upper =
// seq_len - M_TOTAL + 1 + r, with r the BLOCK-ABSOLUTE row index.
// ════════════════════════════════════════════════════════════════════
struct OutputPolicy_SingleToken {
    static constexpr int M = 1;
    __device__ __forceinline__ static int causal_for_row(
        int seq_len, int /*r*/)
    {
        return seq_len;
    }
};

template <int BLOCK_M_TMPL, int ROW_TILE = BLOCK_M_TMPL>
struct OutputPolicy_MTP {
    // Rows of per-CTA register state.
    static constexpr int M = ROW_TILE;
    // Rows in the verify block.
    static constexpr int M_TOTAL = BLOCK_M_TMPL;
    static constexpr int NUM_ROW_GROUPS = BLOCK_M_TMPL / ROW_TILE;
    static_assert(BLOCK_M_TMPL % ROW_TILE == 0,
                  "ROW_TILE must divide BLOCK_M");
    __device__ __forceinline__ static int causal_for_row(
        int seq_len, int r)
    {
        // block_causal = seq_len - M_TOTAL + 1; per-row upper for the
        // block-absolute row r = block_causal + r.
        return seq_len - M_TOTAL + 1 + r;
    }
};


// ════════════════════════════════════════════════════════════════════
// Helper: write a "null" LSE entry (m = -inf, d = 0) for a split that
// doesn't contribute. Phase-2 reduce skips d==0 splits.
//
// Split-buffer layout (gmem-sector): the
// phase-1 partial-O and partial-LSE live in separate tensors. The O
// buffer's row stride is exactly head_dim fp32 (a multiple of the 32 B
// sector), so warp-wide STG.E.32 writes land on sector boundaries with
// zero excess. m/d ride in a tiny 2-fp32-per-row LSE buffer touched
// only by tx == 0 (negligible transmitted-byte share).
//
// MTP variant: per-row LSE write (M rows × 2 fp32). Null-split case
// never touches partial_o, only partial_lse.
// ════════════════════════════════════════════════════════════════════
__device__ __forceinline__ void tq_unified_write_null_partial_lse_st(
    float* partial_lse, int batch_idx, int split_idx,
    int lse_stride_batch, int lse_stride_split,
    int lse_stride_head, int qo_head_idx, int tx)
{
    if (tx != 0) return;
    int loff = batch_idx * lse_stride_batch
             + split_idx * lse_stride_split
             + qo_head_idx * lse_stride_head;
    partial_lse[loff + 0] = -1e30f;
    partial_lse[loff + 1] = 0.0f;
}

template <int M>
__device__ __forceinline__ void tq_unified_write_null_partial_lse_mtp(
    float* partial_lse, int batch_idx, int split_idx,
    int lse_stride_batch, int lse_stride_split,
    int lse_stride_row, int lse_stride_head,
    int qo_head_idx, int tx, int row_base)
{
    if (tx != 0) return;
    #pragma unroll
    for (int r = 0; r < M; ++r) {
        int loff = batch_idx * lse_stride_batch
                 + split_idx * lse_stride_split
                 + (row_base + r) * lse_stride_row
                 + qo_head_idx * lse_stride_head;
        partial_lse[loff + 0] = -1e30f;
        partial_lse[loff + 1] = 0.0f;
    }
}

#ifndef TQ_DEVICE_ONLY
// One OSCAR rotation (tq_oscar_rotate_rows_kernel, _oscar_rotate.cuh) of
// `n_outer` rows of `num_heads` heads.
template <int D>
static void tq_launch_oscar_rotate_rows(
    const __nv_bfloat16* x, TqOscarRowAddr x_addr,
    const __nv_bfloat16* mats,
    __nv_bfloat16* y, TqOscarRowAddr y_addr,
    int n_outer, int num_heads, int x_logical, int y_logical,
    cudaStream_t stream, int mat_group = 1)
{
    TqOscarProblems ps{};
    ps.p[0] = TqOscarProblem{x, x_addr, mats, y, y_addr, num_heads, x_logical, y_logical,
                             mat_group};
    ps.count = 1;
    TORCH_CHECK(tq_launch_oscar_rotate<D>(ps, n_outer, stream),
                "OSCAR matrix must be 16-byte aligned");
}
#endif  // TQ_DEVICE_ONLY


// One step of the split-K merge: fold a split's (m_s, d_s, o_s) into the
// running (m, d, o). The contraction is spelled out so no build can pick
// the other operand pair: the split walk and the warp merge below compiled to
// this one, and the pipelined walk must keep their bits.
template <int N>
__device__ __forceinline__ void tq_split_merge_step(
    float& m_acc, float& d_acc, float (&o_acc)[N], float m_s, float d_s, const float (&o_s)[N])
{
    const float m_prev = m_acc;
    m_acc = fmaxf(m_acc, m_s);
    const float scale_prev = __expf(m_prev - m_acc);
    const float scale_s = __expf(m_s - m_acc);
    d_acc = fmaf(d_acc, scale_prev, d_s * scale_s);
    #pragma unroll
    for (int i = 0; i < N; ++i) o_acc[i] = fmaf(o_acc[i], scale_prev, o_s[i] * scale_s);
}

// A one-split launch's output, written by the attend CTA itself in place of
// the split reduce (tq_splitk_reduce_kernel_split): the reduce's arithmetic
// for one split, op for op (the walk's merge step and the warp merge's, each
// from the empty state and skipping d == 0, then the sink, 1 / d and the
// cast), so the bits are the reduce's. Reads back this CTA's own partial rows
// (visible after the caller's __syncthreads); warp w owns heads w, w + nw, ...
// The rows were written by this kernel, so they are read through L2 (ld.cg),
// never the non-coherent read-only path. Not inlined: it runs once per CTA
// after the walk, and inlined it moves the walk's register allocation.
__device__ __noinline__ void tq_single_split_finalize(
    const float* partial_o, int o_off, int o_stride_head,
    const float* partial_lse, int lse_off, int lse_stride_head,
    int n_heads, int qo_head0, int batch_idx,
    TqIoDtype* __restrict__ o, int o_stride_n, int o_stride_h,
    TqSink attn_sink,
    float* __restrict__ lse_out, int lse_stride_n,
    const TqIoDtype* __restrict__ out_gate = nullptr, int out_gate_stride = 0)
{
    const int tx = threadIdx.x;
    const int nw = blockDim.y * blockDim.z;
    for (int h = threadIdx.y + threadIdx.z * blockDim.y; h < n_heads; h += nw) {
        const float m_s = __ldcg(partial_lse + lse_off + h * lse_stride_head + 0);
        const float d_s = __ldcg(partial_lse + lse_off + h * lse_stride_head + 1);
        float o_s[VEC_SIZE];
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) o_s[i] = __ldcg(partial_o + o_off + h * o_stride_head + i * BDX + tx);
        float m_w = -1e30f, d_w = 0.0f, o_w[VEC_SIZE];
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) o_w[i] = 0.0f;
        if (d_s != 0.0f) tq_split_merge_step(m_w, d_w, o_w, m_s, d_s, o_s);
        float m_m = -1e30f, d_m = 0.0f, o_m[VEC_SIZE];
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) o_m[i] = 0.0f;
        if (d_w != 0.0f) tq_split_merge_step(m_m, d_m, o_m, m_w, d_w, o_w);
        const int qo_head = qo_head0 + h;
        tq_apply_attn_sink(d_m, m_m, attn_sink, batch_idx, qo_head);
        float inv_d = (d_m > 0.0f) ? (1.0f / d_m) : 0.0f;
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) {
            const int d = tx * VEC_SIZE + i;
            if (TQ_FUSE_OSCAR_OUT || d < LOGICAL_HEAD_DIM) {
                float val = o_m[i] * inv_d;
                if (out_gate != nullptr) {
                    const float g = tq_elem2float(
                        out_gate[(long long)batch_idx * out_gate_stride + qo_head * LOGICAL_HEAD_DIM + d]);
                    val /= (1.0f + __expf(-g));
                }
                o[batch_idx * o_stride_n + qo_head * o_stride_h + d] =
                    tq_float2elem<TqIoDtype>(val);
            }
        }
        if (lse_out != nullptr && tx == 0)
            lse_out[batch_idx * lse_stride_n + qo_head] =
                (d_m > 0.0f) ? (m_m + __logf(d_m)) : -INFINITY;
    }
}

// Merge slots slot0 .. slot0 + n - 1 of one head into (m, d, o) in the split
// reduce's order (tq_splitk_reduce_kernel_split: eight warps, warp v folding
// slots v, v + 8, ... into the empty state, the warps' states then folded in
// order, every step skipping d == 0), so the bits are the reduce's. `ld(s,
// m, d, o)` loads slot s. Loads are issued ahead of the merges they feed: a
// batch of all n slots when n <= 8 (then warp v holds slot v alone), else
// each warp's slots, four at a time.
template <int VEC, typename Ld>
__device__ __forceinline__ void tq_merge_slots_in_reduce_order(
    int slot0, int n, float& m_m, float& d_m, float (&o_m)[VEC], Ld&& ld)
{
    constexpr int kRedWarps = 8;  // tq_splitk_reduce_kernel_split's NWARPS
    m_m = -1e30f;
    d_m = 0.0f;
    #pragma unroll
    for (int i = 0; i < VEC; ++i) o_m[i] = 0.0f;
    auto fold = [&](float m_s, float d_s, const float (&o_s)[VEC], float& m_w, float& d_w,
                    float (&o_w)[VEC]) {
        if (d_s != 0.0f) tq_split_merge_step(m_w, d_w, o_w, m_s, d_s, o_s);
    };
    if (n <= kRedWarps) {
        float pm[kRedWarps], pd[kRedWarps], po[kRedWarps][VEC];
        #pragma unroll
        for (int v = 0; v < kRedWarps; ++v) {
            pm[v] = -1e30f;
            pd[v] = 0.0f;
            if (v < n) ld(slot0 + v, pm[v], pd[v], po[v]);
        }
        #pragma unroll
        for (int v = 0; v < kRedWarps; ++v) {
            float m_w = -1e30f, d_w = 0.0f, o_w[VEC];
            #pragma unroll
            for (int i = 0; i < VEC; ++i) o_w[i] = 0.0f;
            fold(pm[v], pd[v], po[v], m_w, d_w, o_w);
            if (d_w != 0.0f) tq_split_merge_step(m_m, d_m, o_m, m_w, d_w, o_w);
        }
        return;
    }
    for (int v = 0; v < kRedWarps; ++v) {
        float m_w = -1e30f, d_w = 0.0f, o_w[VEC];
        #pragma unroll
        for (int i = 0; i < VEC; ++i) o_w[i] = 0.0f;
        for (int j0 = v; j0 < n; j0 += 4 * kRedWarps) {
            float pm[4], pd[4], po[4][VEC];
            #pragma unroll
            for (int k = 0; k < 4; ++k) {
                pm[k] = -1e30f;
                pd[k] = 0.0f;
                if (j0 + k * kRedWarps < n) ld(slot0 + j0 + k * kRedWarps, pm[k], pd[k], po[k]);
            }
            #pragma unroll
            for (int k = 0; k < 4; ++k) fold(pm[k], pd[k], po[k], m_w, d_w, o_w);
        }
        if (d_w != 0.0f) tq_split_merge_step(m_m, d_m, o_m, m_w, d_w, o_w);
    }
}

// A planned one-split launch's merge of a sequence's chunks (no reduce is
// launched after it; see the kernel's `plan`): each CTA publishes its partial
// (fence, barrier) and counts itself in `counter`; the CTA that brings the
// count to the chunk count resets it for the next launch and merges the
// chunks, in the reduce's order (tq_merge_slots_in_reduce_order).
__device__ __noinline__ void tq_plan_merge(
    int seq, int slot0, int n, int kvh, int* __restrict__ counter,
    const float* partial_o, int o_stride_split, int o_stride_head,
    const float* partial_lse, int lse_stride_split, int lse_stride_head,
    TqIoDtype* __restrict__ o, int o_stride_n, int o_stride_h,
    TqSink attn_sink,
    float* __restrict__ lse_out, int lse_stride_n,
    const TqIoDtype* __restrict__ out_gate = nullptr, int out_gate_stride = 0)
{
    __shared__ int s_last;
    const int tid = threadIdx.x + blockDim.x * (threadIdx.y + blockDim.y * threadIdx.z);
    __syncthreads();
    if (tid == 0) {
        int prev;
#if __CUDA_ARCH__ >= 700
        asm volatile("atom.acq_rel.gpu.global.add.s32 %0, [%1], 1;"
                     : "=r"(prev)
                     : "l"(counter)
                     : "memory");
#else
        __threadfence();
        prev = atomicAdd(counter, 1);
#endif
        const int last = (prev == n - 1);
        if (last) atomicExch(counter, 0);
        s_last = last;
    }
    __syncthreads();
    if (!s_last) return;
#if __CUDA_ARCH__ < 700
    __threadfence();
#endif
    const int tx = threadIdx.x;
    const int nw = blockDim.y * blockDim.z;
    for (int h = threadIdx.y + threadIdx.z * blockDim.y; h < BDY; h += nw) {
        const int qo_head = kvh * BDY + h;
        const float* lse_h = partial_lse + qo_head * lse_stride_head;
        const float* o_h = partial_o + qo_head * o_stride_head + tx;
        float m_m, d_m, o_m[VEC_SIZE];
        tq_merge_slots_in_reduce_order<VEC_SIZE>(
            slot0, n, m_m, d_m, o_m, [&](int sl, float& m, float& d, float (&ov)[VEC_SIZE]) {
                m = __ldcg(lse_h + sl * lse_stride_split + 0);
                d = __ldcg(lse_h + sl * lse_stride_split + 1);
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i) ov[i] = __ldcg(o_h + sl * o_stride_split + i * BDX);
            });
        tq_apply_attn_sink(d_m, m_m, attn_sink, seq, qo_head);
        const float inv_d = (d_m > 0.0f) ? (1.0f / d_m) : 0.0f;
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) {
            const int dd = tx * VEC_SIZE + i;
            if (TQ_FUSE_OSCAR_OUT || dd < LOGICAL_HEAD_DIM) {
                float val = o_m[i] * inv_d;
                if (out_gate != nullptr) {
                    const float g = tq_elem2float(
                        out_gate[(long long)seq * out_gate_stride + qo_head * LOGICAL_HEAD_DIM + dd]);
                    val /= (1.0f + __expf(-g));
                }
                o[seq * o_stride_n + qo_head * o_stride_h + dd] = tq_float2elem<TqIoDtype>(val);
            }
        }
        if (lse_out != nullptr && tx == 0)
            lse_out[seq * lse_stride_n + qo_head] = (d_m > 0.0f) ? (m_m + __logf(d_m)) : -INFINITY;
    }
}

// Whether a one-split launch of Loader ends in a body that calls the
// kernel's finish() (the tensor-core bodies, in the kernel's branch order).
template <typename Loader>
__host__ __device__ constexpr bool tq_decode_single_split_final()
{
#if TQ_VEC_SIZE_R == 0
    return tq_decode_mma_sliced<Loader>()
        || (!tq_decode_latent_mma_on<Loader>()
            && (tq_decode_mma_wide_on<Loader>() || tq_decode_mma_on<Loader>()));
#else
    return false;
#endif
}

// ════════════════════════════════════════════════════════════════════
// Phase 1 unified split-K kernel (BLOCK_M=1; SingleToken OutputPolicy).
// ════════════════════════════════════════════════════════════════════
#ifndef TQ_PDL_ENTER_DEFINED
#define TQ_PDL_ENTER_DEFINED
__device__ __forceinline__ void tq_pdl_enter()
{
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 900
    asm volatile("griddepcontrol.wait;" ::: "memory");
    asm volatile("griddepcontrol.launch_dependents;" ::: "memory");
#endif
}
#endif

template <typename Loader, typename RangePolicy>
__global__ void __launch_bounds__(tq_decode_block_size<Loader>(), tq_decode_min_blocks<Loader>())
tq_decode_unified_splitk_kernel(
    const TqIoDtype* __restrict__ q,
    const uint8_t*       __restrict__ cache,
    typename Loader::LoaderTensors loader_tensors,
    const int32_t*       __restrict__ page_indices,
    const int32_t*       __restrict__ page_indptr,
    const int32_t*       __restrict__ last_page_len,
    // Split phase-1 scratch (gmem-sector R3): O is dense (B,S,H,D) fp32
    // with row stride = head_dim (sector-aligned); LSE is (B,S,H,2)
    // fp32 written by tx == 0 only. See header note on
    // ``tq_unified_write_null_partial_lse_st``.
    float*               __restrict__ partial_o,
    float*               __restrict__ partial_lse,
    const int64_t token_stride, const int64_t page_stride,
    const int num_kv_heads, const int head_dim, const int page_size,
    const int q_stride_n, const int q_stride_h,
    const int num_splits,
    // O strides (in fp32 elements). row stride = head_dim by construction.
    const int o_stride_batch, const int o_stride_split,
    const int o_stride_head,
    // LSE strides (in fp32 elements). row stride = 2.
    const int lse_stride_batch, const int lse_stride_split,
    const int lse_stride_head,
    const int sliding_window,
    float*         __restrict__ aging_scores_out,
    const int aging_window_start,
    const int w_track,
    const int num_qo_heads,
    const float*  __restrict__ q_prescale,
    // One-split finish, sink and work list: see TqFinal (zero: partials only, no work list).
    TqFinal fin = TqFinal{nullptr, 0, 0, TqSink{nullptr, 0}, nullptr, 0, nullptr, 0, nullptr, 0}
#if TQ_ALIBI
    // Per-local-query-head ALiBi slopes (fp32).
    , const float* __restrict__ alibi_slopes = nullptr
#endif
#if TQ_RELBIAS
    // The relative bias (see _turbo_attn_score_mod.cuh): the factors [T, H, 16], the
    // table [16, E], E and the factors' row stride in floats.
    , const float* __restrict__ rb_r = nullptr, const float* __restrict__ rb_p = nullptr,
    const int rb_e = 0, const int rb_row = 0
#endif
    )
{
    using OutputPolicy = OutputPolicy_SingleToken;
    TqIoDtype* const __restrict__ final_o = fin.o;
    const int final_o_stride_n = fin.o_stride_n, final_o_stride_h = fin.o_stride_h;
    const TqSink final_attn_sink = fin.sink;
    float* const __restrict__ final_lse = fin.lse;
    const int final_lse_stride_n = fin.lse_stride_n;
    const int4* const __restrict__ plan = fin.plan;
    const int plan_rows = fin.plan_rows;
    int* const __restrict__ plan_counter = fin.plan_counter;
    // Warp ty owns query heads ty * kHpw .. ty * kHpw + kHpw - 1 of its KV
    // head; kWarps warps stage and walk each tile (see tq_decode_hpw).
    constexpr int kHpw = tq_decode_hpw<Loader>();
    constexpr int kWarps = BDY / kHpw;
    constexpr int kBlock = tq_decode_block_size<Loader>();

    const int bx = blockIdx.x;
    const int tx = threadIdx.x;
    const int ty = threadIdx.y;

    // The unplanned coordinates are computed whatever the launch, and a plan
    // overrides them: a branch around the unplanned path cost a one-sequence
    // launch 0.4-0.5 us/layer (4090, 1x2048 .. 1x8192).
    // Pre-wait before tq_pdl_enter(): step metadata (plan, page_indptr,
    // last_page_len) is independent of the preceding kernel (e.g. prepare)
    // so its latency hides under the predecessor's tail on sm_90+.
    int split_idx = bx % num_splits;
    int kv_head_idx = (bx / num_splits) % num_kv_heads;
    int batch_idx = (bx / num_splits) / num_kv_heads;
    int plan_chunks = 0, plan_p_start = 0, plan_len = 0;
    if (plan != nullptr) {
        kv_head_idx = bx % num_kv_heads;
        const int4 it = plan[bx / num_kv_heads];
        if (it.x < 0) return;
        batch_idx = it.x & 0xffff;
        split_idx = it.x >> 16;
        plan_chunks = it.y;
        plan_p_start = it.z;
        plan_len = it.w;
    }
    int p_start = plan_p_start, seq_len = plan_len;
    if (plan == nullptr) {
        p_start = page_indptr[batch_idx];
        const int p_end = page_indptr[batch_idx + 1];
        const int lpl = last_page_len[batch_idx];
        const int num_pages = p_end - p_start;
        seq_len = (num_pages > 0) ? (num_pages - 1) * page_size + lpl : 0;
    }
    tq_pdl_enter();
    // Where this CTA's partial goes: (batch, split), or the plan's slot.
    const int slot_b = plan != nullptr ? 0 : batch_idx;
    const int slot_s = plan != nullptr ? bx / num_kv_heads : split_idx;
    const int qo_head0 = kv_head_idx * BDY + ty * kHpw;
    // A one-split launch's output (tq_single_split_finalize / tq_plan_merge),
    // after the tensor-core body's partial stores. The CTA's coordinates are
    // read again here (volatile, split 0 of 1), so none is live across the walk.
    auto finish = [&]() {
        if (final_o == nullptr) return;
        if (plan != nullptr) {
            // A planned one-split launch (the only planned launch given
            // final_o): a sequence of one chunk is finished by its CTA, the
            // rest by the last of their CTAs.
            unsigned bp;
            asm volatile("mov.u32 %0, %%ctaid.x;" : "=r"(bp));
            const int w = (int)bp / num_kv_heads;
            const int4 it = plan[w];
            if (it.y != 1) {
                if (plan_counter != nullptr) {
                    const int seq = it.x & 0xffff;
                    const int slot0 = w - (it.x >> 16);
                    tq_plan_merge(seq, slot0, it.y, (int)bp % num_kv_heads,
                                  plan_counter + seq * num_kv_heads + (int)bp % num_kv_heads,
                                  partial_o, o_stride_split, o_stride_head, partial_lse,
                                  lse_stride_split, lse_stride_head, final_o, final_o_stride_n,
                                  final_o_stride_h, final_attn_sink, final_lse,
                                  final_lse_stride_n, fin.out_gate, fin.out_gate_stride);
                }
                return;
            }
            __syncthreads();
            const int h0 = ((int)bp % num_kv_heads) * BDY;
            tq_single_split_finalize(
                partial_o, w * o_stride_split + h0 * o_stride_head, o_stride_head,
                partial_lse, w * lse_stride_split + h0 * lse_stride_head, lse_stride_head,
                BDY, h0, it.x & 0xffff, final_o, final_o_stride_n, final_o_stride_h,
                final_attn_sink, final_lse, final_lse_stride_n,
                fin.out_gate, fin.out_gate_stride);
            return;
        }
        __syncthreads();
        unsigned b;
        asm volatile("mov.u32 %0, %%ctaid.x;" : "=r"(b));
        const int bi = (int)b / num_kv_heads;
        const int h0 = ((int)b % num_kv_heads) * BDY;
        tq_single_split_finalize(
            partial_o, bi * o_stride_batch + h0 * o_stride_head, o_stride_head,
            partial_lse, bi * lse_stride_batch + h0 * lse_stride_head, lse_stride_head,
            BDY, h0, bi, final_o, final_o_stride_n, final_o_stride_h,
            final_attn_sink, final_lse, final_lse_stride_n,
            fin.out_gate, fin.out_gate_stride);
    };

    // The narrow tensor-core body stages the codec tables itself, after its
    // first loads are in flight (see tq_decode_mma_split's prep), and takes
    // its sequence-independent loads here, ahead of the page-table reads
    // below (see TqMmaEarly).
    // (The head-dim-sliced walk does both itself.)
    constexpr bool kPrepInBody =
#if TQ_VEC_SIZE_R == 0
        tq_decode_mma_on<Loader>() && !tq_decode_mma_wide_on<Loader>()
        && !tq_decode_latent_mma_on<Loader>();
#else
        false;
#endif
    constexpr bool kEarly = kPrepInBody && !tq_decode_mma_sliced<Loader>();
    TqMmaEarly<Loader> early;
    if constexpr (kEarly)
        tq_decode_mma_early_load<Loader>(
            early, q, batch_idx * q_stride_n + kv_head_idx * BDY * q_stride_h, q_stride_h,
            loader_tensors, ty * BDX + tx, kBlock, q_prescale);

    const bool has_sliding = (sliding_window > 0);
    const int sliding_lo = has_sliding ? max(0, seq_len - sliding_window) : 0;
    // The query is the sequence's last token.
#if TQ_RELBIAS
    const TqScoreMod sm0{nullptr, 0, rb_r, rb_p, rb_e, rb_row};
#elif TQ_ALIBI
    const TqScoreMod sm0{alibi_slopes, 0, nullptr, nullptr, 0, 0};
#else
    const TqScoreMod sm0{nullptr, 0, nullptr, nullptr, 0, 0};
#endif
    const TqScoreMod score_mod = tq_score_mod_at(sm0, seq_len - 1, batch_idx);

    // RangePolicy gives the GRID's scan range. Split the range across
    // num_splits CTAs. Single-token: base_causal == seq_len.
    const int base_causal = seq_len;  // OutputPolicy_SingleToken.causal_for_row(0)
    const int scan_lo = RangePolicy::scan_lo(seq_len, sliding_window, base_causal);
    const int scan_hi = RangePolicy::scan_hi(seq_len, sliding_window);
    const int scan_len = scan_hi - scan_lo;

    // The tensor-core body walks whole 16-token sub-tiles per warp, and a
    // split too short to give each warp several of them spends its time in
    // the prologue and merge. A captured decode launches the split count
    // picked for the longest context at every length, so the body sizes
    // its splits from the live length: four sub-tiles per warp, or down to
    // two where four would leave fewer than two CTAs per SM, on 16-token
    // boundaries; the launched CTAs past that are null partials the reduce
    // skips. Every CTA of a launch computes the same count. The wide body
    // (head_dim 512) goes down to one sub-tile per token group: its CTA is a
    // whole SM's warps, so a short context fills the GPU only with splits
    // that short. A sliding window's scan is the window at every context, so
    // its tuned count already fits the live length and floors at one
    // sub-tile per token group.
    // A plan gives each sequence its own count, sized by the split below.
    const int split_cap = plan != nullptr ? plan_chunks : num_splits;
    int eff_splits = split_cap;
    int split_align = 1;
    if constexpr (tq_decode_mma_on<Loader>()) {
        constexpr int kSubTokens = tq_decode_mma_step_tokens<Loader>();
        if (sliding_window > 0) {
            constexpr int kMinTokens = kSubTokens * tq_mma::kMinSubTilesWindow;
            eff_splits = max(1, min(split_cap, (scan_len + kMinTokens - 1) / kMinTokens));
        } else {
            const int by4 = (scan_len + 4 * kSubTokens - 1) / (4 * kSubTokens);
            const int by2 = (scan_len + 2 * kSubTokens - 1) / (2 * kSubTokens);
            unsigned nsm;
            asm("mov.u32 %0, %%nsmid;" : "=r"(nsm));
            // A launch may name the rows its fill is sized for (a verify's
            // rows as sequences size theirs as one sequence's decode).
            const int rows = (plan != nullptr || plan_rows > 0)
                                 ? max(1, plan_rows)
                                 : max(1, (int)gridDim.x / num_splits);
            const int fill = (2 * (int)nsm + rows - 1) / rows;
            const int by1 = (scan_len + kSubTokens - 1) / kSubTokens;
            // Below two sub-tiles per token group only where two would still
            // leave the GPU underfilled (by2 < fill): a short context, whose
            // splits then each walk one sub-tile per warp in parallel instead
            // of two in turn. Wherever by2 fills the GPU the count is the one
            // it always was, so every longer context splits exactly as before.
            eff_splits = by4 >= fill ? by4 : min((VEC_SIZE >= 16 || by2 < fill) ? by1 : by2, fill);
            eff_splits = max(1, min(split_cap, eff_splits));
        }
        split_align = tq_mma::kSub;
    }
    const int tokens_per_split = (scan_len > 0)
        ? ((scan_len + eff_splits - 1) / eff_splits + split_align - 1) / split_align * split_align
        : 0;
    const int split_start = scan_lo + split_idx * tokens_per_split;
    const int split_end = (scan_len > 0)
        ? min(split_start + tokens_per_split, scan_hi) : scan_lo;

    // Splits with no work write a null partial; phase-2 reduce skips
    // d==0 entries.
    const bool is_null = (seq_len == 0) || (scan_len <= 0)
                         || (split_start >= scan_hi)
                         || (split_end <= split_start);

    using SmemDtype = typename Loader::SmemDtype;
    // 128-byte aligned so the tensor-core body's cp.async ring stages keep
    // the same 32-byte phase as the global rows they copy: with a slot row
    // that is 16- but not 32-byte aligned (slot layout version 3), a ring
    // stage at 16 mod 32 made every 16-byte copy its own L2 sector request
    // (ring builds, whose static SMEM put the dynamic base there: +33% L2
    // sectors per row copy, +4 us/layer at 1x131072).
    extern __shared__ __align__(128) uint8_t smem_raw[];
    const int smem_stride = HEAD_DIM_V + SMEM_PAD_FLOATS;
    // One K/V tile when the Loader aliases V onto K (shared-KV / MLA),
    // two otherwise.
    constexpr int kKvTiles = Loader::v_aliases_k ? 1 : 2;
    SmemDtype* k_smem = reinterpret_cast<SmemDtype*>(smem_raw);
    SmemDtype* v_smem = k_smem + (kKvTiles - 1) * TILE_TOKENS * smem_stride;
#if TQ_VEC_SIZE_R > 0
    SmemDtype* r_smem = k_smem + kKvTiles * TILE_TOKENS * smem_stride;
    float* codec_smem = reinterpret_cast<float*>(r_smem + TILE_TOKENS * HEAD_DIM_R);
    if constexpr (tq_decode_mma_wide_on<Loader>())
        codec_smem = reinterpret_cast<float*>(smem_raw + tq_decode_mma_kv_bytes<Loader>());
    if constexpr (tq_decode_latent_mma_on<Loader>())
        codec_smem = reinterpret_cast<float*>(smem_raw);
#else
    float* codec_smem = reinterpret_cast<float*>(v_smem + TILE_TOKENS * smem_stride);
    if constexpr (tq_decode_mma_on<Loader>())
        codec_smem = reinterpret_cast<float*>(smem_raw + tq_decode_mma_kv_bytes<Loader>());
    if constexpr (tq_decode_latent_mma_on<Loader>())
        codec_smem = reinterpret_cast<float*>(smem_raw);
    // codec_smem is read as float* (scalar Lloyd table) and as __half2*
    // (the VQ arms of tq_unpack_vec in _turbo_attn_decode_core.cuh); both need it
    // 4-byte aligned or the load faults with cudaErrorMisalignedAddress.
    // The dynamic-SMEM base smem_raw is 16-byte aligned by the CUDA
    // runtime, and codec_smem sits kKvTiles*TILE_TOKENS*smem_stride
    // SmemDtype elements past it — byte offset
    // kKvTiles*TILE_TOKENS*(head_dim+SMEM_PAD_FLOATS)*sizeof(SmemDtype),
    // with head_dim == HEAD_DIM_V (VEC_SIZE*32) by the host-side vec_size
    // contract. Assert the whole offset at compile time so a later
    // SMEM-layout change (pad, tile count, or tile dtype) cannot silently
    // push codec_smem to a 2-byte boundary. The V-side table starts
    // N_K_CENT words further on, which preserves the alignment.
    static_assert(
        (kKvTiles * TILE_TOKENS * (HEAD_DIM_V + SMEM_PAD_FLOATS)
             * (int)sizeof(SmemDtype)) % 4 == 0,
        "codec_smem must be 4B-aligned for the centroid-table load");
#endif

    const int tid = ty * BDX + tx;
#if !TQ_USE_NSMEM && TQ_VEC_SIZE_R == 0
    // The head-dim-sliced walk loads the codec table itself, after its first
    // dependent reads are in flight.
    if constexpr (tq_decode_mma_sliced<Loader>()) {
        const int head0 = kv_head_idx * BDY;
        tq_decode_mma_sliced_split<Loader, RangePolicy>(
            q, batch_idx * q_stride_n + head0 * q_stride_h,
            cache, loader_tensors, page_indices, p_start, page_size,
            page_stride, token_stride, kv_head_idx, num_kv_heads, head_dim, seq_len,
            split_start, split_end, is_null, has_sliding, sliding_lo,
            smem_raw, codec_smem,
            partial_o,
            slot_b * o_stride_batch + slot_s * o_stride_split + head0 * o_stride_head,
            o_stride_head,
            partial_lse,
            slot_b * lse_stride_batch + slot_s * lse_stride_split
                + head0 * lse_stride_head,
            lse_stride_head, q_stride_h, score_mod);
        finish();
        return;
    }
#endif
#if TQ_RING && TQ_VEC_SIZE_R == 0
    // The ring's zone: the tail of this split the ring pass walks after the
    // codec walk (see TkvDecodeLoader::ring_zone). Parked in SMEM, CTA-uniform:
    // held in registers across the codec walk it costs the ring build
    // registers the ring-free build's occupancy (TQ_RING_MINB) leaves no room
    // for.
    __shared__ TkvDecodeLoader::RingZone s_rz;
#endif
    // Stages the codec tables and parks the ring's zone; the caller's
    // barrier publishes them.
    auto stage_codec = [&]() {
        if constexpr (kEarly && TqMmaEarly<Loader>::kCent)
            tq_store_vq_centroid_pair_smem<TqMmaEarly<Loader>::kNK, TqMmaEarly<Loader>::kNV>(
                codec_smem, early.cent, tid, kBlock);
        else
            Loader::template load_codec_smem<K_BIT_WIDTH, V_BIT_WIDTH>(
                codec_smem, loader_tensors, tid, kBlock);
#if TQ_RING && TQ_VEC_SIZE_R == 0
        if constexpr (std::is_same_v<Loader, TkvDecodeLoader>) {
            if (!is_null && tid == 0)
                // The tensor-core body walks 16-token sub-tiles: its zone
                // opens on one, so no sub-tile is split between the codec
                // walk and the zone and the MTP verify's zone, which opens
                // lower, walks the same sub-tiles in the same order.
                s_rz = TkvDecodeLoader::ring_zone<tq_decode_mma_on<Loader>() ? tq_mma::kSub
                                                                             : TILE_TOKENS>(
                    loader_tensors, seq_len, split_start, split_end);
        }
#endif
    };
    if constexpr (!kPrepInBody) {
        stage_codec();
        __syncthreads();
    }

    if constexpr (tq_decode_latent_mma_on<Loader>()) {
        const int head0 = kv_head_idx * BDY;
        tq_decode_latent_mma_split<Loader, RangePolicy, 1>(
            q, batch_idx * q_stride_n + head0 * q_stride_h, 0, q_stride_h,
            cache, loader_tensors, page_indices, p_start, page_size,
            page_stride, token_stride, split_start, split_end, is_null,
#if TQ_WINDOW_SPAN
            seq_len, sliding_window, seq_len, seq_len, smem_raw, codec_smem,
#else
            seq_len, sliding_window, smem_raw, codec_smem,
#endif
            partial_o,
            slot_b * o_stride_batch + slot_s * o_stride_split + head0 * o_stride_head,
            0, o_stride_head,
            partial_lse,
            slot_b * lse_stride_batch + slot_s * lse_stride_split
                + head0 * lse_stride_head,
            0, lse_stride_head);
        return;
    }
    if constexpr (tq_decode_mma_wide_on<Loader>()) {
        const int head0 = kv_head_idx * BDY;
        tq_decode_mma_wide_split<Loader, RangePolicy>(
            q, batch_idx * q_stride_n + head0 * q_stride_h, q_stride_h,
            cache, loader_tensors, page_indices, p_start, page_size,
            page_stride, token_stride, kv_head_idx,
            split_start, split_end, is_null, has_sliding, sliding_lo,
            smem_raw, codec_smem, q_prescale,
            partial_o,
            slot_b * o_stride_batch + slot_s * o_stride_split + head0 * o_stride_head,
            o_stride_head,
            partial_lse,
            slot_b * lse_stride_batch + slot_s * lse_stride_split
                + head0 * lse_stride_head,
            lse_stride_head,
            aging_scores_out == nullptr ? nullptr
                : aging_scores_out + batch_idx * num_qo_heads * w_track + head0 * w_track,
            aging_window_start, w_track, score_mod);
        finish();
        return;
    }
#if TQ_VEC_SIZE_R == 0
    else if constexpr (tq_decode_mma_on<Loader>() && !tq_decode_mma_sliced<Loader>()) {
        const int head0 = kv_head_idx * BDY;
        // A null split returns before calling prep, so s_rz is read only
        // where it was written.
        auto prep = [&](auto&& mid) -> TqMmaZone {
            stage_codec();
            mid();
            __syncthreads();
#if TQ_RING
            return {s_rz.win, s_rz.lo, s_rz.n};
#else
            return {split_end, split_end, 0};
#endif
        };
        tq_decode_mma_split<Loader, RangePolicy>(
            q, batch_idx * q_stride_n + head0 * q_stride_h, q_stride_h,
            cache, loader_tensors, page_indices, p_start, page_size,
            page_stride, token_stride, kv_head_idx, num_kv_heads, head_dim,
            split_start, split_end, is_null, seq_len, has_sliding, sliding_lo,
            prep, early, smem_raw, codec_smem, q_prescale,
            partial_o,
            slot_b * o_stride_batch + slot_s * o_stride_split + head0 * o_stride_head,
            o_stride_head,
            partial_lse,
            slot_b * lse_stride_batch + slot_s * lse_stride_split
                + head0 * lse_stride_head,
            lse_stride_head,
            aging_scores_out, batch_idx * num_qo_heads * w_track + head0 * w_track,
            aging_window_start, w_track, score_mod);
        finish();
        return;
    }
#endif

    // Split-buffer offsets: O row at stride head_dim (sector-aligned),
    // LSE row at stride 2. Derived where the partials are stored, from the
    // block and warp index read again there (volatile, so not merged with the
    // prologue's read): kept from the prologue they are live across the whole
    // walk, which a ring build held to the ring-free build's occupancy spills.
    auto split_offsets = [&](int& o_off, int& lse_off) {
        unsigned b, w;
        asm volatile("mov.u32 %0, %%ctaid.x;" : "=r"(b));
        asm volatile("mov.u32 %0, %%tid.y;" : "=r"(w));
        const int s = (int)b % num_splits;
        const int t = (int)b / num_splits;
        const int head0 = (t % num_kv_heads) * BDY + (int)w * kHpw;
        o_off = (t / num_kv_heads) * o_stride_batch + s * o_stride_split
              + head0 * o_stride_head;
        lse_off = (t / num_kv_heads) * lse_stride_batch + s * lse_stride_split
                + head0 * lse_stride_head;
    };

    if (!is_null) {
        // Load Q row into registers. Vectorised LDG (tq_load_gmem_elem_vec)
        // instead of VEC_SIZE scalar LDG.E.U16s — see that helper's banner
        // in _turbo_attn_decode_core.cuh for the sector-utilisation argument.
        // An OSCAR-fused launch hands in Q already rotated (see
        // tq_oscar_rotate_rows_kernel): the rotation mixes every lane into
        // the padding lanes, so the whole physical row is live.
        // One Q row, O accumulator and (m, d) per owned head. The one-head
        // paths below (no-SMEM walk, butterfly score path, score tail) run
        // only at kHpw == 1 and name head 0 through the aliases.
        float q_all[kHpw][VEC_SIZE];
        #pragma unroll
        for (int h = 0; h < kHpw; ++h) {
            const TqIoDtype* q_row =
                q + batch_idx * q_stride_n + (qo_head0 + h) * q_stride_h;
            if constexpr (LOGICAL_HEAD_DIM == HEAD_DIM_V || TQ_FUSE_OSCAR_Q) {
                tq_load_gmem_elem_vec<VEC_SIZE, Q_ROW_VEC_OK>(q_all[h], q_row + tx * VEC_SIZE);
            } else {
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i) {
                    const int d = tx * VEC_SIZE + i;
                    q_all[h][i] = d < LOGICAL_HEAD_DIM ? tq_elem2float(q_row[d]) : 0.0f;
                }
            }
        }
        float (&q_reg)[VEC_SIZE] = q_all[0];
#if TQ_VEC_SIZE_R > 0
        // Score-tail Q slice. The Q row is [head_dim | tail] contiguous,
        // each half laid out lane-major in its own width.
        float q_tail_reg[VEC_R];
        tq_load_gmem_q_tail<VEC_R, TAIL_DIM>(
            q_tail_reg, q + batch_idx * q_stride_n + qo_head0 * q_stride_h
                          + HEAD_DIM_V, tx);
        Loader::template apply_q_scale<VEC_R>(q_tail_reg, loader_tensors);
#endif
        #pragma unroll
        for (int h = 0; h < kHpw; ++h) {
            Loader::template apply_q_scale<VEC_SIZE>(q_all[h], loader_tensors);
#if TQ_FUSE_Q_ROT
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i) {
                q_all[h][i] *= q_prescale[tx * VEC_SIZE + i];
            }
            {
                constexpr int LOG_D =
                    (VEC_SIZE == 1) ? 5 :
                    (VEC_SIZE == 2) ? 6 :
                    (VEC_SIZE == 4) ? 7 :
                    (VEC_SIZE == 8) ? 8 :
                    (VEC_SIZE == 16) ? 9 : 10;
                tq_q_wht_butterfly<VEC_SIZE, LOG_D>(q_all[h]);
            }
            {
                const float inv_sqrt_d = rsqrtf((float)(VEC_SIZE * 32));
                #pragma unroll
                for (int i = 0; i < VEC_SIZE; ++i) q_all[h][i] *= inv_sqrt_d;
            }
#endif
        }

        float o_all[kHpw][VEC_SIZE];
        float m_all[kHpw], d_all[kHpw];
        #pragma unroll
        for (int h = 0; h < kHpw; ++h) {
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i) o_all[h][i] = 0.0f;
            m_all[h] = -1e30f;
            d_all[h] = 0.0f;
        }
        float (&o_reg)[VEC_SIZE] = o_all[0];
        float& m_state = m_all[0];
        float& d_state = d_all[0];

        // ── SIMT SMEM path. Cooperative TILE_TOKENS-aligned walk.
        // split_start is constructed as `scan_lo + s*tokens_per_split`
        // so it already lower-bounds at scan_lo; no extra max needed.
        // Tile alignment keeps every warp on the same tile coord.
#if TQ_RING && TQ_VEC_SIZE_R == 0
        // The codec walk stops where the ring's zone starts; the ring pass
        // after it walks the zone. Mutable: the pass narrows the walk to the
        // zone.
        int walk_lo = split_start, walk_hi = split_end;
        if constexpr (std::is_same_v<Loader, TkvDecodeLoader>) walk_hi = s_rz.lo;
#else
        const int walk_lo = split_start, walk_hi = split_end;
#endif
        const int loop_start = (walk_lo / TILE_TOKENS) * TILE_TOKENS;
        // Score reduce-scatter. Every warp of the CTA walks the same tile for
        // its own Q head, and the per-token warp butterfly plus a per-lane
        // __expf for every token puts the shuffle and SFU pipes, not DRAM,
        // on the critical path once the packed K/V is small. The scatter
        // path reduces each token's dot once per warp
        // (tq_dot_reduce_scatter), computes its softmax weight once in the
        // owning lanes, and hands the weights to the V loop through a
        // per-warp SMEM row. Every sum, max and weight it produces is the
        // same float the butterfly path produces, in the same order.
        constexpr bool kScoreScatter = Loader::tile_softmax && !EMIT_AGING_SCORES
            && TQ_VEC_SIZE_R == 0 && TILE_TOKENS <= BDX
            && (TILE_TOKENS & (TILE_TOKENS - 1)) == 0;
        // With several heads per warp (kHpw > 1) the lanes reduce the
        // tile's (head, token) dots together: kChunk values per
        // reduce-scatter, one per kLanesPerVal lanes, a head's tokens on
        // kLanesPerHead contiguous lanes of the chunk. The tile max folds
        // within those lanes and the weights reach the V loop through
        // s_tile_p[warp][token * kHpw + head].
        constexpr int kVals = kHpw * TILE_TOKENS;
        constexpr int kChunk = kVals < BDX ? kVals : BDX;
        constexpr int kNChunk = kVals / kChunk;
        constexpr int kHeadsPerChunk = kChunk / TILE_TOKENS;
        constexpr int kLanesPerVal = BDX / kChunk;
        constexpr int kLanesPerHead = kLanesPerVal * TILE_TOKENS;
        static_assert(kHpw == 1 || kScoreScatter,
                      "several heads per warp need the reduce-scatter score path");
        __shared__ __align__(16) float
            s_tile_p[kScoreScatter ? kWarps : 1][kScoreScatter ? kVals : 1];
        // Per-tile compute body (Q.K^T scores + online softmax/V), shared
        // by the direct and register-prefetch staging loops below.
        auto compute_tile = [&](int tile_start) {
            if constexpr (kScoreScatter) {
                unsigned int mask = 0u;
                #pragma unroll
                for (int t = 0; t < TILE_TOKENS; ++t) {
                    int abs_t = tile_start + t;
                    bool in_range = (abs_t >= walk_lo) && (abs_t < walk_hi);
                    if constexpr (RangePolicy::needs_window_mask) {
                        if (has_sliding && abs_t < sliding_lo) in_range = false;
                    }
                    if (in_range) mask |= (1u << t);
                }
                float part[kNChunk][kChunk];
                #pragma unroll
                for (int t = 0; t < TILE_TOKENS; ++t) {
                    float kvals[VEC_SIZE];
                    tq_load_smem_vec<VEC_SIZE>(kvals, k_smem + t * smem_stride, tx);
                    #pragma unroll
                    for (int h = 0; h < kHpw; ++h)
                        part[h / kHeadsPerChunk][(h % kHeadsPerChunk) * TILE_TOKENS + t] =
                            tq_dot_lane<VEC_SIZE>(q_all[h], kvals);
                }
                int own = 0;
                float dot[kNChunk];
                #pragma unroll
                for (int c = 0; c < kNChunk; ++c)
                    dot[c] = tq_dot_reduce_scatter<kChunk>(part[c], tx, own);
                const int own_t = own % TILE_TOKENS;
                const int own_hc = own / TILE_TOKENS;
                const bool own_in = (mask >> own_t) & 1u;
#if TQ_SCORE_MOD
                #pragma unroll
                for (int c = 0; c < kNChunk; ++c) {
                    const int head = qo_head0 + c * kHeadsPerChunk + own_hc;
                    const int dpos = tile_start + own_t - score_mod.q_pos;
                    dot[c] = tq_rel_bias_add(
                        tq_score_mod(dot[c], tq_alibi_slope(score_mod, head), dpos),
                        score_mod, head, dpos);
                }
#endif
                __syncthreads();
                if (mask != 0u) {
                    // The butterfly path's max folds the in-range scores into
                    // -1e30f; fmaxf is exact, so any fold order gives it.
                    float m_tile[kHpw];
                    #pragma unroll
                    for (int c = 0; c < kNChunk; ++c) {
                        float mt = own_in ? fmaxf(-1e30f, dot[c]) : -1e30f;
                        #pragma unroll
                        for (int off = kLanesPerHead / 2; off > 0; off >>= 1)
                            mt = fmaxf(mt, __shfl_xor_sync(0xffffffff, mt, off));
                        if constexpr (kHeadsPerChunk == 1) {
                            m_tile[c] = mt;
                        } else {
                            #pragma unroll
                            for (int hc = 0; hc < kHeadsPerChunk; ++hc)
                                m_tile[c * kHeadsPerChunk + hc] =
                                    __shfl_sync(0xffffffff, mt, hc * kLanesPerHead);
                        }
                    }
                    #pragma unroll
                    for (int h = 0; h < kHpw; ++h)
                        tq_softmax_tile_rescale<VEC_SIZE>(m_all[h], d_all[h], o_all[h], m_tile[h]);
                    if ((tx % kLanesPerVal) == 0) {
                        #pragma unroll
                        for (int c = 0; c < kNChunk; ++c) {
                            float m_own = m_all[c * kHeadsPerChunk];
                            #pragma unroll
                            for (int hc = 1; hc < kHeadsPerChunk; ++hc)
                                if (own_hc == hc) m_own = m_all[c * kHeadsPerChunk + hc];
                            s_tile_p[ty][own_t * kHpw + c * kHeadsPerChunk + own_hc] =
                                __expf(dot[c] - m_own);
                        }
                    }
                    __syncwarp();
                    #pragma unroll
                    for (int t = 0; t < TILE_TOKENS; ++t) {
                        if (mask & (1u << t)) {
                            float vvals[VEC_SIZE];
                            tq_load_smem_vec<VEC_SIZE>(vvals, v_smem + t * smem_stride, tx);
                            #pragma unroll
                            for (int h = 0; h < kHpw; ++h)
                                tq_softmax_tile_accum_p<VEC_SIZE>(d_all[h], o_all[h], vvals,
                                                                  s_tile_p[ty][t * kHpw + h]);
                        }
                    }
                }
                __syncthreads();
                return;
            }
            // Q.K^T per tile token. RangePolicy::needs_window_mask=true
            // (FullAttention) emits the per-iter SWA predicate; the
            // SWA policy DCE's it (loop range is already bounded).
            float s[TILE_TOKENS];
            // In-range bitmask, built here so the V loop below re-derives
            // no predicate: ONE register for the whole tile, against the
            // TILE_TOKENS predicates a per-token re-derivation costs.
            //
            // The tile max is a SECOND live register, and whether one is
            // available depends on the tile width. At the narrowest tile
            // ptxas is already at the register count it picks for this
            // kernel and buys the extra live value out of local memory
            // instead; at wider tiles it allocates well above that point
            // and the register is free — and cheaper than re-reducing
            // `s[]`. So the max is hoisted here only when it fits, and
            // reduced in the V loop otherwise.
            constexpr bool kHoistTileMax = (TILE_TOKENS > 4);
            unsigned int mask = 0u;
            float m_tile_hoisted = -1e30f;
            #pragma unroll
            for (int t = 0; t < TILE_TOKENS; ++t) {
                float kvals[VEC_SIZE];
                tq_load_smem_vec<VEC_SIZE>(kvals, k_smem + t * smem_stride, tx);
                float dot = tq_dot_warp_reduce<VEC_SIZE>(q_reg, kvals);
#if TQ_VEC_SIZE_R > 0
                {
                    float rvals[VEC_R];
                    tq_load_smem_tail<VEC_R>(rvals, r_smem + t * HEAD_DIM_R, tx);
                    dot += tq_dot_warp_reduce<VEC_R>(q_tail_reg, rvals);
                }
#endif
                int abs_t = tile_start + t;
                dot = tq_rel_bias_add(
                    tq_score_mod(dot, tq_alibi_slope(score_mod, qo_head0), abs_t - score_mod.q_pos),
                    score_mod, qo_head0, abs_t - score_mod.q_pos);
                bool in_range = (abs_t >= walk_lo) && (abs_t < walk_hi);
                if constexpr (RangePolicy::needs_window_mask) {
                    if (has_sliding && abs_t < sliding_lo) in_range = false;
                }
                s[t] = in_range ? dot : -1e9f;
                if constexpr (Loader::tile_softmax) {
                    if (in_range) {
                        mask |= (1u << t);
                        if constexpr (kHoistTileMax) m_tile_hoisted = fmaxf(m_tile_hoisted, dot);
                    }
                }
                if constexpr (EMIT_AGING_SCORES) {
                    if (tx == 0 && in_range) {
                        int rel = abs_t - aging_window_start;
                        if (rel >= 0 && rel < w_track) {
                            int off = batch_idx * num_qo_heads * w_track
                                    + qo_head0 * w_track + rel;
                            aging_scores_out[off] = dot;
                        }
                    }
                }
            }
            // NOTE: this sync is not a correctness barrier (score loop
            // and V loop both only READ the tile) — but it is load
            // bearing anyway: without it the warps de-converge across
            // the tile and thrash the LDS pipe.
            __syncthreads();

            // Online softmax + V accumulation, grouped per tile: ONE
            // (d_state, o_reg) rescale for the tile, then a plain
            // weighted-V accumulate per token. An all-masked tile is a
            // no-op — required for accept-invariance, since the MTP
            // verify scan range starts up to block_m-1 tokens below the
            // M=1 decode's and so walks extra empty tiles.
            //
            // When the max was not hoisted it is reduced here instead,
            // out of `s[]` — live across the barrier regardless, and
            // holding the in-range score — under the same mask and in
            // the same order, so the value is the score loop's max
            // bit-for-bit either way.
            if constexpr (Loader::tile_softmax) {
                if (mask != 0u) {
                    float m_tile = m_tile_hoisted;
                    if constexpr (!kHoistTileMax) {
                        #pragma unroll
                        for (int t = 0; t < TILE_TOKENS; ++t) {
                            if (mask & (1u << t)) m_tile = fmaxf(m_tile, s[t]);
                        }
                    }
                    tq_softmax_tile_rescale<VEC_SIZE>(m_state, d_state, o_reg, m_tile);
                    #pragma unroll
                    for (int t = 0; t < TILE_TOKENS; ++t) {
                        if (mask & (1u << t)) {
                            float vvals[VEC_SIZE];
                            tq_load_smem_vec<VEC_SIZE>(vvals, v_smem + t * smem_stride, tx);
                            tq_softmax_tile_accum<VEC_SIZE>(d_state, o_reg, vvals, s[t], m_state);
                        }
                    }
                }
            } else {
                #pragma unroll
                for (int t = 0; t < TILE_TOKENS; ++t) {
                    int abs_t = tile_start + t;
                    bool in_range = (abs_t >= walk_lo) && (abs_t < walk_hi);
                    if constexpr (RangePolicy::needs_window_mask) {
                        if (has_sliding && abs_t < sliding_lo) in_range = false;
                    }
                    if (in_range) {
                        float vvals[VEC_SIZE];
                        tq_load_smem_vec<VEC_SIZE>(vvals, v_smem + t * smem_stride, tx);
                        tq_softmax_update<VEC_SIZE>(m_state, d_state, o_reg, vvals, s[t]);
                    }
                }
            }
            __syncthreads();
        };

#if TQ_PREFETCH
        constexpr bool kUsePrefetch = Loader::has_raw_prefetch
            && Loader::template raw_prefetch_ok<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>();
#else
        constexpr bool kUsePrefetch = false;
#endif

        if constexpr (kUsePrefetch) {
            // ── Register-prefetch pipeline (TQ_PREFETCH=1) ──────────────
            // Per iteration: dequant+STS the ALREADY-FETCHED raw bytes,
            // sync, ISSUE next tile's gmem loads (results unused until the
            // next iteration), then run this tile's compute — the LDG
            // latency overlaps the dot/softmax work.
            using RawT = typename Loader::template RawKV<
                K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>;
            constexpr int RPW = (TILE_TOKENS + kWarps - 1) / kWarps;
            RawT raw[RPW];
            bool raw_valid[RPW];

            auto fetch_tile = [&](int tile_start) {
                #pragma unroll
                for (int r = 0; r < RPW; ++r) {
                    int tit = ty + r * kWarps;
                    if (tit >= TILE_TOKENS) break;
                    int global_token = tile_start + tit;
                    bool valid = (global_token >= walk_lo)
                                 && (global_token < walk_hi);
                    raw_valid[r] = valid;
                    if (valid) {
                        int pidx, entry;
                        tq_compute_page_entry(global_token, p_start, page_size,
                                              page_indices, pidx, entry);
                        Loader::template fetch_kv_raw<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                            raw[r], cache, pidx, page_stride, entry,
                            token_stride, kv_head_idx, tx, loader_tensors);
                    }
                }
            };

            if (loop_start < walk_hi) fetch_tile(loop_start);
            for (int tile_start = loop_start; tile_start < walk_hi;
                 tile_start += TILE_TOKENS) {
                #pragma unroll
                for (int r = 0; r < RPW; ++r) {
                    int tit = ty + r * kWarps;
                    if (tit >= TILE_TOKENS) break;
                    SmemDtype* k_row = k_smem + tit * smem_stride;
                    SmemDtype* v_row = v_smem + tit * smem_stride;
                    if (raw_valid[r]) {
                        Loader::template store_kv_smem_from_raw<
                            K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                            k_row, v_row, tx, raw[r], codec_smem, loader_tensors);
                    } else {
                        tq_zero_smem_slice<VEC_SIZE>(k_row, tx);
                        tq_zero_smem_slice<VEC_SIZE>(v_row, tx);
                    }
                }
                __syncthreads();
                if (tile_start + TILE_TOKENS < walk_hi)
                    fetch_tile(tile_start + TILE_TOKENS);
                compute_tile(tile_start);
            }
        } else {
            for (int tile_start = loop_start; tile_start < walk_hi;
                 tile_start += TILE_TOKENS) {
                // TILE_TOKENS may exceed kWarps (= warps per CTA). Each warp
                // loads ceil(TILE_TOKENS / kWarps) tile-token rows, striding
                // ty by kWarps.
                #pragma unroll
                for (int tit = ty; tit < TILE_TOKENS; tit += kWarps) {
                    int global_token = tile_start + tit;
                    bool valid = (global_token >= walk_lo)
                                 && (global_token < walk_hi);
                    int pidx = 0, entry = 0;
                    if (valid) tq_compute_page_entry(global_token, p_start, page_size,
                                                     page_indices, pidx, entry);
                    SmemDtype* k_row = k_smem + tit * smem_stride;
#if TQ_VEC_SIZE_R == 0
                    SmemDtype* v_row = v_smem + tit * smem_stride;
#endif
                    if (valid) {
#if TQ_VEC_SIZE_R > 0
                        Loader::template fill_k_smem<K_BIT_WIDTH, VEC_SIZE, VEC_R, TAIL_DIM>(
                            k_row, r_smem + tit * HEAD_DIM_R, tx, cache,
                            pidx, page_stride, entry, token_stride,
                            codec_smem, loader_tensors);
#else
                        Loader::template fill_kv_smem_pair<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                            k_row, v_row, tx, cache, pidx, page_stride, entry,
                            token_stride, kv_head_idx, head_dim,
                            codec_smem, loader_tensors);
#endif
                    } else {
                        tq_zero_smem_slice<VEC_SIZE>(k_row, tx);
#if TQ_VEC_SIZE_R > 0
                        tq_zero_smem_slice<VEC_R>(r_smem + tit * HEAD_DIM_R, tx);
#else
                        tq_zero_smem_slice<VEC_SIZE>(v_row, tx);
#endif
                    }
                }
                __syncthreads();
                compute_tile(tile_start);
            }
        }
#if TQ_RING && TQ_VEC_SIZE_R == 0
        // The ring pass: the zone's tiles, each in-window position from the
        // ring row its slot maps to when that row's tag names the slot, and
        // otherwise (below the window, a collision, a prefix the ring never
        // staged) from its codes, in the same tile. A row's slot, tag and s8
        // values are loaded together a tile ahead, like the codec walk's raw
        // bytes, and the tag is compared only when the row is stored, so the
        // pass waits on one global load per tile, as the walk does. The build
        // is held to the ring-free build's occupancy (TQ_RING_MINB), so the
        // pass does not slow the codec walk.
        if constexpr (std::is_same_v<Loader, TkvDecodeLoader>) {
            walk_lo = s_rz.lo;
            walk_hi = s_rz.lo + s_rz.n;
            if (walk_hi > walk_lo) {
                const int first = (walk_lo / TILE_TOKENS) * TILE_TOKENS;
                constexpr int RPW_Z = (TILE_TOKENS + kWarps - 1) / kWarps;
                TkvDecodeLoader::RingRaw<VEC_SIZE> rraw[RPW_Z];
                int rslot[RPW_Z];  // the row's slot, -1: read its codes
                int rtag[RPW_Z];   // the tag of the ring row that slot maps to
                auto fetch_ring_tile = [&](int ts) {
                    #pragma unroll
                    for (int r = 0; r < RPW_Z; ++r) {
                        const int tit = ty + r * kWarps;
                        if (tit >= TILE_TOKENS) break;
                        const int t = ts + tit;
                        rslot[r] = -1;
                        // The window start is read where it is used, not held across
                        // the pass: the build has no register to spare for it.
                        if (t >= walk_lo && t < walk_hi && t >= s_rz.win) {
                            int pidx, entry;
                            tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
                            const int slot = pidx * page_size + entry;
                            const int row = TkvDecodeLoader::ring_row(loader_tensors, slot);
                            // An unmapped chunk still loads row 0, so every
                            // load of the tile issues unpredicated.
                            rslot[r] = row >= 0 ? slot : -1;
                            rtag[r] = __ldg(loader_tensors.ring_tag + max(row, 0));
                            TkvDecodeLoader::fetch_ring_raw<VEC_SIZE>(
                                rraw[r], loader_tensors, max(row, 0), kv_head_idx, num_kv_heads,
                                head_dim, tx);
                        }
                    }
                };
                fetch_ring_tile(first);
                #pragma unroll 1
                for (int tile_start = first; tile_start < walk_hi; tile_start += TILE_TOKENS) {
                    #pragma unroll
                    for (int r = 0; r < RPW_Z; ++r) {
                        const int tit = ty + r * kWarps;
                        if (tit >= TILE_TOKENS) break;
                        const int t = tile_start + tit;
                        SmemDtype* k_row = k_smem + tit * smem_stride;
                        SmemDtype* v_row = v_smem + tit * smem_stride;
                        const bool live = t >= walk_lo && t < walk_hi;
                        if (live && rslot[r] >= 0 && rtag[r] == rslot[r] + 1) {
                            TkvDecodeLoader::store_ring_from_raw<VEC_SIZE>(k_row, v_row, tx, rraw[r]);
                        } else if (live) {
                            int pidx, entry;
                            tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
                            if constexpr (kUsePrefetch) {
                                // The walk's own dequant, not a second body.
                                typename Loader::template RawKV<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE> raw1;
                                Loader::template fetch_kv_raw<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                                    raw1, cache, pidx, page_stride, entry, token_stride,
                                    kv_head_idx, tx, loader_tensors);
                                Loader::template store_kv_smem_from_raw<
                                    K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                                    k_row, v_row, tx, raw1, codec_smem, loader_tensors);
                            } else {
                                Loader::template fill_kv_smem_pair<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                                    k_row, v_row, tx, cache, pidx, page_stride, entry,
                                    token_stride, kv_head_idx, head_dim,
                                    codec_smem, loader_tensors);
                            }
                        } else {
                            tq_zero_smem_slice<VEC_SIZE>(k_row, tx);
                            tq_zero_smem_slice<VEC_SIZE>(v_row, tx);
                        }
                    }
                    __syncthreads();
                    if (tile_start + TILE_TOKENS < walk_hi) fetch_ring_tile(tile_start + TILE_TOKENS);
                    compute_tile(tile_start);  // ends on a barrier
                }
            }
        }
#endif

        // Write partial results (gmem-sector R3 lane-strided layout).
        //
        // Body store layout:
        //   partial_o[o_off + i * BDX + tx] = o_reg[i],  i = 0..VEC_SIZE-1
        //
        // Reasoning: the naive layout
        // ``partial[poff + tx * VEC_SIZE + i]`` makes each STG.E.32
        // instruction touch 32 lanes spaced 16 B apart (one per lane's
        // 4-float panel) → L1TEX services 16 sectors per instruction at
        // ~8 B/sector. By transposing the per-thread fan-out so lane
        // k writes element ``i*32 + k`` instead of ``k*4 + i``, every
        // STG.E.32 writes 128 contiguous bytes (32 lanes × 4 B) =
        // exactly 4 sectors at 32 B/sector, 100 % utilisation.
        //
        // The split-buffer reduce below reads in the matching
        // lane-strided pattern.
        int o_off, lse_off;
        split_offsets(o_off, lse_off);
        #pragma unroll
        for (int h = 0; h < kHpw; ++h) {
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i)
                partial_o[o_off + h * o_stride_head + i * BDX + tx] = o_all[h][i];
            if (tx == 0) {
                partial_lse[lse_off + h * lse_stride_head + 0] = m_all[h];
                partial_lse[lse_off + h * lse_stride_head + 1] = d_all[h];
            }
        }
    } else {
        // Null partial — this split contributes nothing. Only LSE
        // matters; partial_o is gated by d != 0 in the reduce.
        if (tx == 0) {
            int o_off, lse_off;
            split_offsets(o_off, lse_off);
            #pragma unroll
            for (int h = 0; h < kHpw; ++h) {
                partial_lse[lse_off + h * lse_stride_head + 0] = -1e30f;
                partial_lse[lse_off + h * lse_stride_head + 1] = 0.0f;
            }
        }
    }
}


#include "_turbo_attn_decode_headpack.cuh"

// ════════════════════════════════════════════════════════════════════
// MTP unified split-K kernel (BLOCK_M = 2..12; the ceiling is
// _MTP_BLOCK_M_HARD_MAX in turbo_attn_decode.py, not a static_assert here).
//
// Templated on (Loader, RangePolicy, OutputPolicy) where OutputPolicy
// is OutputPolicy_MTP<M_TOTAL, ROW_TILE>. Per-row state lives in
// registers (m[M], d[M], o[M][VEC_SIZE], q[M][VEC_SIZE]) for the M =
// ROW_TILE rows this CTA owns; the block's remaining rows belong to the
// other row groups of the grid, which walk the same KV. Every row's
// causal bound is still taken over the FULL M_TOTAL-row block, so the
// tiling changes only which CTA computes a row, never its result.
//
// Partial output layout matches the single-token kernel's split-buffer
// pattern, with an extra row dim:
//   partial_o   : (num_seqs, num_splits, M, num_qo_heads, head_dim)  fp32
//   partial_lse : (num_seqs, num_splits, M, num_qo_heads, 2)         fp32
//
// The matching reduce is ``tq_splitk_reduce_kernel_split_mtp`` below.
//
// MTP × SWA composition: row r's window is [row_lo_for(causal_r, sw),
// causal_r). The GRID scan range is the union over rows
// (RangePolicy::scan_lo computed with base_causal = seq_len - M + 1).
// The body still applies the per-row mask because rows >0 have higher
// row_lo than row 0.
// ════════════════════════════════════════════════════════════════════
#include "_turbo_attn_decode_mma_verify.cuh"
// Threads per CTA of the MTP verify kernel for `Loader`.
template <typename Loader>
__host__ __device__ constexpr int tq_mtp_block_size()
{
    if constexpr (tq_verify_mma_wide_on<Loader>()) return tq_verify_mma_wide_block_size<Loader>();
    if constexpr (tq_verify_mma_on<Loader>()) return tq_verify_mma_block_size<Loader>();
    return BLOCK_SIZE;
}
// ... and for `Loader` at `OutputPolicy`'s rows: the latent tensor-core
// body's CTA is sized by its query columns (rows x heads).
template <typename Loader, typename OutputPolicy>
__host__ __device__ constexpr int tq_mtp_block_size()
{
    if constexpr (tq_decode_latent_mma_on<Loader>())
        return BDX * TqLatentMma<OutputPolicy::M>::kW;
    return tq_mtp_block_size<Loader>();
}

template <typename Loader, typename RangePolicy, typename OutputPolicy>
__global__ void TQ_MTP_LAUNCH_BOUNDS((tq_mtp_block_size<Loader, OutputPolicy>()))
tq_decode_unified_splitk_mtp_kernel(
    const TqIoDtype* __restrict__ q,
    const uint8_t*       __restrict__ cache,
    typename Loader::LoaderTensors loader_tensors,
    const int32_t*       __restrict__ page_indices,
    const int32_t*       __restrict__ page_indptr,
    const int32_t*       __restrict__ last_page_len,
    float*               __restrict__ partial_o,
    float*               __restrict__ partial_lse,
    const int64_t token_stride, const int64_t page_stride,
    const int num_kv_heads, const int head_dim, const int page_size,
    const int q_stride_seq, const int q_stride_tok, const int q_stride_h,
    const int num_splits,
    // O strides (in fp32 elements). row stride = head_dim by construction.
    const int o_stride_batch, const int o_stride_split,
    const int o_stride_row, const int o_stride_head,
    // LSE strides (in fp32 elements). row stride = 2.
    const int lse_stride_batch, const int lse_stride_split,
    const int lse_stride_row, const int lse_stride_head,
    const int sliding_window,
    // MTP aging-emit sums scores across M rows per key.
    float*         __restrict__ aging_scores_out,
    const int aging_window_start,
    const int w_track,
    const int num_qo_heads,
    const float*  __restrict__ q_prescale
#if TQ_ALIBI
    // Per-local-query-head ALiBi slopes (fp32).
    , const float* __restrict__ alibi_slopes = nullptr
#endif
#if TQ_RELBIAS
    // The relative bias (see _turbo_attn_score_mod.cuh): the factors [T, H, 16], the
    // table [16, E], E and the factors' row stride in floats.
    , const float* __restrict__ rb_r = nullptr, const float* __restrict__ rb_p = nullptr,
    const int rb_e = 0, const int rb_row = 0
#endif
    )
{
#if TQ_ALIBI
    const float* const slopes = alibi_slopes;
#else
    const float* const slopes = nullptr;
#endif
#if TQ_RELBIAS
    const TqScoreMod sm_base{nullptr, 0, rb_r, rb_p, rb_e, rb_row};
#elif TQ_ALIBI
    const TqScoreMod sm_base{alibi_slopes, 0, nullptr, nullptr, 0, 0};
#else
    const TqScoreMod sm_base{nullptr, 0, nullptr, nullptr, 0, 0};
#endif
#if TQ_VEC_SIZE_R == 0
    tq_pdl_enter();
    if constexpr (tq_verify_mma_wide_on<Loader>()) {
        tq_verify_mma_wide_cta<Loader, RangePolicy, OutputPolicy>(
            q, cache, loader_tensors, page_indices, page_indptr, last_page_len,
            partial_o, partial_lse, token_stride, page_stride,
            num_kv_heads, page_size, q_stride_seq, q_stride_tok, q_stride_h,
            num_splits, o_stride_batch, o_stride_split, o_stride_row, o_stride_head,
            lse_stride_batch, lse_stride_split, lse_stride_row, lse_stride_head,
            sliding_window, q_prescale,
            aging_scores_out, aging_window_start, w_track, num_qo_heads, sm_base);
        return;
    }
    if constexpr (tq_verify_mma_on<Loader>()) {
        tq_verify_mma_cta<Loader, RangePolicy, OutputPolicy>(
            q, cache, loader_tensors, page_indices, page_indptr, last_page_len,
            partial_o, partial_lse, token_stride, page_stride,
            num_kv_heads, head_dim, page_size, q_stride_seq, q_stride_tok, q_stride_h,
            num_splits, o_stride_batch, o_stride_split, o_stride_row, o_stride_head,
            lse_stride_batch, lse_stride_split, lse_stride_row, lse_stride_head,
            sliding_window, sm_base);
        return;
    }
#endif
    constexpr int M = OutputPolicy::M;
    constexpr int M_TOTAL = OutputPolicy::M_TOTAL;
    constexpr int NUM_ROW_GROUPS = OutputPolicy::NUM_ROW_GROUPS;

    const int bx = blockIdx.x;
    const int tx = threadIdx.x;
    const int ty = threadIdx.y;
#if TQ_VEC_SIZE_R != 0
    tq_pdl_enter();
#endif

    // Row group is the FASTEST-varying grid axis: the groups sharing a
    // (batch, kv_head, split) rescan identical KV, so adjacent block ids
    // give the second group the first one's L2 footprint.
    const int row_group = (NUM_ROW_GROUPS > 1) ? (bx % NUM_ROW_GROUPS) : 0;
    const int bx_kv = (NUM_ROW_GROUPS > 1) ? (bx / NUM_ROW_GROUPS) : bx;
    const int row_off = row_group * M;

    const int split_idx = bx_kv % num_splits;
    const int tmp2 = bx_kv / num_splits;
    const int kv_head_idx = tmp2 % num_kv_heads;
    const int batch_idx = tmp2 / num_kv_heads;
    const int qo_head_idx = kv_head_idx * BDY + ty;

    const int p_start = page_indptr[batch_idx];
    const int p_end = page_indptr[batch_idx + 1];
    const int num_pages = p_end - p_start;
    const int seq_len = (num_pages > 0)
        ? (num_pages - 1) * page_size + last_page_len[batch_idx] : 0;

    const bool has_sliding = (sliding_window > 0);
    // Causal bound of the block's leftmost row, and of this CTA's own
    // first row. The grid scan range is derived from the BLOCK's bound,
    // not this group's, so every row group partitions KV identically and
    // a row's partials land in the same splits under any row tiling.
    const int block_causal = seq_len - M_TOTAL + 1;
    const int base_causal = block_causal + row_off;
#if TQ_WINDOW_SPAN
    // Row bounds come from this rank's window span; the scan range above
    // does not move (tq_window_span).
    const TqWindowSpan wspan = tq_window_span(loader_tensors.window_span, batch_idx, seq_len);
#endif

    // RangePolicy::scan_lo_mtp composes with MTP via the third arg
    // (block_causal). FullAttention returns 0 (SWA dispatches to the sibling
    // RangePolicy_SWA entry point); SWA returns max(0, block_causal - sw).
    const int scan_lo = RangePolicy::scan_lo_mtp(seq_len, sliding_window, block_causal);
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

    using SmemDtype = typename Loader::SmemDtype;
    const int smem_stride =
        (LOGICAL_HEAD_DIM == HEAD_DIM_V ? head_dim : HEAD_DIM_V) + SMEM_PAD_FLOATS;
    extern __shared__ __align__(128) uint8_t smem_raw[];  // see the decode kernel
    constexpr int kKvTiles = Loader::v_aliases_k ? 1 : 2;
    SmemDtype* k_smem = reinterpret_cast<SmemDtype*>(smem_raw);
    SmemDtype* v_smem = k_smem + (kKvTiles - 1) * TILE_TOKENS * smem_stride;
#if TQ_VEC_SIZE_R > 0
    SmemDtype* r_smem = k_smem + kKvTiles * TILE_TOKENS * smem_stride;
    float* codec_smem = reinterpret_cast<float*>(r_smem + TILE_TOKENS * HEAD_DIM_R);
#else
    float* codec_smem = reinterpret_cast<float*>(v_smem + TILE_TOKENS * smem_stride);
    // codec_smem is read as float* (scalar Lloyd table) and as __half2*
    // (the VQ arms of tq_unpack_vec in _turbo_attn_decode_core.cuh); both need it
    // 4-byte aligned or the load faults with cudaErrorMisalignedAddress.
    // The dynamic-SMEM base smem_raw is 16-byte aligned by the CUDA
    // runtime, and codec_smem sits kKvTiles*TILE_TOKENS*smem_stride
    // SmemDtype elements past it — byte offset
    // kKvTiles*TILE_TOKENS*(head_dim+SMEM_PAD_FLOATS)*sizeof(SmemDtype),
    // with head_dim == HEAD_DIM_V (VEC_SIZE*32) by the host-side vec_size
    // contract. Assert the whole offset at compile time so a later
    // SMEM-layout change (pad, tile count, or tile dtype) cannot silently
    // push codec_smem to a 2-byte boundary. The V-side table starts
    // N_K_CENT words further on, which preserves the alignment.
    static_assert(
        (kKvTiles * TILE_TOKENS * (HEAD_DIM_V + SMEM_PAD_FLOATS)
             * (int)sizeof(SmemDtype)) % 4 == 0,
        "codec_smem must be 4B-aligned for the centroid-table load");
#endif

    if constexpr (tq_decode_latent_mma_on<Loader>())
        codec_smem = reinterpret_cast<float*>(smem_raw);
    const int tid = ty * BDX + tx;
    Loader::template load_codec_smem<K_BIT_WIDTH, V_BIT_WIDTH>(
        codec_smem, loader_tensors, tid, tq_mtp_block_size<Loader, OutputPolicy>());
    __syncthreads();

    if constexpr (tq_decode_latent_mma_on<Loader>()) {
        const int head0 = kv_head_idx * BDY;
        tq_decode_latent_mma_split<Loader, RangePolicy, M>(
            q, batch_idx * q_stride_seq + row_off * q_stride_tok + head0 * q_stride_h,
            q_stride_tok, q_stride_h,
            cache, loader_tensors, page_indices, p_start, page_size,
            page_stride, token_stride, split_start, split_end, is_null,
#if TQ_WINDOW_SPAN
            wspan.base + row_off, sliding_window, wspan.lo, wspan.hi, smem_raw, codec_smem,
#else
            base_causal, sliding_window, smem_raw, codec_smem,
#endif
            partial_o,
            batch_idx * o_stride_batch + split_idx * o_stride_split + row_off * o_stride_row
                + head0 * o_stride_head,
            o_stride_row, o_stride_head,
            partial_lse,
            batch_idx * lse_stride_batch + split_idx * lse_stride_split
                + row_off * lse_stride_row + head0 * lse_stride_head,
            lse_stride_row, lse_stride_head);
        return;
    }

    if (is_null) {
        tq_unified_write_null_partial_lse_mtp<M>(
            partial_lse, batch_idx, split_idx,
            lse_stride_batch, lse_stride_split,
            lse_stride_row, lse_stride_head,
            qo_head_idx, tx, row_off);
        return;
    }

    float q_reg[M][VEC_SIZE];
    float o_reg[M][VEC_SIZE];
    float m_state[M];
    float d_state[M];
#if TQ_VEC_SIZE_R > 0
    float q_tail_reg[M][VEC_R];
#endif
    #pragma unroll
    for (int r = 0; r < M; ++r) {
        const int r_abs = row_off + r;
        m_state[r] = -1e30f;
        d_state[r] = 0.0f;
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) o_reg[r][i] = 0.0f;
        // Vectorised LDG — see tq_load_gmem_elem_vec's banner in
        // _turbo_attn_decode_core.cuh.
        if constexpr (LOGICAL_HEAD_DIM == HEAD_DIM_V || TQ_FUSE_OSCAR_Q) {
            tq_load_gmem_elem_vec<VEC_SIZE, Q_ROW_VEC_OK>(
                q_reg[r], q + batch_idx * q_stride_seq + r_abs * q_stride_tok
                            + qo_head_idx * q_stride_h + tx * VEC_SIZE);
        } else {
            const TqIoDtype* q_row =
                q + batch_idx * q_stride_seq + r_abs * q_stride_tok
                  + qo_head_idx * q_stride_h;
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i) {
                const int d = tx * VEC_SIZE + i;
                q_reg[r][i] = d < LOGICAL_HEAD_DIM ? tq_elem2float(q_row[d]) : 0.0f;
            }
        }
#if TQ_VEC_SIZE_R > 0
        tq_load_gmem_q_tail<VEC_R, TAIL_DIM>(
            q_tail_reg[r], q + batch_idx * q_stride_seq + r_abs * q_stride_tok
                             + qo_head_idx * q_stride_h
                             + HEAD_DIM_V, tx);
        Loader::template apply_q_scale<VEC_R>(q_tail_reg[r], loader_tensors);
#endif
        Loader::template apply_q_scale<VEC_SIZE>(q_reg[r], loader_tensors);
    }
#if TQ_FUSE_Q_ROT
    {
        constexpr int LOG_D =
            (VEC_SIZE == 1) ? 5 :
            (VEC_SIZE == 2) ? 6 :
            (VEC_SIZE == 4) ? 7 :
            (VEC_SIZE == 8) ? 8 :
            (VEC_SIZE == 16) ? 9 : 10;
        const float inv_sqrt_d = rsqrtf((float)(VEC_SIZE * 32));
        float ps_reg[VEC_SIZE];
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) {
            ps_reg[i] = q_prescale[tx * VEC_SIZE + i];
        }
        #pragma unroll
        for (int r = 0; r < M; ++r) {
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i) {
                q_reg[r][i] *= ps_reg[i];
            }
            tq_q_wht_butterfly<VEC_SIZE, LOG_D>(q_reg[r]);
            #pragma unroll
            for (int i = 0; i < VEC_SIZE; ++i) q_reg[r][i] *= inv_sqrt_d;
        }
    }
#endif

    // ── SMEM path (cooperative tile). split_start already lower-bounds at
    //    scan_lo. Tile alignment keeps every warp on the same tile coord.
    const int loop_start = (split_start / TILE_TOKENS) * TILE_TOKENS;
#if TQ_VEC_SIZE_R == 0 && TQ_RING
    // Each row reads the ring from its own window start, the start the
    // single-token decode of its token uses: row r's is th_first + r. A tile
    // holding positions between the CTA's first and last rows' starts is
    // therefore a different tile for different rows, and is walked once per
    // row, each pass staging that row's values and folding only that row.
    // (The aging emit sums every row's score of a key in one store, so its
    // builds keep one pass and the first row's start.)
    const int ring_th_first = loader_tensors.ring_q != nullptr
        ? (loader_tensors.ring_w < 0 ? 0 : base_causal - loader_tensors.ring_w) : INT_MAX;
#endif
    for (int tile_start = loop_start; tile_start < split_end;
         tile_start += TILE_TOKENS) {
      int ring_passes = 1;
#if TQ_VEC_SIZE_R == 0 && TQ_RING
      if constexpr (!EMIT_AGING_SCORES && M > 1) {
          if (ring_th_first != INT_MAX && tile_start + TILE_TOKENS > ring_th_first
              && tile_start < ring_th_first + M - 1)
              ring_passes = M;
      }
#endif
      #pragma unroll 1
      for (int ring_pass = 0; ring_pass < ring_passes; ++ring_pass) {
        // Which row this pass folds (-1: every row).
        const int only_row = ring_passes > 1 ? ring_pass : -1;
        // TILE_TOKENS may exceed BDY — stride ty by BDY so each warp
        // loads ceil(TILE_TOKENS / BDY) tile-token rows. MTP path.
        #pragma unroll
        for (int tit = ty; tit < TILE_TOKENS; tit += BDY) {
            int global_token = tile_start + tit;
            bool valid = (global_token >= split_start)
                         && (global_token < split_end);
            int pidx = 0, entry = 0;
            if (valid) tq_compute_page_entry(global_token, p_start, page_size,
                                             page_indices, pidx, entry);
            SmemDtype* k_row = k_smem + tit * smem_stride;
#if TQ_VEC_SIZE_R == 0
            SmemDtype* v_row = v_smem + tit * smem_stride;
#endif
            if (valid) {
#if TQ_VEC_SIZE_R > 0
                Loader::template fill_k_smem<K_BIT_WIDTH, VEC_SIZE, VEC_R, TAIL_DIM>(
                    k_row, r_smem + tit * HEAD_DIM_R, tx, cache,
                    pidx, page_stride, entry, token_stride,
                    codec_smem, loader_tensors);
#else
                Loader::template fill_kv_smem_pair<K_BIT_WIDTH, V_BIT_WIDTH, VEC_SIZE>(
                    k_row, v_row, tx, cache, pidx, page_stride, entry,
                    token_stride, kv_head_idx, head_dim,
                    codec_smem, loader_tensors);
#endif
            } else {
                tq_zero_smem_slice<VEC_SIZE>(k_row, tx);
#if TQ_VEC_SIZE_R > 0
                tq_zero_smem_slice<VEC_R>(r_smem + tit * HEAD_DIM_R, tx);
#else
                tq_zero_smem_slice<VEC_SIZE>(v_row, tx);
#endif
            }
        }
        __syncthreads();
#if TQ_VEC_SIZE_R == 0 && TQ_RING
        // The s8 ring: a tile holding one of this pass's row's last ring_w
        // positions overwrites those rows after its codec fill.
        if constexpr (std::is_same_v<Loader, TkvDecodeLoader>) {
            if (loader_tensors.ring_q != nullptr) {
                const int rf = ring_th_first + (only_row > 0 ? only_row : 0);
                if (tile_start + TILE_TOKENS > rf) {
                    for (int tit = ty; tit < TILE_TOKENS; tit += BDY) {
                        const int t = tile_start + tit;
                        if (t < split_start || t >= split_end || t < rf) continue;
                        int pidx, entry;
                        tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
                        const int64_t ri = Loader::ring_entry(
                            loader_tensors, (int64_t)pidx * page_size + entry);
                        if (ri >= 0)
                            Loader::template ring_fill<VEC_SIZE>(
                                k_smem + tit * smem_stride, v_smem + tit * smem_stride, tx,
                                loader_tensors, ri, kv_head_idx, num_kv_heads, head_dim);
                    }
                    __syncthreads();
                }
            }
        }
#endif

        // Per-row Q.K^T scores. Mask combines split range + per-row
        // [row_lo_for(causal_r, sw), causal_r). RangePolicy controls
        // row_lo_for: FullAttention => 0 unconditionally; SWA =>
        // max(0, causal_r - sw). The kernel ALWAYS applies the mask
        // (rows >0 have higher row_lo than row 0, so the GRID-wide
        // scan_lo doesn't bound them).
        float s[M][TILE_TOKENS];
        // Per-row in-range bitmask + tile max (see the M=1 path).
        unsigned int mask[M];
        float m_tile[M];
        if constexpr (Loader::tile_softmax) {
            #pragma unroll
            for (int r = 0; r < M; ++r) { mask[r] = 0u; m_tile[r] = -1e30f; }
        }
        #pragma unroll
        for (int t = 0; t < TILE_TOKENS; ++t) {
            float kvals[VEC_SIZE];
            tq_load_smem_vec<VEC_SIZE>(kvals, k_smem + t * smem_stride, tx);
#if TQ_VEC_SIZE_R > 0
            float rvals[VEC_R];
            tq_load_smem_tail<VEC_R>(rvals, r_smem + t * HEAD_DIM_R, tx);
#endif
            int abs_t = tile_start + t;
            bool in_split = (abs_t >= split_start) && (abs_t < split_end);
            float row_sum = 0.0f;
            #pragma unroll
            for (int r = 0; r < M; ++r) {
                float dot = tq_dot_warp_reduce<VEC_SIZE>(q_reg[r], kvals);
#if TQ_VEC_SIZE_R > 0
                dot += tq_dot_warp_reduce<VEC_R>(q_tail_reg[r], rvals);
#endif
#if TQ_WINDOW_SPAN
                int causal_r = tq_span_causal(wspan, row_off + r);
#else
                int causal_r = base_causal + r;
#endif
                // Row r is the token at causal_r - 1.
                const TqScoreMod row_sm =
                    tq_score_mod_at(sm_base, causal_r - 1, batch_idx * M_TOTAL + row_off + r);
                dot = tq_rel_bias_add(
                    tq_score_mod(dot, tq_alibi_slope(row_sm, qo_head_idx), abs_t - (causal_r - 1)),
                    row_sm, qo_head_idx, abs_t - (causal_r - 1));
                int lo_r = RangePolicy::row_lo_for(causal_r, sliding_window);
                bool row_ok = (abs_t < causal_r) && (abs_t >= lo_r)
                              && (only_row < 0 || r == only_row);
                s[r][t] = (in_split && row_ok) ? dot : -1e9f;
                if constexpr (Loader::tile_softmax) {
                    if (in_split && row_ok) {
                        mask[r] |= (1u << t);
                        m_tile[r] = fmaxf(m_tile[r], dot);
                    }
                }
                if constexpr (EMIT_AGING_SCORES) {
                    if (in_split && row_ok) row_sum += dot;
                }
            }
            if constexpr (EMIT_AGING_SCORES) {
                if (tx == 0 && in_split) {
                    int rel = abs_t - aging_window_start;
                    if (rel >= 0 && rel < w_track) {
                        int off = batch_idx * num_qo_heads * w_track
                                + qo_head_idx * w_track + rel;
                        aging_scores_out[off] = row_sum;
                    }
                }
            }
        }
        __syncthreads();

        if constexpr (Loader::tile_softmax) {
            // One rescale per (row, tile); rows whose window misses this
            // tile entirely stay untouched.
            #pragma unroll
            for (int r = 0; r < M; ++r) {
                if (mask[r] != 0u)
                    tq_softmax_tile_rescale<VEC_SIZE>(m_state[r], d_state[r],
                                                      o_reg[r], m_tile[r]);
            }
            #pragma unroll
            for (int t = 0; t < TILE_TOKENS; ++t) {
                float vvals[VEC_SIZE];
                tq_load_smem_vec<VEC_SIZE>(vvals, v_smem + t * smem_stride, tx);
                #pragma unroll
                for (int r = 0; r < M; ++r) {
                    if (mask[r] & (1u << t)) {
                        tq_softmax_tile_accum<VEC_SIZE>(d_state[r], o_reg[r],
                                                        vvals, s[r][t], m_state[r]);
                    }
                }
            }
        } else {
            #pragma unroll
            for (int t = 0; t < TILE_TOKENS; ++t) {
                float vvals[VEC_SIZE];
                tq_load_smem_vec<VEC_SIZE>(vvals, v_smem + t * smem_stride, tx);
                int abs_t = tile_start + t;
                bool in_split = (abs_t >= split_start) && (abs_t < split_end);
                #pragma unroll
                for (int r = 0; r < M; ++r) {
#if TQ_WINDOW_SPAN
                    int causal_r = tq_span_causal(wspan, row_off + r);
#else
                    int causal_r = base_causal + r;
#endif
                    int lo_r = RangePolicy::row_lo_for(causal_r, sliding_window);
                    bool row_ok = (abs_t < causal_r) && (abs_t >= lo_r)
                                  && (only_row < 0 || r == only_row);
                    if (in_split && row_ok) {
                        tq_softmax_update<VEC_SIZE>(m_state[r], d_state[r], o_reg[r],
                                                    vvals, s[r][t]);
                    }
                }
            }
        }
        __syncthreads();
      }
    }

    // Write per-row partials (split-buffer, lane-strided body store).
    //   partial_o[o_off + i*BDX + tx] = o_reg[r][i]
    //   partial_lse[lse_off + 0|1]    = m|d  (tx == 0 only)
    #pragma unroll
    for (int r = 0; r < M; ++r) {
        int o_off = batch_idx * o_stride_batch
                  + split_idx * o_stride_split
                  + (row_off + r) * o_stride_row
                  + qo_head_idx * o_stride_head;
        #pragma unroll
        for (int i = 0; i < VEC_SIZE; ++i) {
            partial_o[o_off + i * BDX + tx] = o_reg[r][i];
        }
        if (tx == 0) {
            int lse_off = batch_idx * lse_stride_batch
                        + split_idx * lse_stride_split
                        + (row_off + r) * lse_stride_row
                        + qo_head_idx * lse_stride_head;
            partial_lse[lse_off + 0] = m_state[r];
            partial_lse[lse_off + 1] = d_state[r];
        }
    }
}


// ════════════════════════════════════════════════════════════════════
// Phase-2 reduce — split-buffer variant (gmem-sector R3).
//
// Reads the lane-strided partial-O alongside the dense (B,S,H,2)
// partial-LSE. Serves every Loader, MLA included, at
// HEAD_DIM_OUT = TQ_HEAD_DIM (the V / output width).
//
// Template params:
//   HEAD_DIM_OUT — compile-time; caller instantiates on TQ_HEAD_DIM.
//   EMIT_LSE     — when true, lane 0 writes per-(batch, qo_head)
//                  ``softmax-LSE = m_acc + log(d_acc)`` into ``lse_out``
//                  for external two-pass merges. All-empty splits =>
//                  LSE = -inf (matches SDPA convention).
// ════════════════════════════════════════════════════════════════════
static constexpr int TQ_HEAD_DIM = VEC_SIZE * BDX;

// TQ_REDUCE_NCHUNK — head-dim chunk parallelism for the single-token
// phase-2 reduce. The (B × H_q) grid is one block per (batch, head), so
// at small batch it leaves most of the device idle and the reduce runs
// latency-bound. Chunking the per-(batch, head) O walk over
// NCHUNK head-dim chunks multiplies the grid to B × H_q × NCHUNK
// blocks; each block re-derives the (m, d) merge from the tiny
// partial-LSE stream (redundant but only 2 fp32 / split) and walks
// ONLY its VEC/NCHUNK slice of partial-O. Same float ops in the same
// order per element → numerics identical to NCHUNK=1.
#ifndef TQ_REDUCE_NCHUNK
#define TQ_REDUCE_NCHUNK 1
#endif

template <int HEAD_DIM_OUT, bool EMIT_LSE = false, int NCHUNK = TQ_REDUCE_NCHUNK,
          auto STORE_MODE = false>
__global__ void tq_splitk_reduce_kernel_split(
    const float* __restrict__ partial_o,
    const float* __restrict__ partial_lse,
    TqIoDtype* __restrict__ o,
    const int num_splits,
    const int num_qo_heads,
    const int o_stride_batch_p, const int o_stride_split_p,
    const int o_stride_head_p,
    const int lse_stride_batch_p, const int lse_stride_split_p,
    const int lse_stride_head_p,
    const int o_stride_n, const int o_stride_h,
    TqSink attn_sink,
    float*       __restrict__ lse_out,
    const int lse_stride_n,
    // ── Hierarchical (two-level) reduce — EMIT_PARTIAL only ─────────────
    // When EMIT_PARTIAL, this launch reduces a SUB-RANGE of `num_splits`
    // (one of `num_groups` contiguous ranges) per block instead of the
    // whole split axis, and writes the unnormalized (m, d, o[VEC]) group
    // partial to `group_o`/`group_lse` (same lane-strided convention as
    // `partial_o`/`partial_lse`) instead of the final bf16 output. A
    // second, ordinary (EMIT_PARTIAL=false) launch over `num_groups`
    // "splits" then finishes the reduction — the existing single-level
    // kernel, unmodified, consuming the group partials as its input.
    // All group_* arguments are unused (and default-nullptr/0) when
    // EMIT_PARTIAL is false.
    float* __restrict__ group_o = nullptr,
    float* __restrict__ group_lse = nullptr,
    const int group_o_stride_batch = 0, const int group_o_stride_split = 0,
    const int group_o_stride_head = 0,
    const int group_lse_stride_batch = 0, const int group_lse_stride_split = 0,
    const int group_lse_stride_head = 0,
    const int num_groups = 0,
    const int4* __restrict__ plan_seq = nullptr,
    const TqIoDtype* __restrict__ out_gate = nullptr,
    const int out_gate_stride = 0)
{
    constexpr bool EMIT_PARTIAL = STORE_MODE == true;
    static_assert(HEAD_DIM_OUT % 32 == 0,
                  "HEAD_DIM_OUT must be a multiple of 32");
    constexpr int VEC_FULL = HEAD_DIM_OUT / 32;
    static_assert(VEC_FULL % NCHUNK == 0,
                  "TQ_REDUCE_NCHUNK must divide HEAD_DIM/32");
    // Per-block element count. Each block owns elements
    // i ∈ [chunk*VEC, (chunk+1)*VEC) of the lane-strided partial layout.
    constexpr int VEC = VEC_FULL / NCHUNK;

    // ── Multi-warp reduce (mid-context perf prototype) ──────────────────
    // Block layout: (32, NWARPS, 1). Each warp owns a strided subset of
    // the num_splits splits (warp `w` reads splits w, w+NWARPS, ...). All
    // warps accumulate (m, d, o[VEC]) independently in registers, then a
    // single inter-warp merge through SMEM produces the final per-block
    // result. The last warp (w=0) writes the bf16 output and (optionally)
    // the LSE.
    //
    // Why: one warp per (batch, head) leaves a grid of B*num_qo_heads
    // 32-thread blocks, which at small batch cannot fill the device and
    // stalls on the gmem partial reads with nothing else resident to
    // issue. NWARPS>1 keeps the same grid but gives each block NWARPS
    // concurrent gmem reads, hiding that latency without a larger grid.
    // The inter-warp merge is O(log2(NWARPS)) shared-memory round-trips
    // and amortises against the gmem-bound walk.
    constexpr int NWARPS = 8;
    static_assert((NWARPS & (NWARPS - 1)) == 0, "NWARPS must be power of 2");

    const int bx = blockIdx.x;
    const int tx = threadIdx.x;        // lane within warp (0..31)
    const int wy = threadIdx.y;        // warp index (0..NWARPS-1)
    // Grid = (B * H_q * NCHUNK) normally; EMIT_PARTIAL additionally folds
    // a `group` coordinate into the same axis as NCHUNK (NCHUNK == 1 for
    // every EMIT_PARTIAL launch, so this never double-counts).
    const int chunk = bx % NCHUNK;
    int bh = bx / NCHUNK;
    int group = 0;
    if constexpr (EMIT_PARTIAL) {
        group = bh % num_groups;
        bh = bh / num_groups;
    }
    const int batch_idx = bh / num_qo_heads;
    const int qo_head_idx = bh % num_qo_heads;
    // This block's element offset in the lane-strided partial layout.
    constexpr int VEC0 = VEC;  // silence unused when NCHUNK == 1
    const int ch_off = chunk * VEC0;

    // This block's split sub-range: the whole axis normally, or one of
    // `num_groups` contiguous chunks of it under EMIT_PARTIAL.
    int split_lo = 0, split_hi = num_splits;
    // A planned launch's slots are first read where an equal-length batch
    // puts them (num_splits per sequence, in order), in parallel with the
    // sequence's row: an extra dependent read ahead of the partials cost the
    // reduce 0.4 us at 8x2048. A sequence elsewhere refetches.
    int4 si = make_int4(0, num_splits, 0, 0);
    if (plan_seq != nullptr) {
        split_lo = batch_idx * num_splits;
        split_hi = split_lo + num_splits;
        si = plan_seq[batch_idx];
    }
    if constexpr (EMIT_PARTIAL) {
        int splits_per_group = (num_splits + num_groups - 1) / num_groups;
        split_lo = group * splits_per_group;
        split_hi = min(num_splits, split_lo + splits_per_group);
    }

    // Pre-wait out_gate load + expf before tq_pdl_enter(): out_gate was
    // written by qkv_proj prior to phase-1 decode, so its read and sigmoid
    // denominator overlap with phase-1's tail on sm_90+.
    float out_gate_denom[VEC];
    if constexpr (!EMIT_PARTIAL) {
        if (wy == 0 && out_gate != nullptr) {
            #pragma unroll
            for (int i = 0; i < VEC; ++i) {
                const int d = tx * VEC_FULL + ch_off + i;
                if (TQ_FUSE_OSCAR_OUT || d < LOGICAL_HEAD_DIM) {
                    const float g = tq_elem2float(
                        out_gate[(long long)batch_idx * out_gate_stride + qo_head_idx * LOGICAL_HEAD_DIM + d]);
                    out_gate_denom[i] = 1.0f + __expf(-g);
                }
            }
        }
    }
    tq_pdl_enter();

    // Per-warp accumulators (live in registers).
    float o_acc[VEC];
    #pragma unroll
    for (int i = 0; i < VEC; ++i) o_acc[i] = 0.0f;
    float m_acc = -1e30f, d_acc = 0.0f;

    // Strided walk over this block's split sub-range: warp wy merges
    // splits split_lo+wy, split_lo+wy+NWARPS, ... in that order. The walk
    // is a chain of L2 round trips, one per split, so each warp keeps the
    // next kPrefetch splits' (m, d, o) loads in flight in a register ring;
    // the merge order, and so every rounding, is the unpipelined walk's.
    constexpr int kPrefetch = 4;
    float pm[kPrefetch], pd[kPrefetch], po[kPrefetch][VEC];
    auto fetch = [&](int j, int s) {
        if (s < split_hi) {
            const int loff = batch_idx * lse_stride_batch_p
                           + s * lse_stride_split_p
                           + qo_head_idx * lse_stride_head_p;
            const int oo = batch_idx * o_stride_batch_p
                         + s * o_stride_split_p
                         + qo_head_idx * o_stride_head_p
                         + ch_off * 32;
            const float2 lse2 = *reinterpret_cast<const float2*>(partial_lse + loff);
            pm[j] = lse2.x;
            pd[j] = lse2.y;
            // Lane-strided layout: lane k owns elements (ch_off+i)*32+k.
            // Successive lanes load successive fp32 → 4 sectors / instr.
            // A null split's O is read and never used.
            #pragma unroll
            for (int i = 0; i < VEC; ++i) po[j][i] = partial_o[oo + i * 32 + tx];
        } else {
            pm[j] = -1e30f;
            pd[j] = 0.0f;
        }
    };
    #pragma unroll
    for (int j = 0; j < kPrefetch; ++j) fetch(j, split_lo + wy + j * NWARPS);
    if (plan_seq != nullptr) {
        if (si.x != split_lo || si.y != num_splits) {
            split_lo = si.x;
            split_hi = si.x + si.y;
            #pragma unroll
            for (int j = 0; j < kPrefetch; ++j) fetch(j, split_lo + wy + j * NWARPS);
        }
    }
    for (int s0 = split_lo + wy; s0 < split_hi; s0 += kPrefetch * NWARPS) {
        #pragma unroll
        for (int j = 0; j < kPrefetch; ++j) {
            const float m_s = pm[j], d_s = pd[j];
            float o_s[VEC];
            #pragma unroll
            for (int i = 0; i < VEC; ++i) o_s[i] = po[j][i];
            fetch(j, s0 + (j + kPrefetch) * NWARPS);
            if (d_s == 0.0f) continue;
            tq_split_merge_step(m_acc, d_acc, o_acc, m_s, d_s, o_s);
        }
    }

    // ── Inter-warp merge through SMEM ───────────────────────────────────
    // Layout per (batch,head) block:
    //   smem_lse[NWARPS][2]    (m, d) per warp     →  2 * NWARPS floats
    //   smem_o[NWARPS][32][VEC]  o-vec per warp,   →  NWARPS * 32 * VEC floats
    //                           lane-major
    extern __shared__ float smem[];
    float* smem_lse = smem;                    // 2 * NWARPS floats
    float* smem_o   = smem + 2 * NWARPS;       // NWARPS * 32 * VEC floats

    if (tx == 0) {
        smem_lse[wy * 2 + 0] = m_acc;
        smem_lse[wy * 2 + 1] = d_acc;
    }
    #pragma unroll
    for (int i = 0; i < VEC; ++i) {
        // smem_o[wy][lane=tx][i]  = o_acc[i]
        smem_o[((wy * 32) + tx) * VEC + i] = o_acc[i];
    }
    __syncthreads();

    // Warp 0 reads all NWARPS partials and merges. Other warps idle.
    if (wy == 0) {
        // Re-init accumulators (warp 0 already had its own partial; we
        // re-read from SMEM to keep the merge symmetric and avoid a
        // special case for w=0).
        float m_m = -1e30f, d_m = 0.0f;
        float o_m[VEC];
        #pragma unroll
        for (int i = 0; i < VEC; ++i) o_m[i] = 0.0f;

        #pragma unroll
        for (int w = 0; w < NWARPS; ++w) {
            float m_s = smem_lse[w * 2 + 0];
            float d_s = smem_lse[w * 2 + 1];
            if (d_s == 0.0f) continue;
            float o_s[VEC];
            #pragma unroll
            for (int i = 0; i < VEC; ++i) o_s[i] = smem_o[((w * 32) + tx) * VEC + i];
            tq_split_merge_step(m_m, d_m, o_m, m_s, d_s, o_s);
        }

        if constexpr (EMIT_PARTIAL) {
            // Unnormalized group partial: no attn_sink, no divide, no
            // bf16 cast — a second (EMIT_PARTIAL=false) launch over
            // `num_groups` finishes the reduction exactly as it would
            // over ordinary splits.
            int go_off = batch_idx * group_o_stride_batch
                       + group * group_o_stride_split
                       + qo_head_idx * group_o_stride_head;
            #pragma unroll
            for (int i = 0; i < VEC; ++i) {
                group_o[go_off + i * 32 + tx] = o_m[i];
            }
            if (tx == 0) {
                int gl_off = batch_idx * group_lse_stride_batch
                           + group * group_lse_stride_split
                           + qo_head_idx * group_lse_stride_head;
                group_lse[gl_off + 0] = m_m;
                group_lse[gl_off + 1] = d_m;
            }
        } else {
            // Apply attention sink ONCE (per chunk — every chunk derives
            // the same (m, d) from the same LSE stream, so inv_d is
            // identical).
            tq_apply_attn_sink(d_m, m_m, attn_sink, batch_idx, qo_head_idx);

            float inv_d = (d_m > 0.0f) ? (1.0f / d_m) : 0.0f;
            // Element index: partial slot (ch_off+i, lane tx) holds output
            // dim (tx * VEC_FULL + ch_off + i). An OSCAR-fused launch points
            // `o` at the rotation's input buffer, which carries every
            // physical dim: the rotation reads the padding lanes too.
            #pragma unroll
            for (int i = 0; i < VEC; ++i) {
                const int d = tx * VEC_FULL + ch_off + i;
                if (TQ_FUSE_OSCAR_OUT || d < LOGICAL_HEAD_DIM) {
                    const int offset = batch_idx * o_stride_n + qo_head_idx * o_stride_h + d;
                    float val = o_m[i] * inv_d;
                    if (out_gate != nullptr) {
                        val /= out_gate_denom[i];
                    }
                    const auto rounded = tq_float2elem<TqIoDtype>(val);
                    if constexpr (STORE_MODE == kTqRoundedFloatStore)
                        reinterpret_cast<float*>(o)[offset] = tq_elem2float(rounded);
                    else
                        o[offset] = rounded;
                }
            }

            if constexpr (EMIT_LSE) {
                if (tx == 0 && chunk == 0) {
                    float lse_val = (d_m > 0.0f) ? (m_m + __logf(d_m))
                                                 : -INFINITY;
                    lse_out[batch_idx * lse_stride_n + qo_head_idx] = lse_val;
                }
            }
        }
    }
}


// ════════════════════════════════════════════════════════════════════
// tq_splitk_reduce_rot_kernel — the block split reduce (NCHUNK = 1, no group stage), whose finish also applies
// the value rotation and the output gate of a visit whose cache stores V rotated:
//     y[j] = (sum_k x[k] * rot[k][j]) * sigmoid(gate[j])     per (row, head), x = the reduce's own rounded output.
// The split walk and both merges are tq_splitk_reduce_kernel_split's, step for step, so x is the bits that kernel
// writes. The product runs in fp32 FMAs over the rounded x (the shipped rotate-gate launch rounds x the same way
// and accumulates in fp32), and y is rounded once into `o`.
//
// A separate launch for the rotation costs a dependent kernel boundary plus a cold read of the matrix; here the
// matrix and gate are requested before the split walk, so their latency hides behind the partials' reads.
// 256 threads: thread t owns output column j = t % HEAD_DIM and the k range [half * 64, half * 64 + 64).
// ════════════════════════════════════════════════════════════════════
template <int HEAD_DIM_OUT, bool EMIT_LSE>
__global__ void tq_splitk_reduce_rot_kernel(
    const float* __restrict__ partial_o,
    const float* __restrict__ partial_lse,
    TqIoDtype* __restrict__ o,
    const int num_splits,
    const int num_qo_heads,
    const int o_stride_batch_p, const int o_stride_split_p,
    const int o_stride_head_p,
    const int lse_stride_batch_p, const int lse_stride_split_p,
    const int lse_stride_head_p,
    const int o_stride_n, const int o_stride_h,
    TqSink attn_sink,
    float*       __restrict__ lse_out,
    const int lse_stride_n,
    const int4* __restrict__ plan_seq,
    TqRotGate rg)
{
    static_assert(HEAD_DIM_OUT == 128, "the fused rotation is written for 128-wide heads");
    constexpr int VEC = HEAD_DIM_OUT / 32;
    constexpr int NWARPS = 8;
    constexpr int KHALF = HEAD_DIM_OUT / 2;

    const int bx = blockIdx.x;
    const int tx = threadIdx.x;
    const int wy = threadIdx.y;
    const int tid = wy * 32 + tx;
    const int batch_idx = bx / num_qo_heads;
    const int qo_head_idx = bx % num_qo_heads;

    int split_lo = 0, split_hi = num_splits;
    int4 si = make_int4(0, num_splits, 0, 0);
    if (plan_seq != nullptr) {
        split_lo = batch_idx * num_splits;
        split_hi = split_lo + num_splits;
        si = plan_seq[batch_idx];
    }

    // The epilogue's operands, requested first.
    const int col = tid & (HEAD_DIM_OUT - 1);
    const int half = tid / HEAD_DIM_OUT;
    float rv[KHALF];
    {
        const long long head_off =
            rg.rot_head_stride != 0 ? (long long)(qo_head_idx / rg.rot_gqa) * rg.rot_head_stride : 0;
        const long long base = head_off + (long long)half * KHALF * HEAD_DIM_OUT + col;
        if (rg.rot_fp32) {
            const float* r = reinterpret_cast<const float*>(rg.rot) + base;
            #pragma unroll
            for (int k = 0; k < KHALF; ++k) rv[k] = r[k * HEAD_DIM_OUT];
        } else {
            const TqIoDtype* r = reinterpret_cast<const TqIoDtype*>(rg.rot) + base;
            #pragma unroll
            for (int k = 0; k < KHALF; ++k) rv[k] = tq_elem2float(r[k * HEAD_DIM_OUT]);
        }
    }
    float gv = 0.0f;
    if (half == 0 && rg.gate != nullptr)
        gv = tq_elem2float(rg.gate[(long long) batch_idx * rg.gate_stride + qo_head_idx * HEAD_DIM_OUT + col]);

    float o_acc[VEC];
    #pragma unroll
    for (int i = 0; i < VEC; ++i) o_acc[i] = 0.0f;
    float m_acc = -1e30f, d_acc = 0.0f;

    constexpr int kPrefetch = 4;
    float pm[kPrefetch], pd[kPrefetch], po[kPrefetch][VEC];
    auto fetch = [&](int j, int s) {
        if (s < split_hi) {
            const int loff = batch_idx * lse_stride_batch_p
                           + s * lse_stride_split_p
                           + qo_head_idx * lse_stride_head_p;
            const int oo = batch_idx * o_stride_batch_p
                         + s * o_stride_split_p
                         + qo_head_idx * o_stride_head_p;
            const float2 lse2 = *reinterpret_cast<const float2*>(partial_lse + loff);
            pm[j] = lse2.x;
            pd[j] = lse2.y;
            #pragma unroll
            for (int i = 0; i < VEC; ++i) po[j][i] = partial_o[oo + i * 32 + tx];
        } else {
            pm[j] = -1e30f;
            pd[j] = 0.0f;
        }
    };
    #pragma unroll
    for (int j = 0; j < kPrefetch; ++j) fetch(j, split_lo + wy + j * NWARPS);
    if (plan_seq != nullptr) {
        if (si.x != split_lo || si.y != num_splits) {
            split_lo = si.x;
            split_hi = si.x + si.y;
            #pragma unroll
            for (int j = 0; j < kPrefetch; ++j) fetch(j, split_lo + wy + j * NWARPS);
        }
    }
    for (int s0 = split_lo + wy; s0 < split_hi; s0 += kPrefetch * NWARPS) {
        #pragma unroll
        for (int j = 0; j < kPrefetch; ++j) {
            const float m_s = pm[j], d_s = pd[j];
            float o_s[VEC];
            #pragma unroll
            for (int i = 0; i < VEC; ++i) o_s[i] = po[j][i];
            fetch(j, s0 + (j + kPrefetch) * NWARPS);
            if (d_s == 0.0f) continue;
            tq_split_merge_step(m_acc, d_acc, o_acc, m_s, d_s, o_s);
        }
    }

    extern __shared__ float smem[];
    float* smem_lse = smem;
    float* smem_o   = smem + 2 * NWARPS;
    __shared__ float s_x[HEAD_DIM_OUT];
    __shared__ float s_part[2][HEAD_DIM_OUT];

    if (tx == 0) {
        smem_lse[wy * 2 + 0] = m_acc;
        smem_lse[wy * 2 + 1] = d_acc;
    }
    #pragma unroll
    for (int i = 0; i < VEC; ++i) smem_o[((wy * 32) + tx) * VEC + i] = o_acc[i];
    __syncthreads();

    if (wy == 0) {
        float m_m = -1e30f, d_m = 0.0f;
        float o_m[VEC];
        #pragma unroll
        for (int i = 0; i < VEC; ++i) o_m[i] = 0.0f;
        #pragma unroll
        for (int w = 0; w < NWARPS; ++w) {
            float m_s = smem_lse[w * 2 + 0];
            float d_s = smem_lse[w * 2 + 1];
            if (d_s == 0.0f) continue;
            float o_s[VEC];
            #pragma unroll
            for (int i = 0; i < VEC; ++i) o_s[i] = smem_o[((w * 32) + tx) * VEC + i];
            tq_split_merge_step(m_m, d_m, o_m, m_s, d_s, o_s);
        }
        tq_apply_attn_sink(d_m, m_m, attn_sink, batch_idx, qo_head_idx);
        const float inv_d = (d_m > 0.0f) ? (1.0f / d_m) : 0.0f;
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            const int d = tx * VEC + i;
            s_x[d] = tq_elem2float(tq_float2elem<TqIoDtype>(o_m[i] * inv_d));
        }
        if constexpr (EMIT_LSE) {
            if (tx == 0) {
                float lse_val = (d_m > 0.0f) ? (m_m + __logf(d_m)) : -INFINITY;
                lse_out[batch_idx * lse_stride_n + qo_head_idx] = lse_val;
            }
        }
    }
    __syncthreads();

    float acc = 0.0f;
    #pragma unroll
    for (int k = 0; k < KHALF; ++k) acc = fmaf(s_x[half * KHALF + k], rv[k], acc);
    s_part[half][col] = acc;
    __syncthreads();
    if (half == 0) {
        float y = s_part[0][col] + s_part[1][col];
        if (rg.gate != nullptr) y = y / (1.0f + __expf(-gv));
        o[batch_idx * o_stride_n + qo_head_idx * o_stride_h + col] = tq_float2elem<TqIoDtype>(y);
    }
}


// Phase-2 reduce for a few splits: one warp per (batch, qo head, head-dim
// chunk), several warps to a block. tq_splitk_reduce_kernel_split gives each
// (batch, head) a block of 8 warps, warp w merging splits w, w + 8, ..., and
// then merges the warps' states in order through SMEM. With at most 8 splits
// each of those warps holds one split or none, so one warp can run that
// kernel's arithmetic itself: each split through both of its merge steps (into
// an empty warp state, then into the running merge), so even a -0 or a NaN
// comes out the same. That saves the SMEM round trip, the CTA barrier and seven
// warps that load nothing. All the splits' loads are issued before the first
// merge. Past a few splits one warp's serial merges cost more than they save,
// and the block reduce serves (see tq_launch_split_reduce).
template <int HEAD_DIM_OUT, bool EMIT_LSE, int VEC, int MAX_SPLITS>
__global__ void tq_splitk_reduce_kernel_warp(
    const float* __restrict__ partial_o,
    const float* __restrict__ partial_lse,
    TqIoDtype* __restrict__ o,
    const int num_splits, const int num_qo_heads, const int nchunk, const int total_warps,
    const int o_stride_batch_p, const int o_stride_split_p, const int o_stride_head_p,
    const int lse_stride_batch_p, const int lse_stride_split_p, const int lse_stride_head_p,
    const int o_stride_n, const int o_stride_h,
    TqSink attn_sink,
    float* __restrict__ lse_out, const int lse_stride_n,
    // A planned launch's per-sequence {first slot, chunks}: as in
    // tq_splitk_reduce_kernel_split. A sequence of more than MAX_SPLITS
    // chunks (a long one in a launch tuned for few) is merged in the block
    // reduce's order too (tq_merge_slots_in_reduce_order).
    const int4* __restrict__ plan_seq = nullptr,
    const TqIoDtype* __restrict__ out_gate = nullptr,
    const int out_gate_stride = 0)
{
    static_assert(MAX_SPLITS <= 8, "one split per warp of the block reduce");
    constexpr int VEC_FULL = HEAD_DIM_OUT / 32;
    static_assert(VEC_FULL % VEC == 0, "the chunk must divide HEAD_DIM/32");
    const int wid = blockIdx.x * blockDim.y + threadIdx.y;
    if (wid >= total_warps) return;
    const int tx = threadIdx.x;
    const int chunk = wid % nchunk;
    const int bh = wid / nchunk;
    const int batch_idx = bh / num_qo_heads;
    const int qo_head_idx = bh % num_qo_heads;
    const int ch_off = chunk * VEC;
    const int lbase = batch_idx * lse_stride_batch_p + qo_head_idx * lse_stride_head_p;
    // Lane-strided layout: lane k owns elements (ch_off + i) * 32 + k.
    const int obase = batch_idx * o_stride_batch_p + qo_head_idx * o_stride_head_p
                    + ch_off * 32 + tx;
    // As in tq_splitk_reduce_kernel_split, a planned launch first reads the
    // equal-length slots in parallel with the sequence's row.
    int s0 = plan_seq != nullptr ? batch_idx * num_splits : 0, ns = num_splits;
    const int4 si = plan_seq != nullptr ? plan_seq[batch_idx] : make_int4(s0, ns, 0, 0);
    float out_gate_denom[VEC];
    if (out_gate != nullptr) {
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            const int d = tx * VEC_FULL + ch_off + i;
            if (TQ_FUSE_OSCAR_OUT || d < LOGICAL_HEAD_DIM) {
                const float g = tq_elem2float(
                    out_gate[(long long)batch_idx * out_gate_stride + qo_head_idx * LOGICAL_HEAD_DIM + d]);
                out_gate_denom[i] = 1.0f + __expf(-g);
            }
        }
    }
    tq_pdl_enter();
    float m_m = -1e30f, d_m = 0.0f, o_m[VEC];
    float pm[MAX_SPLITS], pd[MAX_SPLITS], po[MAX_SPLITS][VEC];
    auto load_slots = [&]() {
        #pragma unroll
        for (int s = 0; s < MAX_SPLITS; ++s) {
            if (s < ns) {
                const int loff = lbase + (s0 + s) * lse_stride_split_p;
                pm[s] = partial_lse[loff + 0];
                pd[s] = partial_lse[loff + 1];
                #pragma unroll
                for (int i = 0; i < VEC; ++i)
                    po[s][i] = partial_o[obase + (s0 + s) * o_stride_split_p + i * 32];
            } else {
                pm[s] = -1e30f;
                pd[s] = 0.0f;
            }
        }
    };
    load_slots();
    const bool moved = si.x != s0 || si.y != ns;
    s0 = si.x;
    ns = si.y;
    if (ns > MAX_SPLITS) {
        tq_merge_slots_in_reduce_order<VEC>(
            s0, ns, m_m, d_m, o_m, [&](int sl, float& m, float& d, float (&ov)[VEC]) {
                const int loff = lbase + sl * lse_stride_split_p;
                m = partial_lse[loff + 0];
                d = partial_lse[loff + 1];
                #pragma unroll
                for (int i = 0; i < VEC; ++i) ov[i] = partial_o[obase + sl * o_stride_split_p + i * 32];
            });
    } else {
    if (moved) load_slots();
    // Split s through the block reduce's two steps, op for op: into warp s's
    // empty state (its walk), then that state into the running merge (the
    // warp merge), each skipped when its d is 0.
    #pragma unroll
    for (int i = 0; i < VEC; ++i) o_m[i] = 0.0f;
    #pragma unroll
    for (int s = 0; s < MAX_SPLITS; ++s) {
        float m_w = -1e30f, d_w = 0.0f, o_w[VEC];
        #pragma unroll
        for (int i = 0; i < VEC; ++i) o_w[i] = 0.0f;
        if (pd[s] != 0.0f) tq_split_merge_step(m_w, d_w, o_w, pm[s], pd[s], po[s]);
        if (d_w != 0.0f) tq_split_merge_step(m_m, d_m, o_m, m_w, d_w, o_w);
    }
    }

    tq_apply_attn_sink(d_m, m_m, attn_sink, batch_idx, qo_head_idx);
    const float inv_d = (d_m > 0.0f) ? (1.0f / d_m) : 0.0f;
    #pragma unroll
    for (int i = 0; i < VEC; ++i) {
        const int d = tx * VEC_FULL + ch_off + i;
        if (TQ_FUSE_OSCAR_OUT || d < LOGICAL_HEAD_DIM) {
            float val = o_m[i] * inv_d;
            if (out_gate != nullptr) {
                val /= out_gate_denom[i];
            }
            o[batch_idx * o_stride_n + qo_head_idx * o_stride_h + d] =
                tq_float2elem<TqIoDtype>(val);
        }
    }
    if constexpr (EMIT_LSE) {
        if (tx == 0 && chunk == 0)
            lse_out[batch_idx * lse_stride_n + qo_head_idx] =
                (d_m > 0.0f) ? (m_m + __logf(d_m)) : -INFINITY;
    }
}


// ════════════════════════════════════════════════════════════════════
// Phase-2 reduce — split-buffer MTP variant (per-row reduction).
//
// Grid: (num_seqs * M * num_qo_heads,), block (32, NWARPS).
// Reads the same lane-strided partial-O layout as the single-token
// reduce, with an extra row dim. The body store from the MTP kernel
// writes lane k → element i*32+k in [partial_o + o_off + i*BDX + tx].
//
// Multi-warp reduce (NWARPS tuning axis, mirroring
// tq_splitk_reduce_kernel_split). One block owns one (seq, row, head):
// warp `wy` reads splits wy, wy+NWARPS, ... and accumulates (m, d,
// o[VEC]) in registers; a single inter-warp SMEM merge in warp 0
// produces the final result and writes the bf16 output (+ optional
// LSE). At NWARPS=1 the lone warp re-reads its own partial from SMEM
// (same float ops, same order as a merge-free reduce) and the strided
// walk degenerates to the dense `for s in [0, num_splits)` loop.
//
// SMEM (dynamic): 2*NWARPS lse floats + NWARPS*32*VEC o floats. At
// NWARPS=1, HEAD_DIM=128 (VEC=4) that is 2 + 128 = 130 fp32 = 520 B.
// ════════════════════════════════════════════════════════════════════
template <int HEAD_DIM_OUT, int NWARPS, bool EMIT_LSE = false>
__global__ void tq_splitk_reduce_kernel_split_mtp(
    const float* __restrict__ partial_o,
    const float* __restrict__ partial_lse,
    TqIoDtype* __restrict__ o,
    const int num_splits,
    const int num_qo_heads, const int block_m,
    const int o_stride_batch_p, const int o_stride_split_p,
    const int o_stride_row_p, const int o_stride_head_p,
    const int lse_stride_batch_p, const int lse_stride_split_p,
    const int lse_stride_row_p, const int lse_stride_head_p,
    const int o_stride_seq, const int o_stride_tok, const int o_stride_h,
    TqSink attn_sink,
    float*       __restrict__ lse_out,
    const int lse_stride_seq, const int lse_stride_tok,
    const TqIoDtype* __restrict__ out_gate = nullptr,
    const int out_gate_stride = 0)
{
    static_assert(HEAD_DIM_OUT % 32 == 0,
                  "HEAD_DIM_OUT must be a multiple of 32");
    static_assert((NWARPS & (NWARPS - 1)) == 0, "NWARPS must be power of 2");
    constexpr int VEC = HEAD_DIM_OUT / 32;

    const int bx = blockIdx.x;
    const int tx = threadIdx.x;        // lane within warp (0..31)
    const int wy = threadIdx.y;        // warp index (0..NWARPS-1)

    int t0 = bx;
    const int qo_head_idx = t0 % num_qo_heads;
    t0 /= num_qo_heads;
    const int row = t0 % block_m;
    const int batch_idx = t0 / block_m;

    // Pre-wait out_gate load + expf before tq_pdl_enter() so it overlaps with phase-1 verify tail on sm_90+.
    float out_gate_denom[VEC];
    if (wy == 0 && out_gate != nullptr) {
        const long long g_row = (long long)(batch_idx * block_m + row) * out_gate_stride
                              + (long long)qo_head_idx * LOGICAL_HEAD_DIM;
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            const int d = tx * VEC + i;
            if (TQ_FUSE_OSCAR_OUT || d < LOGICAL_HEAD_DIM) {
                const float g = tq_elem2float(out_gate[g_row + d]);
                out_gate_denom[i] = 1.0f + __expf(-g);
            }
        }
    }
    tq_pdl_enter();

    // Per-warp accumulators (live in registers).
    float o_acc[VEC];
    #pragma unroll
    for (int i = 0; i < VEC; ++i) o_acc[i] = 0.0f;
    float m_acc = -1e30f, d_acc = 0.0f;

    // Strided walk: warp wy reads splits wy, wy+NWARPS, wy+2*NWARPS, ...
    for (int s = wy; s < num_splits; s += NWARPS) {
        int loff = batch_idx * lse_stride_batch_p
                 + s * lse_stride_split_p
                 + row * lse_stride_row_p
                 + qo_head_idx * lse_stride_head_p;
        float m_s = partial_lse[loff + 0];
        float d_s = partial_lse[loff + 1];
        if (d_s == 0.0f) continue;

        float m_prev = m_acc;
        m_acc = fmaxf(m_acc, m_s);
        float scale_prev = __expf(m_prev - m_acc);
        float scale_s    = __expf(m_s    - m_acc);
        d_acc = d_acc * scale_prev + d_s * scale_s;

        int oo = batch_idx * o_stride_batch_p
               + s * o_stride_split_p
               + row * o_stride_row_p
               + qo_head_idx * o_stride_head_p;
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            float o_s = partial_o[oo + i * 32 + tx];
            o_acc[i] = o_acc[i] * scale_prev + o_s * scale_s;
        }
    }

    // ── Inter-warp merge through SMEM ───────────────────────────────────
    // Layout per (seq, row, head) block:
    //   smem_lse[NWARPS][2]      (m, d) per warp
    //   smem_o[NWARPS][32][VEC]  o-vec per warp, lane-major
    extern __shared__ float smem[];
    float* smem_lse = smem;                    // 2 * NWARPS floats
    float* smem_o   = smem + 2 * NWARPS;       // NWARPS * 32 * VEC floats

    if (tx == 0) {
        smem_lse[wy * 2 + 0] = m_acc;
        smem_lse[wy * 2 + 1] = d_acc;
    }
    #pragma unroll
    for (int i = 0; i < VEC; ++i) {
        smem_o[((wy * 32) + tx) * VEC + i] = o_acc[i];
    }
    __syncthreads();

    // Warp 0 reads all NWARPS partials and merges. Other warps idle.
    if (wy == 0) {
        float m_m = -1e30f, d_m = 0.0f;
        float o_m[VEC];
        #pragma unroll
        for (int i = 0; i < VEC; ++i) o_m[i] = 0.0f;

        #pragma unroll
        for (int w = 0; w < NWARPS; ++w) {
            float m_s = smem_lse[w * 2 + 0];
            float d_s = smem_lse[w * 2 + 1];
            if (d_s == 0.0f) continue;

            float m_prev = m_m;
            m_m = fmaxf(m_m, m_s);
            float scale_prev = __expf(m_prev - m_m);
            float scale_s    = __expf(m_s    - m_m);
            d_m = d_m * scale_prev + d_s * scale_s;

            #pragma unroll
            for (int i = 0; i < VEC; ++i) {
                float o_s = smem_o[((w * 32) + tx) * VEC + i];
                o_m[i] = o_m[i] * scale_prev + o_s * scale_s;
            }
        }

        tq_apply_attn_sink(d_m, m_m, attn_sink, batch_idx * block_m + row, qo_head_idx);

        float inv_d = (d_m > 0.0f) ? (1.0f / d_m) : 0.0f;
        // An OSCAR-fused launch points `o` at the rotation's input buffer,
        // which carries every physical dim (see the single-token reduce).
        #pragma unroll
        for (int i = 0; i < VEC; ++i) {
            const int d = tx * VEC + i;
            if (TQ_FUSE_OSCAR_OUT || d < LOGICAL_HEAD_DIM) {
                float val = o_m[i] * inv_d;
                if (out_gate != nullptr) {
                    val /= out_gate_denom[i];
                }
                o[batch_idx * o_stride_seq + row * o_stride_tok
                  + qo_head_idx * o_stride_h + d] =
                    tq_float2elem<TqIoDtype>(val);
            }
        }

        if constexpr (EMIT_LSE) {
            if (tx == 0) {
                float lse_val = (d_m > 0.0f) ? (m_m + __logf(d_m))
                                             : -INFINITY;
                lse_out[batch_idx * lse_stride_seq
                        + row * lse_stride_tok
                        + qo_head_idx] = lse_val;
            }
        }
    }
}


// Pick the RangePolicy at compile time from TQ_RANGE_POLICY.
#if TQ_RANGE_POLICY == 1
using ActiveRangePolicy = RangePolicy_SWA;
#else
using ActiveRangePolicy = RangePolicy_FullAttention;
#endif

// The entries' kernels and constants, by role.
#include "_turbo_attn_decode_streamk_gqa.cuh"
#include "_turbo_attn_decode_kernels.cuh"

#ifndef TQ_DEVICE_ONLY
// ════════════════════════════════════════════════════════════════════
// Host wrappers. A device-only module (tkv/kernels/_devmod.py) compiles
// the kernels above without torch; its instantiations and constants come
// from _turbo_attn_decode_kernels.cuh.
// ════════════════════════════════════════════════════════════════════
#include "_turbo_attn_decode_host.h"

// This build as the launch pipeline's variant: its own constants and the
// host stubs of its kernels.
static const tq_host::Variant& tq_decode_in_process_variant()
{
    static const tq_host::Variant* const v = [] {
        auto* p = new tq_host::Variant();
        p->m = tq_decode_meta_value();
        p->k = tq_decode_kernel_table();
        p->stubs = true;
        p->file = "in-process decode extension";
#if TQ_TABLE_CODEC
        cudaFuncAttributes fa{};
        cudaFuncGetAttributes(&fa, p->k.k[kTqAttendCodec]);
        p->attend_static_smem = (int)fa.sharedSizeBytes;
#endif
        return p;
    }();
    return *v;
}
static const __nv_bfloat16* tq_oscar_matrix_ptr(
    const c10::optional<torch::Tensor>& matrix_opt,
    const char* name,
    int num_qo_heads,
    int head_dim,
    int* group = nullptr)
{
    if (group != nullptr) *group = 1;
    if (!matrix_opt.has_value()) return nullptr;
    const torch::Tensor& matrix = matrix_opt.value();
    TORCH_CHECK(matrix.is_cuda(), name, " must be a CUDA tensor");
    TORCH_CHECK(matrix.scalar_type() == torch::kBFloat16, name, " must be bf16");
    TORCH_CHECK(matrix.is_contiguous(), name, " must be contiguous");
    TORCH_CHECK(matrix.dim() == 3, name, " must have shape (Hm, D, D)");
    const int hm = (int)matrix.size(0);
    TORCH_CHECK(hm > 0 && num_qo_heads % hm == 0
                && (group != nullptr || hm == num_qo_heads)
                && matrix.size(1) == head_dim && matrix.size(2) == head_dim,
                name, " must have shape (", num_qo_heads,
                group != nullptr ? " or a divisor of it" : "", ", ", head_dim,
                ", ", head_dim, ")");
    if (group != nullptr) *group = num_qo_heads / hm;
    return reinterpret_cast<const __nv_bfloat16*>(matrix.data_ptr());
}


// s8 ring arguments of the codec decode entry points (see
// TkvDecodeLoader::LoaderTensors), validated once for both.
struct TqRingPtrs {
    const int8_t* q = nullptr;
    const float* s = nullptr;
    const int32_t* tag = nullptr;
    bool on = false;
};

static TqRingPtrs tq_ring_ptrs(
    const c10::optional<torch::Tensor>& ring_q_opt,
    const c10::optional<torch::Tensor>& ring_s_opt,
    const c10::optional<torch::Tensor>& ring_tag_opt,
    int num_kv_heads, int head_dim, int ring_w, int ring_entries)
{
    TqRingPtrs r;
    r.on = ring_q_opt.has_value();
    TORCH_CHECK(r.on == ring_s_opt.has_value() && r.on == ring_tag_opt.has_value(),
                "s8 ring: pass ring_q, ring_s and ring_tag together");
    if (!r.on) return r;
    const auto& rq = ring_q_opt.value();
    const auto& rs = ring_s_opt.value();
    const auto& rt = ring_tag_opt.value();
    TORCH_CHECK(TQ_RING, "s8 ring passed to a build compiled without TQ_RING");
    TORCH_CHECK(VEC_SIZE < 16, "s8 ring covers head_dim <= 256");
    TORCH_CHECK(TQ_VEC_SIZE_R == 0, "s8 ring does not cover the score-tail (partial rotary) layout");
    const int64_t rows = ring_entries;
    TORCH_CHECK(rq.scalar_type() == torch::kInt8 && rq.is_contiguous() && rq.dim() == 4
                    && rq.size(0) == 2 && rq.size(1) == rows && rq.size(2) == num_kv_heads
                    && rq.size(3) == head_dim,
                "ring_q must be (2, entries, num_kv_heads, head_dim) int8");
    TORCH_CHECK(rs.scalar_type() == torch::kFloat32 && rs.is_contiguous()
                    && rs.numel() == 2 * rows * num_kv_heads,
                "ring_s must be (2, rows, num_kv_heads) float32");
    const int64_t want_tag = ring_w < 0 ? (rows + TQ_RING_MAP + (TQ_RING_MAP >> 5))
                                        : (rows + TQ_RING_MAP);
    TORCH_CHECK(rt.scalar_type() == torch::kInt32 && rt.is_contiguous() && rt.numel() == want_tag,
                "ring_tag must be int32: one entry per ring row, chunk map"
                " (plus kept bitmap when ring_w == -1)");
    TORCH_CHECK((ring_w >= 1 || ring_w == -1) && ring_entries > 0,
                "s8 ring: w >= 1 (or -1 for arbitrary-position), entries > 0");
    r.q = rq.data_ptr<int8_t>();
    r.s = rs.data_ptr<float>();
    r.tag = rt.data_ptr<int32_t>();
    return r;
}

#if TQ_ALIBI
// The per-local-query-head slopes of an ALiBi build: one fp32 per query head.
static const float* tq_alibi_ptr(const c10::optional<torch::Tensor>& opt, int num_qo_heads)
{
    TORCH_CHECK(opt.has_value(), "this kernel was compiled for ALiBi: alibi_slopes is required");
    const torch::Tensor& t = opt.value();
    TORCH_CHECK(t.is_cuda() && t.scalar_type() == torch::kFloat32 && t.is_contiguous()
                    && t.dim() == 1 && t.size(0) == num_qo_heads,
                "alibi_slopes must be a contiguous fp32 CUDA tensor of num_qo_heads = ",
                num_qo_heads, " entries");
    return t.data_ptr<float>();
}
#endif
#if TQ_HEADPACK && TQ_SCORE_MOD
#error "the head-packed phase 1 applies no soft-cap or ALiBi"
#endif

#if TQ_VEC_SIZE_R == 0
// ════════════════════════════════════════════════════════════════════
// C++ wrapper — TkvDecodeLoader entry point. Same signature as
// `tq_decode_splitk` for drop-in replacement.
// ════════════════════════════════════════════════════════════════════
#if TQ_COMPILE_CODEC
torch::Tensor tq_decode_unified_splitk(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int v_packed_off, int v_norm_off,
    int k_packed_dim, int v_packed_dim,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> aging_scores_out_opt,
    int aging_window_start,
    int w_track,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt,
    c10::optional<torch::Tensor> oscar_q_opt,
    c10::optional<torch::Tensor> oscar_out_opt,
    int vec_dequant,
    // Two-level phase-2 reduce: split `num_splits` into `reduce_groups`
    // contiguous ranges, reduce each range to a group partial (extra
    // kernel launch), then reduce the (few) group partials to the final
    // output with the ordinary single-level reduce. 1 = single-level.
    int reduce_groups = 1,
    // s8 ring (see TkvDecodeLoader::LoaderTensors): ring_q (2, rows, H_kv, D)
    // int8, ring_s (2, rows, H_kv) fp32 and ring_tag (rows,) int32, all three
    // or none.
    c10::optional<torch::Tensor> ring_q_opt = c10::nullopt,
    c10::optional<torch::Tensor> ring_s_opt = c10::nullopt,
    c10::optional<torch::Tensor> ring_tag_opt = c10::nullopt,
    int ring_w = 0,
    int ring_entries = 0,
    // q already carries the OSCAR Q rotation (the compress-store's
    // pre-transform launch rotated it with K and V): no launch here.
    bool q_prerotated = false,
    // Page-tail slots: bytes per token of a page's norm tail (0: norms in
    // the row). See TkvDecodeLoader::LoaderTensors::norm_pull.
    int norm_stride = 0,
    // Length-balanced work list ((batch x (num_splits + 1) + batch, 4) int32,
    // tkv.runtime.decode_plan) for this num_splits. Served by the tensor-core
    // bodies only (they end in the kernel's finish()); any other build runs
    // num_splits per sequence.
    c10::optional<torch::Tensor> plan_opt = c10::nullopt
#if TQ_ALIBI
    , c10::optional<torch::Tensor> alibi_slopes_opt = c10::nullopt
#endif
#if TQ_RELBIAS
    , c10::optional<torch::Tensor> rel_bias_r_opt = c10::nullopt,
    c10::optional<torch::Tensor> rel_bias_p_opt = c10::nullopt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt
#endif
    )
{
    return tq_host::decode_codec(
        tq_decode_in_process_variant(), q, kv_cache, k_centroids, v_centroids, page_indices,
        page_indptr, last_page_len, num_kv_heads, page_size, k_packed_off, k_norm_off,
        v_packed_off, v_norm_off, k_packed_dim, v_packed_dim, num_splits, out_opt,
        sliding_window, aging_scores_out_opt, aging_window_start, w_track, lse_out_opt,
        attn_sink_opt, q_prescale_opt, oscar_q_opt, oscar_out_opt, vec_dequant, reduce_groups,
        ring_q_opt, ring_s_opt, ring_tag_opt, ring_w, ring_entries, q_prerotated, norm_stride,
        plan_opt,
#if TQ_ALIBI
        alibi_slopes_opt, c10::nullopt, c10::nullopt
#elif TQ_RELBIAS
        c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt
#else
        c10::nullopt, c10::nullopt, c10::nullopt
#endif
    );
}
#endif


// ════════════════════════════════════════════════════════════════════
// C++ wrapper — BypassDecodeLoader entry point. Same signature as
// `tq_decode_splitk_bypass` for drop-in replacement.
// ════════════════════════════════════════════════════════════════════
#if TQ_COMPILE_BYPASS
// The scalar type this translation unit's `TqIoDtype` names, and the check
// the bypass wrappers make against it.
//
// The slab is handed in as `uint8`, so nothing about it says which 16-bit
// type its bytes are; Q and O are the only typed tensors on this path and
// the engine builds all three from one model dtype. Checking them is
// therefore how a slab built for the other type is caught — by
// construction there is no byte to test.
static constexpr auto TQ_IO_SCALAR = TQ_IO_FP16 ? torch::kHalf : torch::kBFloat16;

static void tq_check_bypass_io_dtype(const torch::Tensor& q, const torch::Tensor& out)
{
    TORCH_CHECK(q.scalar_type() == TQ_IO_SCALAR,
        "unified-splitk bypass: q is ", q.scalar_type(),
        " but this kernel was compiled for ", TQ_IO_SCALAR,
        ". The paged K/V slab carries no dtype tag and bf16/fp16 are the "
        "same width, so a mismatch here would be read as the compiled type "
        "rather than converted. Compile the arm that matches the model.");
    TORCH_CHECK(out.scalar_type() == TQ_IO_SCALAR,
        "unified-splitk bypass: out is ", out.scalar_type(),
        " but this kernel was compiled for ", TQ_IO_SCALAR);
}

torch::Tensor tq_decode_unified_splitk_bypass(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_off, int v_off,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt,
    // See `tq_decode_unified_splitk`'s `reduce_groups` doc.
    int reduce_groups = 1,
    // Length-balanced work list, as `tq_decode_unified_splitk`'s `plan_opt`:
    // served by the tensor-core bodies only; any other build runs num_splits
    // per sequence.
    c10::optional<torch::Tensor> plan_opt = c10::nullopt,
    float q_scale = 1.0f
#if TQ_ALIBI
    , c10::optional<torch::Tensor> alibi_slopes_opt = c10::nullopt
#endif
#if TQ_RELBIAS
    , c10::optional<torch::Tensor> rel_bias_r_opt = c10::nullopt,
    c10::optional<torch::Tensor> rel_bias_p_opt = c10::nullopt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt
#endif
    )
{
    return tq_host::decode_bypass(
        tq_decode_in_process_variant(), q, kv_cache, page_indices, page_indptr, last_page_len,
        num_kv_heads, page_size, k_off, v_off, num_splits, out_opt, sliding_window, lse_out_opt,
        attn_sink_opt, q_prescale_opt, reduce_groups, plan_opt, q_scale,
#if TQ_ALIBI
        alibi_slopes_opt, c10::nullopt, c10::nullopt
#elif TQ_RELBIAS
        c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt
#else
        c10::nullopt, c10::nullopt, c10::nullopt
#endif
    );
}
#endif


// ════════════════════════════════════════════════════════════════════
// C++ wrapper — BypassLatentMqaDecodeLoader entry point: bypass over a
// shared latent the model itself quantized, exported as
// ``tq_decode_unified_splitk_latent_mqa``.
//
// Q is one raw bf16 row of the FULL latent width; the softmax scale is
// applied in-kernel (BypassLatentMqaDecodeLoader::apply_q_scale). There is
// no codec rotation on this path, so the output needs no un-rotation either.
//
// ``num_kv_heads`` is the number of Q-head GROUPS, not KV heads: one
// latent per token serves every Q head and the Loader ignores
// ``kv_head_idx``. num_qo_heads = num_kv_heads * TQ_GQA_RATIO.
//
// Out shape: (N, num_qo_heads, TQ_HEAD_DIM) bf16.
// ════════════════════════════════════════════════════════════════════
#if TQ_COMPILE_LATENT_MQA
torch::Tensor tq_decode_unified_splitk_latent_mqa(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int nope_off, int scale_off, int rope_off, int nope_dim, int group,
    double scale,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    int reduce_groups = 1)
{
    return tq_host::decode_latent_mqa(
        tq_decode_in_process_variant(), q, kv_cache, page_indices, page_indptr, last_page_len,
        num_kv_heads, page_size, nope_off, scale_off, rope_off, nope_dim, group, scale,
        num_splits, out_opt, sliding_window, lse_out_opt, attn_sink_opt, reduce_groups);
}
#endif  // TQ_COMPILE_LATENT_MQA


#endif  // TQ_VEC_SIZE_R == 0


#if TQ_VEC_SIZE_R > 0
// ════════════════════════════════════════════════════════════════════
// C++ wrapper — MlaDecodeLoader entry point (shared-KV / MLA), exported
// as ``tq_decode_unified_splitk_mla``.
//
// Q is the packed row [HEAD_DIM_V | TAIL_DIM] bf16, NoPE first. The
// NoPE half must already be Q-rotated; the softmax scale is applied
// in-kernel (MlaDecodeLoader::apply_q_scale) to both halves.
//
// ``num_kv_heads`` is the number of Q-head GROUPS, not KV heads: MLA has
// exactly one shared KV entry per token and the Loader ignores
// ``kv_head_idx`` when addressing the slot. num_qo_heads = num_kv_heads
// * TQ_GQA_RATIO, which is what decouples the CTA warp count from the
// model's head count.
//
// Out shape: (N, num_qo_heads, HEAD_DIM_V) bf16, rotated space.
// ════════════════════════════════════════════════════════════════════
torch::Tensor tq_decode_unified_splitk_mla(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int rope_off, int k_packed_dim,
    double scale,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    int reduce_groups = 1, int fill_rows = 0)
{
    return tq_host::decode_mla(
        tq_decode_in_process_variant(), q, kv_cache, k_centroids, page_indices, page_indptr,
        last_page_len, num_kv_heads, page_size, k_packed_off, k_norm_off, rope_off, k_packed_dim,
        scale, num_splits, out_opt, sliding_window, lse_out_opt, attn_sink_opt, reduce_groups,
        fill_rows);
}
#endif  // TQ_VEC_SIZE_R > 0


// ════════════════════════════════════════════════════════════════════
// MTP active OutputPolicy — selected at compile time from TQ_BLOCK_M.
// The Python launcher compiles one .so per M in 2..mtp_block_m_ceiling() (at most 12).
//
// The MTP host entries below are guarded on TQ_BLOCK_M > 1: the
// single-token (BLOCK_M=1) build compiles the SAME .cu but only exports
// the single-token wrappers, and instantiating OutputPolicy_MTP<1>
// there is dead code. Gating keeps the M=1 .so free of the MTP kernel
// instantiations.
// ════════════════════════════════════════════════════════════════════
#if TQ_BLOCK_M > 1
using ActiveMTPOutputPolicy = OutputPolicy_MTP<TQ_BLOCK_M, MTP_ROW_TILE>;


#if TQ_VEC_SIZE_R == 0
// ════════════════════════════════════════════════════════════════════
// C++ wrapper — TkvDecodeLoader MTP entry point, exported as
// ``tq_decode_splitk_mtp``.
//
// Q shape: (num_seqs, block_m, num_qo_heads, head_dim) bf16.
// Out shape: (num_seqs, block_m, num_qo_heads, head_dim) bf16.
// ════════════════════════════════════════════════════════════════════
#if TQ_COMPILE_CODEC
torch::Tensor tq_decode_splitk_mtp(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int v_packed_off, int v_norm_off,
    int k_packed_dim, int v_packed_dim,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> aging_scores_out_opt,
    int aging_window_start,
    int w_track,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt,
    c10::optional<torch::Tensor> oscar_q_opt,
    c10::optional<torch::Tensor> oscar_out_opt,
    int vec_dequant,
    c10::optional<torch::Tensor> ring_q_opt = c10::nullopt,
    c10::optional<torch::Tensor> ring_s_opt = c10::nullopt,
    c10::optional<torch::Tensor> ring_tag_opt = c10::nullopt,
    int ring_w = 0,
    int ring_entries = 0,
    int norm_stride = 0,
    int reduce_nwarps = 1,
    c10::optional<torch::Tensor> page_token_mask_opt = c10::nullopt
#if TQ_ALIBI
    , c10::optional<torch::Tensor> alibi_slopes_opt = c10::nullopt
#endif
#if TQ_RELBIAS
    , c10::optional<torch::Tensor> rel_bias_r_opt = c10::nullopt,
    c10::optional<torch::Tensor> rel_bias_p_opt = c10::nullopt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt
#endif
    )
{
    return tq_host::decode_mtp_codec(
        tq_decode_in_process_variant(), q, kv_cache, k_centroids, v_centroids, page_indices,
        page_indptr, last_page_len, num_kv_heads, page_size, k_packed_off, k_norm_off,
        v_packed_off, v_norm_off, k_packed_dim, v_packed_dim, num_splits, out_opt,
        sliding_window, aging_scores_out_opt, aging_window_start, w_track, lse_out_opt,
        attn_sink_opt, q_prescale_opt, oscar_q_opt, oscar_out_opt, vec_dequant, ring_q_opt,
        ring_s_opt, ring_tag_opt, ring_w, ring_entries, norm_stride, reduce_nwarps,
        page_token_mask_opt,
#if TQ_ALIBI
        alibi_slopes_opt, c10::nullopt, c10::nullopt
#elif TQ_RELBIAS
        c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt
#else
        c10::nullopt, c10::nullopt, c10::nullopt
#endif
    );
}
#endif


// ════════════════════════════════════════════════════════════════════
// C++ wrapper — BypassDecodeLoader MTP entry point, exported as
// ``tq_decode_splitk_mtp_bypass``.
//
// Raw bf16 paged KV (no codec): the slot stores K then V at byte
// offsets (k_off, v_off); the BypassDecodeLoader struct strides into
// them directly. Mirrors ``tq_decode_splitk_mtp`` for the BLOCK_M / MTP
// launch geometry + per-row split-buffer reduce, and
// ``tq_decode_unified_splitk_bypass`` for the loader/tensor-arg
// handling (no centroids/norms, no aging-score emit). Q is RAW (caller
// pre-scales by softmax_scale), matching the single-token bypass
// calling convention.
//
// Q shape: (num_seqs, block_m, num_qo_heads, head_dim) bf16.
// Out shape: (num_seqs, block_m, num_qo_heads, head_dim) bf16.
// ════════════════════════════════════════════════════════════════════
#if TQ_COMPILE_BYPASS
torch::Tensor tq_decode_splitk_mtp_bypass(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_off, int v_off,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt,
    float q_scale = 1.0f,
    int reduce_nwarps = 1
#if TQ_ALIBI
    , c10::optional<torch::Tensor> alibi_slopes_opt = c10::nullopt
#endif
#if TQ_RELBIAS
    , c10::optional<torch::Tensor> rel_bias_r_opt = c10::nullopt,
    c10::optional<torch::Tensor> rel_bias_p_opt = c10::nullopt,
    c10::optional<torch::Tensor> rot_opt = c10::nullopt,
    c10::optional<torch::Tensor> gate_opt = c10::nullopt
#endif
    )
{
    return tq_host::decode_mtp_bypass(
        tq_decode_in_process_variant(), q, kv_cache, page_indices, page_indptr, last_page_len,
        num_kv_heads, page_size, k_off, v_off, num_splits, out_opt, sliding_window, lse_out_opt,
        attn_sink_opt, q_prescale_opt, q_scale, reduce_nwarps,
#if TQ_ALIBI
        alibi_slopes_opt, c10::nullopt, c10::nullopt
#elif TQ_RELBIAS
        c10::nullopt, rel_bias_r_opt, rel_bias_p_opt, rot_opt, gate_opt
#else
        c10::nullopt, c10::nullopt, c10::nullopt
#endif
    );
}
#endif
#endif  // TQ_VEC_SIZE_R == 0


#if TQ_VEC_SIZE_R > 0
// ════════════════════════════════════════════════════════════════════
// C++ wrapper — MlaDecodeLoader MTP entry point, exported as
// ``tq_decode_splitk_mtp_mla``. Same OutputPolicy_MTP<M> instantiation
// of the same kernel template the GQA MTP path uses; only the Loader
// and the score-tail policy differ.
//
// Q shape: (num_seqs, block_m, num_qo_heads, HEAD_DIM_V + TAIL_DIM).
// Out shape: (num_seqs, block_m, num_qo_heads, HEAD_DIM_V).
// ════════════════════════════════════════════════════════════════════
torch::Tensor tq_decode_splitk_mtp_mla(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int rope_off, int k_packed_dim,
    double scale,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> window_span_opt)
{
    return tq_host::decode_mtp_mla(
        tq_decode_in_process_variant(), q, kv_cache, k_centroids, page_indices, page_indptr,
        last_page_len, num_kv_heads, page_size, k_packed_off, k_norm_off, rope_off, k_packed_dim,
        scale, num_splits, out_opt, sliding_window, lse_out_opt, attn_sink_opt, window_span_opt);
}
#endif  // TQ_VEC_SIZE_R > 0
#endif  // TQ_BLOCK_M > 1
#endif  // TQ_DEVICE_ONLY
