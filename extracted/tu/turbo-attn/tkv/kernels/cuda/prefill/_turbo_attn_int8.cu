// Native int8 varlen prefill attention for sm_89 (turbo-attn issue #1011).
//
// A ground-up CUDA C++ / PTX kernel built around the signed int8 tensor
// core atom (mma.sync m16n8k32 s8.s8->s32). It serves the codec KV path
// only: cached K and V are read as packed 4-bit codes straight from the
// paged cache and decoded through a byte LUT (lever 3) to int8 in the codec
// basis, both as [key][dim] rows written by one producer geometry. The P·V
// B operand (4 consecutive k-slots per dim) is assembled by the consumer
// from ldmatrix.trans over dim PAIRS plus one byte permute per fragment, so
// no transpose is ever stored (lever 11); the k-slot <-> key permutation
// that makes this line up with the u8 P fragment is documented at pa[].
//
// int8 P·V with a fixed-point O accumulator (lever 11): the codec phase
// keeps O in int32. P is u8 = round(p * 255 * vnorm[key] / vmax), where
// vmax is the sequence's largest V norm for this KV head (the vmax pre-pass,
// or the pre-decode kernel under NI8_PREDEC), so the per-token V scale rides
// in P and V itself is the pure centroid code. The running row max is the
// EXACT max (NI8_JBOUND 2): a lift rescales the int32 accumulator by a Q31
// multiply (rescale_q31) and the fp32 row sum by the same ratio -- no int32
// -> fp32 conversion per tile. (NI8_JBOUND 0 keeps the older integer log2
// grid, m_q = ceil(max), where a lift is an exact shift.) Both gates read the
// quad-reduced row sum: past L_FLUSH (49152) a row halves its P scale, which
// keeps |O| under INT32_MAX; under L_DOWN (4096) a tile that reaches at most
// half the grid doubles it (NI8_PDOWN 1, default on; NI8_PDOWN 2 moves it by
// the tile's whole deficit less one bit instead). The bounds are derived
// at L_FLUSH / L_DOWN. O is converted to fp32 once: at the codec/fresh seam
// or in the epilogue.
//
// Mixed-atom mainloop: KV positions [0, cached_len) are codec tiles on the
// s8 atom; the hybrid fresh-diagonal chunk [cached_len, seq_len) — already
// rotated and normalised bf16, floor zero — is NOT quantised: fresh tiles
// run the bf16 m16n8k16 atom with fp32 accumulation into the same fp32 O
// and online-softmax state (both atoms give fp32 scores per row; only the
// score scale differs). Fresh tiles are a small share of the KV walked at
// long context, so the int8 rate carries.
//
// Structure (FA2 mainloop; no producer warps because sm_89 lacks setmaxnreg):
//   * one CTA owns TILE_M packed GQA rows ((token, q-head) pairs of one KV
//     head) so every decoded K/V tile is reused by the whole GQA group
//     (lever 1); packed row r maps to token r / G, head r % G;
//   * Q is quantised once per (token, head) row to int8 with a per-row
//     scale that also carries softmax_scale * log2(e); its s8 A fragments
//     are register-resident for the whole KV loop; the bf16 Q fragments the
//     fresh tiles need are read from global (L1-resident) per k-step;
//   * every warp both produces and consumes: codec tiles are fetched into
//     registers one tile ahead and decoded into a swizzled smem ring (2
//     stages, one __syncthreads per tile); fresh bf16 tiles stream in by
//     cp.async straight into the same ring. The pre-decoded build's ring is
//     cp.async only and hands each stage over through FULL / EMPTY mbarriers
//     (3 stages at D 256, 4 at D 128) instead of a per-tile barrier;
//   * the Q.K accumulation is exact: int8 x int8 products summed in int32
//     (the quantisation of Q and K itself is not). The per-token K scale and
//     the per-row Q scale are folded at softmax entry (lever 3), never per
//     element, in fp32; interior tiles skip the mask (lever 10); the O rescale is
//     skipped when a row's max did not move (lever 9);
//   * online softmax in fp32, NOT exact: the build uses --use_fast_math
//     (_jit_common.py), so exp2f, log2f and the reciprocals of the row sum
//     and of the quantisation scales are the fast approximations; P is
//     rounded to u8 on codec tiles and to bf16 on fresh tiles. Only the int32
//     accumulations (Q.K scores, P.V into O) and the integer rescales named
//     "exact" below are exact. Codec tiles: P u8 on the u8.s8 m16n8k32 atom
//     into the int32 O; fresh tiles: P bf16 on m16n8k16 into fp32 O; LSE
//     emitted in the natural-log domain.
//
// D=512 (Gemma 4 global layers) is NOT served by this kernel: the template
// static_asserts D in {128, 256}, DV is fixed to D (no split-D pass exists),
// and the host-side decline (turbo_attn_int8.py HEAD_DIMS) refuses any other
// head_dim before a build. NT_O and the V producer are written against DV
// (the O columns one pass owns), which is where a two-pass split-D would hook
// in, but nothing implements it.
//
// BENCH-ONLY ARMS. These macros exist for rate and ablation experiments and
// are never part of a served build; each is documented at its #ifndef and
// none changes the default (all 0) build:
//   NI8_ABLATE  - bound-finding ablations; output is garbage.
//   NI8_PROFILE - per-warp clock64 phase accounting into Ni8Params::prof.
//   NI8_PAIR    - pair mainloop prototype (codec-only, causal, D=256,
//                 tile_n 32; carries hard static_asserts to that shape).
//   NI8_PERSIST - persistent-CTA grid over longest-first work items.
//   NI8_SCHED   - the persistent grid's work-item scheduler (needs PERSIST).
// The NI8_PAIR_* sub-arms are likewise bench-only, and NI8_JBOUND 0 is the
// ablation baseline. NI8_VREF (the verify tile), NI8_CODEC_ONLY (default-on
// for predec / verify builds where the mainloop runs with has_fresh=0) and
// NI8_SEQGRID (picked per launch by the host) are served axes, not bench-only.
//
// Compile-time shape (all via -D from the launcher): NI8_HEAD_DIM,
// NI8_TILE_M (16 rows per warp), NI8_TILE_N (keys per stage), NI8_STAGES.

// tkv/kernels/_devmod.py also builds this file device-only (TQ_DEVICE_ONLY:
// the kernels with no torch and no host entry). ni8_prefill_forward then runs
// from the once-per-torch launch pipeline (_turbo_attn_int8_host.h), which the
// in-process entry below shares.
#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>

__device__ __forceinline__ void tkv_pdl_wait() {
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 900
  asm volatile("griddepcontrol.wait;" ::: "memory");
#endif
}

__device__ __forceinline__ void tkv_pdl_launch_dependents() {
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 900
  asm volatile("griddepcontrol.launch_dependents;" ::: "memory");
#endif
}

#include <algorithm>
#include <cstdint>
#include <type_traits>

#ifndef NI8_HEAD_DIM
#define NI8_HEAD_DIM 256
#endif
#ifndef NI8_TILE_M
#define NI8_TILE_M 128
#endif
#ifndef NI8_TILE_N
#define NI8_TILE_N 64
#endif
#ifndef NI8_STAGES
#define NI8_STAGES 2
#endif
// Bound-finding ablations (bench only, never served): bit 1 skips the codec
// decode (smem holds stale tiles), bit 2 replaces exp2 by an FMA, bit 4
// skips the Q.K^T MMAs, bit 8 skips the P.V MMAs, bit 16 skips the global
// loads of packed codes, bit 32 skips the V smem stores, bit 64 the K smem
// stores, bit 128 the LUT lookups (raw bytes used as codes), bit 256 skips
// the block-table indirection (keys addressed as if pages were contiguous),
// bit 2048 skips the LUT staging (the per-CTA prologue's cost), bit 4096
// the running V-norm bound's per-tile max (NI8_VREF builds),
// bit 1024 skips the consumer's K/V smem
// fragment loads (stale registers feed the MMAs), bit 8192 the block-sparse
// mask and bit 16384 the block-sparse gather (a list's keys read as one
// contiguous run). Output is garbage; only
// the rate is read.
#ifndef NI8_ABLATE
#define NI8_ABLATE 0
#endif
// Compile the fresh (bf16) phase out of the mainloop and size the ring for
// codec tiles alone. Default-on for PREDEC_TILE (where hybrid chunks are
// pre-quantized to s8 via pd_fresh=1 so the mainloop runs with has_fresh=0)
// and VERIFY_TILE, cutting D=256 register spills by ~90%.
#ifndef NI8_CODEC_ONLY
#define NI8_CODEC_ONLY 0
#endif
// Pre-decoded codec tiles: a side kernel (ni8_predecode_kernel) decodes the
// codec keys a call walks ONCE, into contiguous s8 rows and fp32 norms, and the
// mainloop's producer cp.async's them into the ring instead of every m-block
// CTA of a KV head re-decoding the same packed codes through a shared-memory
// table. The side kernel runs the in-loop decode routine against the same
// table, so the s8 bytes and norms the consumer reads are the in-loop decode's
// bytes: the output is bit-identical, only where the decode runs moves. The
// exception is a row-requantized side (RQ_K / RQ_V, >= 6 bits), whose rows the
// side kernel re-quantizes at their own |max| (see RQ_MIN_BITS).
#ifndef NI8_PREDEC
#define NI8_PREDEC 0
#endif
// Fresh-quantized input (tkv.attend_fresh_quantized): K and V are this
// forward's bf16 tensors, packed (total_k, Hkv, D) by cu_k, never a cache. The
// pre-decode kernel is then the per-layer bf16 -> s8 pass and the mainloop is
// the pre-decoded one unchanged, every key a codec tile on the s8 atom:
//   * K is smoothed: each (sequence, KV head) subtracts one channel vector m
//     from all of its keys. q.(k - m) = q.k - q.m moves a query row's scores
//     by one constant, which the softmax cancels, so ANY m is exact; m is the
//     mean of KPB keys sampled evenly over the sequence, which every pre-decode
//     block of that (sequence, head) computes identically (fixed order), so
//     no cross-block reduction or extra launch is needed;
//   * Q, K and V are rotated by the normalised Walsh-Hadamard transform H
//     (natural order), which spreads outlier channels over the row before the
//     per-row s8 scale is taken. Q.K is invariant under the shared rotation;
//     the epilogue applies H once more to O (H is its own inverse);
//   * every row is per-(token, head) symmetric s8, its fp32 scale in pd_kn /
//     pd_vn exactly as a decoded codec row's, so the consumer, the P scale and
//     the int32 O grid are the codec path's.
// Scratch rows are packed like K: row (cu_k[b] + key) * Hkv + kvh. No block
// table, page or codebook is read. Needs NI8_PREDEC.
#ifndef NI8_FRESH
#define NI8_FRESH 0
#endif
// The s8 recent ring (tkv.kernels.loaders.ring): a codec key that is one of its
// sequence's newest ring_w positions, and whose physical slot the
// ring's tag names, is read from the ring row instead of from its codes. A ring
// row is per-token symmetric s8 with an fp32 scale in the codec basis -- the
// format a decoded codec row already has here (s8 bytes, a K scale folded at
// softmax entry, a V scale carried in P) -- so the producer writes the ring
// bytes into the slots the decode would have filled and the consumer does not
// change. Compiled out at 0 so a ring-less launch runs the build it always ran.
#ifndef NI8_RING
#define NI8_RING 0
#endif
// The ring's chunk (log2 positions) and chunk-map size: tkv.kernels.loaders.ring
// CHUNK and MAP, which tests/test_ring_lanes.py holds equal.
#define TQ_RING_CHUNK_LOG2 4
#define TQ_RING_MAP 65536

// Score modifiers a model may require, applied to every Q.K score before the
// mask and the softmax (Ni8Params::softcap_l2 / alibi_slopes). Each is a
// build axis: a build without it carries none of its code, so a model that
// needs neither runs the build it always ran.
//   NI8_SOFTCAP 1 - s = cap * tanh(s / cap), the logit soft-capping of
//                   Gemma-2 style attention.
//   NI8_ALIBI   1 - s += slope[head] * (key - query position), absolute
//                   positions within the sequence.
// Order is cap, then bias, as the serving engines' reference attention does.
#ifndef NI8_SOFTCAP
#define NI8_SOFTCAP 0
#endif
#ifndef NI8_ALIBI
#define NI8_ALIBI 0
#endif
// NI8_RELBIAS 1 (2: the dot read from per-distance logits, below; 3: the dot on the tensor cores, at RB_MMA) -
//                 s += sum_k r[row, k] * P[k, d] for 0 <= d < E, d = query position - key
//                 position (Ni8Params::rel_r / rel_p / rel_e): the low-rank, query-dependent
//                 relative bias shared with the decode kernels (_turbo_attn_score_mod.cuh).
//                 Zero outside the window, added after the softmax scale; exclusive with the
//                 other two. r is indexed by the flat (token, head) row of q.
#ifndef NI8_RELBIAS
#define NI8_RELBIAS 0
#endif
// NI8_SPARSE - the block-sparse walk (Ni8Params.sp_*): each m-block visits only the KV blocks its
//              query tokens listed, through ni8_sparse_tiles_kernel's union lists, and masks each
//              row to its own token's blocks. With NI8_PREDEC the pre-decode kernel decodes only
//              the blocks some token of the call selected, once, into scratch rows in ascending
//              block order (ni8_sparse_mark_kernel, ni8_sparse_scan_kernel), and the producer
//              gathers each listed block's rows from there; V stays in row layout (no NI8_VT),
//              since a list's blocks are not one contiguous run.
#ifndef NI8_SPARSE
#define NI8_SPARSE 0
#endif
#define NI8_RB_RANK 16

// Bench-only: per-warp clock64 phase accounting (barrier wait, produce, QK
// issue, softmax, PV issue) written to Ni8Params::prof[(cta*NWARPS+warp)*8+i].
#ifndef NI8_PROFILE
#define NI8_PROFILE 0
#endif
// Codec bit widths per side (2..8, independent). A side <= 4 bits decodes
// through a PAIR table (two adjacent codes -> two int8, one u16 lookup per
// pair; scalar or vq2), a side >= 5 bits through a per-ELEMENT int8 table.
// Codes are the tkv bit stream: element v of a (token, head) row sits at bit
// v*bw of the little-endian u32 stream (tkv.core.pack_indices).
// Pair mainloop prototype (#1013 energy verdict): warp pairs share 32 rows,
// each warp owns 128 O columns and one 16-key half of every 32-key tile, so
// every K and V fragment read from smem feeds TWO m-tiles. Codec-only,
// causal, no splits, D=256, tile_n 32. 0 = the one-A-tile mainloop.
#ifndef NI8_PAIR
#define NI8_PAIR 0
#endif
// 16-row m-tiles per warp in ni8_prefill_kernel (1 or 2). At 2 a warp owns 32
// rows: every K and V fragment it reads from smem, and every K-scale and
// V-norm read, feeds both m-tiles, and the per-tile fixed costs (the flush
// vote, the loop, the barrier) are paid once for twice the rows. Each row's
// arithmetic and its order are unchanged, so the output is bitwise the
// one-m-tile build's at the same TILE_N. TILE_M is a multiple of the warp's
// rows, so a CTA of the same rows has half the warps (the served shape is
// docs/records/two-mtiles-per-warp-hd128.md). Pre-decoded mainloop only: the
// in-loop decode build has no register room for it.
#ifndef NI8_WARP_MT
#define NI8_WARP_MT 1
#endif
// Producer ping-pong phase: 0 = odd warps produce first (subpartition mates
// w and w+4 share a phase), 1 = warps 4..7 produce first (subpartition mates
// in opposite phases, pair members (w, w^1) in the same phase).
#ifndef NI8_PHASE
#define NI8_PHASE 1
#endif
// Persistent CTAs (lever 15): one CTA per SM walks work items (m-block,
// sequence, KV head, split) in longest-first order by static striding, so a
// short context's causal imbalance is not paid as a partial last wave.
#ifndef NI8_PERSIST
#define NI8_PERSIST 0
#endif
// Persistent work-item scheduler: 0 = static striding over the longest-first
// item order (every CTA takes items blockIdx, blockIdx + grid, ...); 1 = a
// global atomic counter hands the same order out dynamically, so a CTA that
// finishes a short tail item early takes the next one instead of idling
// behind its stride (LPT: the order is already longest-first). Only with
// NI8_PERSIST; the one-item grid ignores it.
#ifndef NI8_SCHED
#define NI8_SCHED 0
#endif
// Multi-sequence grid shape: 0 = ONE flat m-block index over the whole batch,
// resolved to (sequence, m-block) on device from cu_q (ni8_m_block_coord);
// 1 = a per-sequence grid axis over an m-block count taken from total_q,
// which is summed over the batch and so sizes EVERY sequence's slice for the
// whole batch's rows. 1 is the arm the flat index is measured against
// (the archived int8 grid bench, or its soak --seqgrid) and
// the shape the pair prototype indexes directly.
#ifndef NI8_SEQGRID
#define NI8_SEQGRID 0
#endif
// Verify-shape fixed costs (#1017): 1 = running power-of-two V-norm bound in
// the consumer (no vmax pre-pass; measured -5% at 260k from the per-tile
// max and the shift branch's register pressure), 0 = the per-sequence
// pre-pass (default).
#ifndef NI8_VREF
#define NI8_VREF 0
#endif
// THE P SCALE'S LIFT. 2 = the EXACT row max -- THE SHIPPED DEFAULT. The ceil
// of the old lift exists only to make the rescale a shift; `rescale_q31` lifts
// that constraint at an event that already touches every O register, so the
// lift lands on the tile's own max instead of up to a whole bit of `ceilf`
// above it, with no new reduction and no per-tile state. A captured
// long-context row turns that into fidelity at the model
// (records/w2-p-scale-pair-real-kv.md). 0 = the integer-grid lift it replaced,
// kept as the ablation arm that record measures against. Re-raced on the
// pre-decoded build with the down-move on (records/pow2-grid-lift-on-predec.md):
// the grid is faster and further from fp32 on every real layer and depth, so
// it stays the ablation arm.
//
// WHAT DECIDES THE COST HERE IS THE REGISTER FILE, NOT THE WORK. This kernel
// is at the cliff: `__launch_bounds__(NTHREADS, 1)` pins ptxas at 255
// registers and the shipped build already spills, so live state added to the
// mainloop is paid in spill traffic faster than any arithmetic it saves. That
// is why a scale lever is judged on the time AND the model together.
//
// NOTHING ELSE MOVES THE SCALE. A joint running bound on p*vnorm (mode 1), a
// scale that falls on tiles under the row max, and a rescale deferred into
// the P.V loop were each built here and measured losing on the model or on
// time; docs/records/ carries why, and the values
// refuse at compile time and at boot rather than meaning something else.
//
// WHY THE SCALE IS THE ONLY PLACE A FINER P GRID CAN LIVE. `p` is an
// exponential of a computed value, so a log-domain or otherwise non-uniform P
// codebook is the obvious way to spend 255 levels on it -- and under this
// atom it is not available, for a reason worth stating once rather than
// rediscovering.
// mma.u8.s8 forms O[i][d] = sum_k A[i][k] * B[k][d] over the CODES, in integer
// arithmetic. A non-uniform code needs the contraction to see f(code) instead,
// and there are only three places a factor can be put:
//   * in A -- that IS the code, so this is the assumption, not a fix;
//   * in B, as a per-key g_k folded into the V byte. Then the sum is
//     sum_k code(i,k) * g_k * V[k][d], and matching f needs
//     g_k = f(code(i,k)) / code(i,k) for EVERY row i at once. B is shared by
//     all 16 rows of the atom -- and here by all TILE_M rows and the whole GQA
//     group, which is the entire reason a decoded tile is reused (lever 1) --
//     while code(i,k) = exp2(s_ik - m_i) genuinely differs per row. So g_k is
//     over-determined unless f(c)/c is constant, i.e. unless f is linear;
//   * outside the contraction, per row or per output column. Any such factor
//     commutes with the sum, so it is again linear in the codes.
// A non-uniform P code therefore has no linearisation site under this atom. The
// escapes are a SECOND plane (exact, linear, and the witness's `two_plane` row
// prices it -- it needs a second int32 accumulator, which this kernel is 255
// registers and already spilling away from affording) or splitting the keys of
// a tile into separately-scaled groups, which is the per-half-tile softmax
// already measured and rejected. What is left is the SCALE, which sits outside
// the contraction and is exempt from the argument above.
#ifndef NI8_JBOUND
#define NI8_JBOUND 2
#endif
static_assert(NI8_JBOUND == 0 || NI8_JBOUND == 2,
              "NI8_JBOUND is 0 (integer-grid lift) or 2 (exact row max); 1 was removed");
// THE SCALE ALSO FALLS. With the running scale only rising, a tile that sits
// several bits under the row max is quantised on the coarse top of the u8 grid:
// captured long-context rows sit a median of six to nine bits under it, so most
// of their P codes are 0 or 1. 1 lets the scale fall one bit on any tile that
// reaches at most half the grid it offers, whenever the accumulator has room
// to be doubled; 0 keeps it rising only, the ablation arm.
//
// It lost once, and the reason is the gate. Built on each lane's quarter-row
// partial of the row sum, the four lanes of a quad crossed the room check on
// different tiles and quantised one row's P at different scales into one MMA:
// most rows came out several times better and a tail came out mostly wrong,
// and a model compounds the tail. On the quad sum the tail is gone.
// docs/records/pdown-quad-gate.md has both runs.
//
// 2 moves the scale down by the tile's WHOLE deficit less one bit of headroom
// in one rewrite, as far as the accumulator has room (l * 2^k <= 2 * L_DOWN,
// the same bound one doubling at l <= L_DOWN reaches), and leaves a tile that
// is under the scale by less than two bits where it is: fewer moves per row,
// each one further. It is closer to fp32 than 1, but the O rewrite is the
// WARP's and runs when any of its rows moves, so fewer moves per row do not
// skip it, while the room needs the quad sum on every tile. Off by default:
// docs/records/pdown-deficit-move.md has the fidelity and the time.
#ifndef NI8_PDOWN
#define NI8_PDOWN 1
#endif
static_assert(NI8_PDOWN == 0 || NI8_PDOWN == 1 || NI8_PDOWN == 2,
              "NI8_PDOWN is 0 (rising only), 1 (one bit) or 2 (the deficit less one bit)");
// NI8_PDOWN 2 moves at a row sum up to L_DOWN with room to 2 * L_DOWN, past
// L_DOWN_FRESH, which the fresh build's dithered int32 O bound (and its
// FRESH_MAX_KEYS) is derived from.
static_assert(!(NI8_FRESH && NI8_PDOWN == 2), "a fresh build's down-move is NI8_PDOWN 0 or 1 (L_DOWN_FRESH)");
// Score-fold the V norm (#3260): fold log2(vn / vref) into the score so
// P = round(255 * exp2(s + log2(vn / vref) - m)) puts the full u8 grid on each
// row's largest p * vn instead of squashing it by vn / vref, and weight the
// row sum by vref / vn. NI8_FRESH always does this through its pre-computed
// pd_vn / pd_iv; for cached/paged builds (!NI8_FRESH), 1 computes log2(vn) and
// vref / vn on the fly from vf_sm with no extra scratch or smem, and 0 keeps
// the older vn / vref inside P (ablation arm).
#ifndef NI8_VFOLD
#define NI8_VFOLD 1
#endif
static_assert(NI8_VFOLD == 0 || NI8_VFOLD == 1,
              "NI8_VFOLD is 0 (vnorm in P) or 1 (log2(vnorm / vref) in score)");
// 1 = Q quantised in the mainloop prologue (no side launch, no scratch;
// measured -3% at 260k from the changed register allocation), 0 = the
// standalone quantiser kernel (default).
#ifndef NI8_QINK
#define NI8_QINK 0
#endif
// Pair prototype: 1 = both m-tiles' Q fragments register-resident (no smem Q
// tile, no per-k-step Q ldmatrix; pays in registers/spills), 0 = odd m-tile from smem.
#ifndef NI8_PAIR_QREG
#define NI8_PAIR_QREG 0
#endif
// Pair prototype: packed codes streamed by cp.async into a 3-deep smem ring
// (no raw bytes held in registers across a tile); 0 = register prefetch.
#ifndef NI8_PAIR_RING
#define NI8_PAIR_RING 0
#endif
#ifndef NI8_BW_K
#define NI8_BW_K 4
#endif
#ifndef NI8_BW_V
#define NI8_BW_V 4
#endif
// Decode kind per side for widths <= 4 (#1013): 0 = the lane-private smem
// pair LUT; 1 = register tables with byte permutes (prmt), one 1-D table
// (scalar); 2 = prmt with two 1-D tables (a separable vq2 pair table: the
// low channel's table and the high channel's). A prmt side stages no LUT
// in smem. Widths >= 5 are always kind 0 (per-element table).
// Shared-memory replication of the byte LUT: each table is copied COPIES
// times so a warp's random lookups spread over banks. Lanes l and l+COPIES
// share a copy, so the worst-case conflict is 32/COPIES ways; the smem it
// costs is what a packed-code ring or a wider pair tile has to buy back.
#ifndef NI8_LUT_COPIES
#define NI8_LUT_COPIES 32
#endif
#ifndef NI8_DEC_K
#define NI8_DEC_K 0
#endif
#ifndef NI8_DEC_V
#define NI8_DEC_V 0
#endif

namespace {

constexpr int D = NI8_HEAD_DIM;
constexpr int TM = NI8_TILE_M;
constexpr int TN = NI8_TILE_N;
constexpr int MT = NI8_WARP_MT;                 // 16-row m-tiles per warp
constexpr int WROWS = 16 * MT;                  // rows per warp
constexpr int NWARPS = TM / WROWS;
constexpr int NTHREADS = NWARPS * 32;
// The pair prototype reads (blockIdx.x, .y, .z) as (m-block, KV head,
// sequence), so it has no flat index to take.
constexpr bool SEQGRID = NI8_SEQGRID || NI8_PAIR;
constexpr int BWK = NI8_BW_K;
constexpr int BWV = NI8_BW_V;
static_assert(BWK >= 2 && BWK <= 8 && BWV >= 2 && BWV <= 8, "codec widths 2..8");
constexpr int PACKED_ROW_K = D * BWK / 8;       // packed bytes per (token, head), K side
constexpr int PACKED_ROW_V = D * BWV / 8;
constexpr int GROUP = 32;                       // decoded elements per producer thread per row
constexpr int GROUPS = D / GROUP;               // producer threads per key row
constexpr bool PAIR_K = BWK <= 4;
constexpr bool PAIR_V = BWV <= 4;
constexpr int DEC_K = NI8_DEC_K;
constexpr int DEC_V = NI8_DEC_V;
static_assert((DEC_K == 0 || BWK <= 4) && (DEC_V == 0 || BWV <= 4), "prmt decode serves widths <= 4");
static_assert(DEC_K >= 0 && DEC_K <= 2 && DEC_V >= 0 && DEC_V <= 2, "decode kind 0..2");
constexpr bool PRMT_K = DEC_K != 0;
constexpr bool PRMT_V = DEC_V != 0;
// Row-requantized element sides (pre-decoded cached builds). The LUT maps a
// cell's centroid to s8 at ONE unit for the whole table, set by the outermost
// centroid. At >= 7 bits the inner cells are spaced finer than that unit and
// collapse onto shared codes (test_turbo_attn_int8_requant counts them per
// width); at 6 bits each cell keeps its code, but a row's |max| rarely
// reaches the outermost cell, so a grid scaled to the row is still finer than
// the table's. Such a side's pre-decode reads the cells as fp32 (the table's
// values in LUT units, carried in k_tab / v_tab), and re-quantizes each row
// at its own |max| to all 255 levels; the row's |max| / 127 joins its scale
// in pd_kn / pd_vn. The stored cache is unchanged. At <= 5 bits the searched
// LUT unit (best_int8_unit) lands the few cells near integer codes and a row
// grid only adds rounding, so those widths keep the LUT and their builds are
// the ones they were (turbo_attn_int8.requant_side is the host's twin).
constexpr int RQ_MIN_BITS = 6;
constexpr bool RQ_K = NI8_PREDEC && !NI8_FRESH && !PAIR_K && !PRMT_K && BWK >= RQ_MIN_BITS;
constexpr bool RQ_V = NI8_PREDEC && !NI8_FRESH && !PAIR_V && !PRMT_V && BWV >= RQ_MIN_BITS;
constexpr int ENT_K = PAIR_K ? (1 << (2 * BWK)) : (1 << BWK);  // LUT entries (kind 0)
constexpr int ENT_V = PAIR_V ? (1 << (2 * BWV)) : (1 << BWV);
constexpr int LUT_ELEM_K = PAIR_K ? 2 : 1;      // bytes per entry (u16 pair / u8 element)
constexpr int LUT_ELEM_V = PAIR_V ? 2 : 1;
constexpr int K8_ROW = D;                       // s8 bytes per codec key row in smem
constexpr int BF_ROW = D * 2;                   // bf16 bytes per key row in smem (V, fresh K)
constexpr int BF_CHUNKS = BF_ROW / 16;          // 16-byte chunks per bf16 row
constexpr int DV = D;                           // O columns per pass (always D: no split-D pass exists)
// Fresh (bf16) tiles carry TNF keys per stage: a bf16 row is 2x the s8 row,
// so a 32-key bf16 tile occupies exactly the space of a 64-key s8 tile and
// the two phases share one ring (lever 13 for the codec loop at no smem cost).
constexpr int TNF = 32;
// A block-sparse walk never takes a fresh tile (block_sparse_unsupported_reason refuses one).
constexpr int K_STAGE = (NI8_CODEC_ONLY || NI8_SPARSE) ? TN * K8_ROW : (TN * K8_ROW > TNF * BF_ROW ? TN * K8_ROW : TNF * BF_ROW);
constexpr int V_STAGE = K_STAGE;
constexpr int KS_STAGE = TN * 4;                // fp32 K scale per key
constexpr int VF_STAGE = TN * 4;                                    // fp32 V norm per key (raw); NI8_FRESH / NI8_VFOLD: log2 of it
// Keep MT == 2 (PREDEC_WIDE, 2 CTAs/SM on sm_89) under the 50,688-byte half-smem
// cliff by reading pd_iv directly via __ldg (L1/L2 cached) instead of staging IV_STAGE.
// The block-sparse three-stage ring at D 256 has no room for it either: with its visibility
// words it would pass the 101,376-byte opt-in limit by 96. Its rows sit at listed blocks, so it
// takes vref / vn as exp2(lvref - log2(vn)) from the staged log2 (VFOLD_IV_EXP).
constexpr bool VFOLD_IV_EXP = NI8_VFOLD && NI8_SPARSE && NI8_PREDEC && NI8_STAGES == 3 && D == 256;
constexpr bool VFOLD_IV_SMEM = NI8_FRESH || (NI8_VFOLD && MT == 1 && !VFOLD_IV_EXP);
constexpr int IV_STAGE = VFOLD_IV_SMEM ? TN * 4 : 0;                // NI8_FRESH / NI8_VFOLD (MT==1): fp32 reciprocal V scale per key
constexpr int TMX_STAGE = 0;
constexpr int RING_STAGE = K_STAGE + V_STAGE + KS_STAGE + VF_STAGE + TMX_STAGE + IV_STAGE;
// Ring depth. Two stages for the in-loop decode, whose producer holds the next
// tile's codes in registers. The pre-decoded build (host `stages` 3) feeds the
// ring by cp.async alone, through FULL / EMPTY mbarriers, and takes as many
// stages as the 99 KB fit: tile j + STAGES - 1 is issued at the end of tile j,
// so a copy has STAGES - 2 tiles of compute to land in. Three at D 256 (98 KB);
// four at D 128, whose half-length tile would otherwise leave a copy too
// little time (records/mbarrier-ring-on-predec.md).
constexpr int STAGES = (NI8_PREDEC && NI8_STAGES == 3 && !(NI8_SPARSE && TM <= 64) && 4 * RING_STAGE <= 96 * 1024) ? 4 : NI8_STAGES;
// At the full 32 copies, one per lane, u16 entry (i, lane) sits at word
// (i*16 + lane/2), whose bank is lane/2 + 16*(i&1). The 16 lane pairs never
// meet each other, but the two lanes OF a pair share both of their banks:
// equal entries are a broadcast, while different entries of the same parity
// are two words in one bank and the lookup replays. That is a 2-way conflict
// on nearly every warp-wide lookup of random codes, and no layout with a
// linear per-entry stride removes it at this size — a lane-private bank
// needs two entries per lane word and a data-dependent half select, i.e.
// extra instructions in the decode chain. (u8 tables: 4 lanes per word, up
// to 4-way, on the rare >= 5-bit widths.) Fewer copies add lanes l and
// l+COPIES to the same collisions.
constexpr int LUT_COPIES = NI8_LUT_COPIES;
static_assert(LUT_COPIES >= 1 && LUT_COPIES <= 32 && (LUT_COPIES & (LUT_COPIES - 1)) == 0,
              "LUT copies is a power of two, 1..32");
constexpr int LUT_LANE_MASK = LUT_COPIES - 1;
constexpr int SMEM_LUT_K = (PRMT_K || NI8_PREDEC) ? 0 : ENT_K * LUT_COPIES * LUT_ELEM_K;  // a prmt side stages no LUT
constexpr int SMEM_LUT_V = (PRMT_V || NI8_PREDEC) ? 0 : ENT_V * LUT_COPIES * LUT_ELEM_V;
constexpr int SMEM_MAIN = STAGES * RING_STAGE + SMEM_LUT_K + SMEM_LUT_V;
// Pair mainloop extras: the odd m-tile's s8 Q rows (4 pairs x 16 rows), the
// row-max / P-half / row-sum exchange buffers (double-buffered by tile parity).
constexpr int NPAIRS = NWARPS / 2;
constexpr int SMEM_QPAIR = (NI8_PAIR && !NI8_PAIR_QREG) ? NPAIRS * 16 * K8_ROW : 0;
constexpr int SMEM_XMAX = NI8_PAIR ? 2 * NPAIRS * 2 * 32 * 4 : 0;
constexpr int SMEM_XP = NI8_PAIR ? 2 * NPAIRS * 2 * 2 * 32 * 8 : 0;
constexpr int SMEM_XL = NI8_PAIR ? NPAIRS * 2 * 32 * 4 : 0;
constexpr int PRING = (NI8_PAIR && NI8_PAIR_RING) ? 2 : 0;  // depth 2 fits beside the stages + LUTs at 99 KB
constexpr int PRING_CODES = TN * (PACKED_ROW_K + PACKED_ROW_V);
constexpr int PRING_STAGE = PRING ? PRING_CODES + TN * 8 : 0;  // K codes, V codes, (kn, vn) u32 pairs
// Two m-tiles per warp read their s8 Q A fragments from smem (one k32 step at
// a time) rather than holding them: the 32 registers they would pin are what
// the doubled O and S need. Each warp's rows, swizzled by 16-byte chunk ^ row.
#ifndef NI8_QSMEM
#define NI8_QSMEM 0
#endif
#ifndef NI8_MINB
#define NI8_MINB 1
#endif
constexpr bool Q_SMEM = MT > 1 || NI8_QSMEM;
static_assert(!NI8_QSMEM || !NI8_QINK, "Q in smem reads the quantised Q scratch");
constexpr int SMEM_Q = Q_SMEM ? TM * D : 0;
// The in-loop block-sparse walk stages each tile's visibility words (sp_kmask, one per key at
// sp_mw 1) and its whole-tile word (sp_tfull) into smem when it resolves the tile's pages, three
// tiles ahead, so the consumer's mask reads shared memory, not global: four slots, tile j in
// slot j % 4.
constexpr int SPK_WORDS = TN + 4;
constexpr bool SPK_PREDEC = NI8_SPARSE && NI8_PREDEC && (TM > 64 || STAGES == 2);
constexpr int SPK_SLOTS = SPK_PREDEC ? STAGES : 4;
constexpr int SMEM_SPK = (NI8_SPARSE && (!NI8_PREDEC || SPK_PREDEC)) ? SPK_SLOTS * SPK_WORDS * 4 : 0;
// NI8_RELBIAS 3: the relative bias of a near tile (one some row reads inside the table's extent) is a product on
// the fp16 tensor cores instead of a 16-term scalar chain per score: the m-tile's factors r (16 rows x rank 16)
// times the BAND of the table the tile's distances span. A 16-row m-tile holds rows of up to RB_OFFS consecutive
// tokens (16 at G = 1), and a row `o` tokens after the m-tile's first reads the table one distance further along
// each key, so the product runs once per token offset with the other offsets' rows zeroed in A: every row's bias
// lands in its own score registers with no exchange. The band (the table columns for distances
// base - i, i < RB_BAND, zero outside [0, E)) is staged per warp and m-tile in shared memory as fp16, one
// distance a 32-byte row, which is what ldmatrix reads as B. r is rounded to fp16 with log2(e) folded in, so the
// product accumulates onto the fp32 score directly. Against the factors build the bias differs by the fp16
// rounding of r * log2(e) and of the table, and by the order of the 16-term sum. Pre-decoded mainloop only.
constexpr bool RB_MMA = NI8_RELBIAS == 3;
constexpr int RB_OFFS = 16;                                   // token offsets of one m-tile, at most
constexpr int RB_BAND = TN + RB_OFFS;                         // band rows (distances) of one tile for one m-tile
// Pad 32-byte (8-bank) band rows to 48 bytes (12 banks) when SMEM allows:
// gcd(12, 32) = 4, so all 8 rows of every ldmatrix.x4 hit disjoint bank groups
// regardless of token offset `o` (zero bank conflicts on RB_MMA).
constexpr int RB_ROW_BASE = NI8_RB_RANK * 2;
#ifndef TKV_SMEM_OPTIN
#define TKV_SMEM_OPTIN 101376
#endif
constexpr int SMEM_BAR = (NI8_PREDEC && NI8_STAGES == 3) ? 2 * STAGES * 8 : 0;
constexpr int RB_ROW = (SMEM_MAIN + SMEM_QPAIR + SMEM_XMAX + SMEM_XP + SMEM_XL + PRING * PRING_STAGE + SMEM_Q + SMEM_SPK + SMEM_BAR + NWARPS * RB_BAND * 48 <= TKV_SMEM_OPTIN) ? 48 : RB_ROW_BASE;
constexpr int SMEM_RB = RB_MMA ? NWARPS * RB_BAND * RB_ROW : 0;
static_assert(!RB_MMA || NI8_PREDEC, "the tensor-core relative bias is the pre-decoded mainloop's");
static_assert(NI8_RB_RANK == 16, "one m16n8k16 step spans the bias rank");
constexpr int SMEM_BYTES = SMEM_MAIN + SMEM_QPAIR + SMEM_XMAX + SMEM_XP + SMEM_XL + PRING * PRING_STAGE + SMEM_Q + SMEM_SPK + SMEM_RB + SMEM_BAR;
static_assert(SMEM_BYTES <= TKV_SMEM_OPTIN, "past the build arch's opt-in dynamic SMEM per block");
constexpr int KSTEPS_S8 = D / 32;               // s8 k32 steps over head_dim
constexpr int KSTEPS_BF = D / 16;               // bf16 k16 steps over head_dim
constexpr int NT_S = TN / 8;                    // score n-tiles per warp (codec tiles)
constexpr int NT_SF = TNF / 8;                  // score n-tiles per warp (fresh tiles)
constexpr int KSTEPS_PV = TNF / 16;             // bf16 k16 steps over the keys (fresh tiles)
constexpr int KSTEPS_PV8 = TN / 32;             // u8.s8 k32 steps over the keys (codec tiles)
constexpr int NT_O = DV / 8;                    // O n-tiles per warp
// Producer geometry: GROUPS threads per key, each owning 32 elements of K and
// of V (codec: bw words of codes each) or every GROUPS-th bf16 chunk (fresh).
constexpr int KEYS_PER_PASS = NTHREADS / GROUPS;
constexpr int PASSES = (TN + KEYS_PER_PASS - 1) / KEYS_PER_PASS;
constexpr int FRESH_CHUNKS_PER_THREAD = BF_CHUNKS / GROUPS;
static_assert(D == 256 || D == 128, "head_dim 128 or 256 (no split-D pass for D=512)");
static_assert(NTHREADS % GROUPS == 0 && BF_CHUNKS % GROUPS == 0, "producer geometry");
static_assert(TN % 16 == 0 && TN >= 16, "TILE_N must be a multiple of 16");
static_assert(TM % WROWS == 0, "TILE_M is 16 * NI8_WARP_MT rows per warp");
static_assert(MT == 1 || (MT == 2 && NI8_PREDEC && !NI8_FRESH && !NI8_QINK && !NI8_PAIR),
              "two m-tiles per warp: the pre-decoded mainloop, Q from the side quantiser");
static_assert(KEYS_PER_PASS * PASSES >= TN, "producer passes must cover the tile");
static_assert(NI8_STAGES == 2 || (NI8_PREDEC && NI8_STAGES == 3),
              "two stages (one barrier per tile), or the pre-decoded build's mbarrier ring (3)");
constexpr bool RINGN = STAGES >= 3;
static_assert(!NI8_FRESH || (NI8_PREDEC && !NI8_RING && !NI8_PAIR && !NI8_VREF && !NI8_QINK && !NI8_CODEC_ONLY),
              "the fresh-quantized build is the pre-decoded mainloop with the side Q quantiser, no ring");
static_assert(!NI8_RELBIAS || !(NI8_SOFTCAP || NI8_ALIBI || NI8_FRESH),
              "the relative bias is exclusive with the other score modifiers and with the fresh build");
static_assert(!NI8_FRESH || !(NI8_SOFTCAP || NI8_ALIBI),
              "the fresh-quantized build folds the V scale into the score before any score modifier");
static_assert(TN % 32 == 0, "codec P.V walks the keys in k32 steps");
static_assert(NI8_RELBIAS != 3 || (TN % 16 == 0), "the tensor-core bias reads two score n-tiles a ldmatrix");
constexpr bool SPARSE = NI8_SPARSE;
static_assert(!SPARSE || !(NI8_FRESH || NI8_RING || NI8_PAIR || NI8_ALIBI || NI8_RELBIAS || NI8_PERSIST),
              "the block-sparse walk is an in-loop codec build with no position-dependent score modifier");
static_assert(TNF == 32 && TN % TNF == 0 && NT_SF <= NT_S, "fresh tiles are 32 keys inside the codec ring");
static_assert(TN * K8_ROW <= V_STAGE, "codec s8 V must fit its stage");
static_assert(D / 32 == 8 || D / 32 == 4, "Q quantiser lane width");

constexpr float NI8_LOG2E = 1.4426950408889634f;
// int32 Q.K -> fp32 without the conversion pipe: |acc| <= 127*127*D < 2^22, so
// bits(acc + 2^23 + 2^22) as a float is 2^23 + 2^22 + acc exactly, and the
// subtraction folds into the scale FMA. The MMA accumulators START at the
// bias, so the sum lands already biased: every partial sum obeys the same
// bound, so no int32 step can wrap, and no per-score add is left.
static_assert(127 * 127 * D < (1 << 22), "magic int->float conversion range");
constexpr int I2F_BIAS = 0x4B400000;  // bits of 2^23 + 2^22
constexpr float I2F_MAGIC = 12582912.f;

// tanh to fp32 rounding. Not tanhf: under --use_fast_math that lowers to the
// hardware tanh.approx, whose error scaled by the cap lands in the score
// itself, on top of the int8 quantisation the kernel is otherwise held to.
// exp2 of a non-positive argument cannot overflow.
__device__ __forceinline__ float ni8_tanh(float x) {
  const float t = exp2f(-2.f * NI8_LOG2E * fabsf(x));
  return copysignf((1.f - t) / (1.f + t), x);
}

struct Ni8Params {
  const __nv_bfloat16* __restrict__ q_bf16;  // (total_q, Hq, D) — fresh tiles' A operand
  const int8_t* __restrict__ q_i8;           // (total_q, Hq, D)
  const float* __restrict__ q_scale;         // (total_q, Hq), softmax_scale*log2e folded
  const uint8_t* __restrict__ kv;            // (NB, BS, slot bytes), slots total_bytes and pages page_stride apart
  const int* __restrict__ block_table;       // (B, pages) rows bt_row_stride apart
  const int* __restrict__ cu_q;              // (B+1,)
  const int* __restrict__ cu_k;              // (B+1,)
  const uint32_t* __restrict__ k_tab;        // prmt kinds: 8 words = low-channel 1-D table (16 B) then high-channel (16 B), int8 codes;
                                             // RQ_K: ENT_K fp32 cell values in LUT units
  const uint32_t* __restrict__ v_tab;
  const uint8_t* __restrict__ k_lut;         // ENT_K entries: u16 (lo s8 | hi s8 << 8) pairs or u8 elements
  const uint8_t* __restrict__ v_lut;         // ENT_V entries, same
  const float* __restrict__ vmax;            // (B, Hkv): max V norm over the codec keys
  // Hybrid fresh chunk (all null/unused when has_fresh == 0).
  const __nv_bfloat16* __restrict__ fresh_k;  // (total_fresh, Hkv, D)
  const __nv_bfloat16* __restrict__ fresh_v;  // (total_fresh, Hkv, D)
  const int* __restrict__ cached_len;         // (B,)
  const int* __restrict__ fresh_off;          // (B,): fresh row = key + fresh_off
  int total_fresh;
  int has_fresh;
  __nv_bfloat16* __restrict__ out;           // (total_q, Hq, D)
  float* __restrict__ lse;                   // (total_q, Hq) or nullptr
  int num_q_heads;
  int num_kv_heads;
  int gqa;
  int page_size;
  int bt_row_stride;  // block_table.stride(0): a column-sliced view of a wider buffer is read in place
  long long total_bytes;  // slot row STRIDE: the composite width under smart-mix, not this layer's slot
  long long page_stride;  // kv_cache.stride(0): a page's slots need not abut the next page's
  int k_packed_off;
  int v_packed_off;
  int k_norm_off;
  int v_norm_off;
  // Page-tail slots: a page's code rows code_stride apart (total_bytes for
  // row slots), a key's norms at its code row + *_norm_off - entry * norm_pull
  // (fused_cs_layout with a page size; 0 for row slots).
  int code_stride;
  int norm_pull;
  // Masking / features.
  int causal;
  int wsl;                                   // window left (keys >= pos - wsl), -1 = none
  int wsr;                                   // window right (keys <= pos + wsr), -1 = causal/none,
                                             // -2 = as -1, and pos in wsl is the first row's for all rows
  const float* __restrict__ sink;            // (Hq,) per-head sink logit (natural log domain) or null
  const int* __restrict__ ancestor;          // (Bm, M, M) tree mask over the trailing M keys, or null
  int ancestor_m;
  int ancestor_seq_stride;                   // M * M when each sequence has its own tree (Bm == B), 0 when one is shared
  // Split-KV partials (num_splits > 1): normalised fp32 O and natural-log LSE per split.
  int num_splits;
  float* __restrict__ o_accum;               // (S, total_q, Hq, D)
  float* __restrict__ lse_accum;             // (S, total_q, Hq)
  float k_unit;       // best_int8_unit over the K centroids (in [maxabs/127, maxabs/64]): K = code_s8 * norm * k_unit
  float v_unit;       // best_int8_unit over the V centroids, likewise
  float scale_log2e;  // softmax_scale * log2(e), the fresh tiles' score scale
  int num_m_blocks;   // m-block slots the grid carries over the WHOLE batch
                      // (SEQGRID: one sequence's blocks, repeated per z)
  int splits_launch;  // splits the grid covers: <= num_splits, the rest are empty by the host's key bound
  int n_items;        // num_m_blocks * splits_launch * Hkv work items (* B under SEQGRID)
  int num_seqs;       // B
  int* tile_counter;  // NI8_SCHED 1: next work item, zeroed per launch
  int q_rows_total;   // total_q * Hq: the split partials' row stride
  unsigned long long* prof;  // NI8_PROFILE only
  // NI8_PREDEC: decoded codec rows, row (b * pd_keys + key) * Hkv + kvh.
  const int8_t* __restrict__ pd_k;           // (B * pd_keys * Hkv, D) s8
  const int8_t* __restrict__ pd_v;
  const float* __restrict__ pd_kn;           // (B * pd_keys * Hkv,) K norm * k_unit
  const float* __restrict__ pd_vn;           // (B * pd_keys * Hkv,) V norm
  int pd_keys;                               // per-sequence key bound of the scratch
  int pd_vpad;                               // NI8_VT: pd_keys rounded up to whole 64-key tiles
  // NI8_PREDEC s8 fresh diagonal: the pre-decode kernel also quantises the
  // hybrid chunk's bf16 rows [cached_len, seq_len) into the scratch, and the
  // mainloop then walks every key as a codec tile (it runs with has_fresh 0).
  int pd_fresh;
  // Bounded key walk (predec_scratch.walk_pieces): this launch owns the codec tiles
  // [kv_lo / TN, kv_hi / TN) of every row's walk. A sequence's LAST piece is
  // the walk's (kv_hi <= 0) or the first whose kv_hi reaches its seq_len; it
  // also owns every tile past the codec extent (the fresh chunk), and later
  // pieces skip the sequence. Pieces partition the tile range, so the masks
  // stay those of the whole sequence. 0 / 0 is the whole walk. Under
  // NI8_PREDEC the scratch holds only the piece's keys, row (key - kv_lo).
  int kv_lo;
  int kv_hi;
  // Running (O, LSE) of an unsplit walk, carried across its pieces: each
  // piece merges its normalised O and LSE into what the previous pieces left
  // (an -inf LSE is empty). The O is held in out's own bytes as fp16 between
  // pieces (three more mantissa bits than bf16, so the intermediate rounding
  // sits well under the output's) and the LSE in lse_accum. 1: a piece before
  // the walk's last; 2: the walk's last. A sequence's last piece merges and
  // leaves bf16 in out -- for every row of it, walked or not, since the
  // others still hold fp16. 0 = no carry.
  int carry;
  // NI8_RING: the ring's rows, tags and geometry (tkv.kernels.loaders.ring);
  // unused otherwise. ring_q is (2, rows, Hkv, D) s8, K rows then V rows;
  // ring_s (2, rows, Hkv) fp32; ring_tag (rows + map,) int32: slot + 1 per
  // row, then the chunk map (see ni8_ring_row).
  const int8_t* __restrict__ ring_q;
  const float* __restrict__ ring_s;
  const int* __restrict__ ring_tag;
  int ring_w;
  int ring_entries;
  // (B, ring_w) int32: the ring row of key seq_len - ring_w + j of sequence b,
  // or -1, resolved by a side kernel before the mainloop runs (NI8_RING_IDX,
  // NI8_VMAX_RING_IDX), so a ring tile's producer reads the row index in one load
  // instead of the block-table -> tag chain.
  int* __restrict__ ring_idx;
  // NI8_ALIBI: (Hq,) fp32 slopes in the natural-log domain.
  const float* __restrict__ alibi_slopes;
  // NI8_SOFTCAP: cap * log2(e), the cap in the score's own (log2) domain, and
  // its reciprocal.
  float softcap_l2;
  float inv_softcap_l2;
  // NI8_FRESH: (rows,) fp32 reciprocal V scale per scratch row; pd_vn holds its log2.
  const float* __restrict__ pd_iv;
  // NI8_FRESH: z slices of the pre-pass grid. Slice z of (b, kvh) writes its
  // V-scale max to vmax[(b * Hkv + kvh) * pd_z + z]; the mainloop reduces them.
  int pd_z;
  // Elements between consecutive tokens' rows of out (Hq * D when packed): a
  // fresh build may write into a strided column slice of a wider buffer.
  long long out_tok_stride;
  // NI8_FRESH: elements between consecutive tokens' rows of q_bf16 and of
  // fresh_k / fresh_v (heads packed at D), so they may be column slices of a
  // projection's output.
  long long q_tok;
  long long kv_tok;
  // NI8_FRESH's QK prologue, each part off when null: per-head RMSNorm of Q
  // and K with fp32 (D,) weights and norm_eps, then the interleaved-pair RoPE
  // from fp32 (tokens, D) tables at rope_tok per token (see fresh_qk_prologue).
  const float* norm_q;
  const float* norm_k;
  float norm_eps;
  const float* rope_cos;
  const float* rope_sin;
  long long rope_tok;
  // The tables at pair resolution, (tokens, D / 2): one angle per interleaved
  // pair, the same fp32 values a (tokens, D) table repeats, at half the bytes.
  int rope_pair;
  // Pooled split-KV (ni8_pool_build): CTAs per sequence in the pool, 0 for a
  // fixed count per sequence, and the map the vmax pre-pass wrote for this call.
  int pool;
  const int* pool_map;
  // NI8_RELBIAS 1: the factors (total_q, Hq, 16) fp32, the table (16, rel_e) fp32. NI8_RELBIAS 2: the
  // per-distance logits (total_q, Hq, rel_e) fp32 (tkv.rel_logits: the same fma chain, evaluated ahead)
  // and no table; a separate instantiation, so the factors build is the same code as before.
  const float* __restrict__ rel_r;
  const float* __restrict__ rel_p;
  const uint32_t* __restrict__ rel_pt;
  int rel_e;
  // 1: `sink` is per token, (total_q, Hq), indexed by the flat (token, head) row of q;
  // 0: per head, (Hq,).
  int sink_tok;
  // Block-sparse walk (ni8_sparse_tiles_kernel), null sp_cnt for a dense one. An m-block's slot
  // ni8_sparse_slot lists the logical KV blocks of sp_bs keys its query tokens selected,
  // ascending; the walk visits only their keys, and row r sees a listed key when its token's bit
  // (token - the m-block's first token) is set in the block's sp_mw mask words and the causal or
  // window bound admits the key's logical position.
  const int* __restrict__ sp_cnt;            // (slots,): keys that exist in the slot's blocks
  const int* __restrict__ sp_idx;            // (slots, sp_cap)
  // Per walked key, the m-block's tokens that see it: (slots, sp_cap, sp_bs, sp_mw).
  const uint32_t* __restrict__ sp_kmask;
  // Per slot, bit j set when every token of the m-block sees every key of walk tile j, so the
  // tile needs no mask: (slots, sp_tfw).
  const uint32_t* __restrict__ sp_tfull;
  int sp_tfw;
  int sp_cap;
  int sp_bs;
  int sp_mw;
  // 1: sp_idx entries hold pre-resolved (page << ps_shift) | slot_offset
  // instead of logical block ids, eliminating the inner-loop block_table chase.
  int sp_direct;
  // NI8_SPARSE && NI8_PREDEC: the call's selected blocks per sequence, ascending (sp_upage,
  // (B, sp_ucap); sp_ucnt of them), decoded to scratch row (b, i * sp_bs + key); sp_cidx is
  // each list entry's i.
  const int* __restrict__ sp_cidx;           // (slots, sp_cap)
  const int* __restrict__ sp_upage;          // (B, sp_ucap)
  const int* __restrict__ sp_ucnt;           // (B,)
  int sp_ucap;
};

// The block-sparse slot of m-block mb of sequence b: the m-block-coordinate base of the sequence
// (ni8_m_block_coord's, relative to cu_q[0]) plus mb, so sequences' slots never overlap and a
// launch over total_q rows of num_seqs sequences needs total_q * gqa / TM + num_seqs + 1 slots.
__device__ __forceinline__ int ni8_sparse_slot(const int* cu_q, int b, int mb, int gqa) {
  return (cu_q[b] - cu_q[0]) * gqa / TM + b + mb;
}

// The first key any query row of a sequence can see: the left window edge of
// its first query token (the mainloop's lim_lo at row 0), 0 without a window.
// Every pre-pass over a sequence's keys starts here, so a sliding layer's
// scales and decoded rows depend only on keys the layer can attend, and a
// prefill chunk does not decode the history behind the window.
__device__ __forceinline__ int ni8_window_lo(int wsl, int seq_len, int s_q) {
  return wsl >= 0 ? max(seq_len - s_q - wsl, 0) : 0;
}

// The ring index is resolved by a side kernel, which every build but the
// in-prologue quantiser (NI8_QINK) and the pair prototype launches.
#define NI8_RING_IDX (NI8_RING && !NI8_QINK && !NI8_PAIR)
// Which one: the V-norm pre-pass when the build runs one (it already walks
// every window key's slot and ring row to bound the V scale, so the index is
// one store there), else the Q quantiser's extra blocks. In the quantiser the
// block-table -> chunk-map -> tag chain is the longest dependent chain of the
// launch, so it sets that kernel's duration.
#define NI8_VMAX_RING_IDX (NI8_RING_IDX && !NI8_VREF && !NI8_PREDEC)

#if NI8_RING
// The ring row holding key t (physical slot s) of a sequence of seq_len keys,
// or -1. The same rule as the decode kernel's Loader::ring_entry: only one of the
// newest ring_w keys is looked up, through the chunk map stored after the tags
// (tkv.kernels.loaders.ring: CHUNK, MAP), and only a tag naming the slot hits,
// so a prefix-cache page, a reused page or a lost claim reads the codes.
__device__ __forceinline__ long long ni8_ring_row(const Ni8Params& p, int t, int seq_len, long long s) {
  if (t < seq_len - p.ring_w) return -1;
  const int loc = __ldg(p.ring_tag + p.ring_entries + (int)(((unsigned long long)s >> TQ_RING_CHUNK_LOG2) & (TQ_RING_MAP - 1)));
  if (loc < 0) return -1;
  const long long i = ((long long)loc << TQ_RING_CHUNK_LOG2) | (s & ((1 << TQ_RING_CHUNK_LOG2) - 1));
  return __ldg(p.ring_tag + i) == (int)(s + 1) ? i : -1;
}
#endif

__device__ __forceinline__ uint32_t smem_u32(const void* p) {
  return static_cast<uint32_t>(__cvta_generic_to_shared(p));
}

__device__ __forceinline__ void mma_s8(int32_t (&c)[4], const uint32_t (&a)[4], uint32_t b0,
                                       uint32_t b1) {
  asm volatile(
      "mma.sync.aligned.m16n8k32.row.col.s32.s8.s8.s32 {%0,%1,%2,%3}, {%4,%5,%6,%7}, {%8,%9}, "
      "{%0,%1,%2,%3};\n"
      : "+r"(c[0]), "+r"(c[1]), "+r"(c[2]), "+r"(c[3])
      : "r"(a[0]), "r"(a[1]), "r"(a[2]), "r"(a[3]), "r"(b0), "r"(b1));
}

// v << 1 on the ALU pipe. A plain `<< 1` lets ptxas spell it IMAD.SHL, on the
// pipe the P scale's IMAD.HI and the softmax's FMUL/FFMA/FADD already queue on;
// a funnel shift of (v : 0) is the same 32 bits and is always an SHF. The
// lift's doubling and the down-move's are each one per O register, so the
// spelling decides where most of the rescale's instructions issue.
// docs/records/pow2-grid-lift-on-predec.md has the race.
__device__ __forceinline__ int32_t shl1(int32_t v) {
  return (int32_t)__funnelshift_l(0u, (uint32_t)v, 1);
}
// v << k, 1 <= k <= 31, the same SHF spelling with the count in a register.
__device__ __forceinline__ int32_t shlk(int32_t v, int k) {
  return (int32_t)__funnelshift_l(0u, (uint32_t)v, (uint32_t)k);
}

// NI8_PDOWN 2: how many bits a tile with max `mx` moves the row scale `m`
// down, 0 for none. The whole deficit less one bit (so the moved tile tops out
// at half the grid and p <= 1/2 for every key of it), capped by the room the
// quad row sum `lq` leaves: the largest k with lq * 2^k <= 2^LOG2_2LDOWN =
// 2 * L_DOWN, read exactly off lq's exponent. After the move l <= 2 * L_DOWN,
// which is where one doubling at l <= L_DOWN lands, so E <= 255 * l <=
// 510 * L_DOWN as before and the accumulator bound is unchanged. A tile the
// mask hid entirely (mx at the -1e30 sentinel) does not move the scale.
// It is positive exactly when m - mx >= 2, lq <= L_DOWN and the tile is not
// all masked, which is the gate the mainloop calls it under.
template <int LOG2_2LDOWN>
__device__ __forceinline__ int pdown_deficit_bits(float m, float mx, float lq) {
  const uint32_t b = __float_as_uint(lq);  // lq >= 0
  const int ceil_log2 = (int)(b >> 23) - 127 + ((b & 0x7fffffu) != 0u);
  const int room = LOG2_2LDOWN - ceil_log2;
  const int deficit = (int)fminf(fmaxf(floorf(m - mx) - 1.f, 0.f), 31.f);
  return mx > -1e29f ? max(min(deficit, room), 0) : 0;
}

// Rescale one int32 accumulator by an arbitrary ratio in [0, 1), exactly
// enough. The integer-grid lift can only shift, which is why its bounds are
// rounded up to powers of two in the first place; a Q31 multiply removes that
// constraint for about two extra instructions at a lift.
//
// THE ERROR IT ADDS IS NOT THE ERROR IT REMOVES. `num` carries the ratio to
// 2^-32 and the rounded shift adds at most half a unit, so a rescale is within
// ~2.5 units of an accumulator whose magnitude the overflow guard holds near
// 2^30 -- about 2e-9 relative. What it buys is up to a factor of two on a
// 255-level grid, about 4e-3. Six orders of magnitude, in favour.
//
// AND IT IS SPELLED AS THE HIGH HALF OF A 32x32 MULTIPLY, NOT AS A 64-BIT ONE,
// because this is inlined once per ACCUMULATOR REGISTER and there are NT_O * 4
// of them. `((int64)v * num + 2^30) >> 31` assembles to five instructions
// (`IMAD.WIDE.U32`, `SHF.R.U64`, the carry add, `IMAD`, `SHF.R.S32.HI`) and
// pushes spill besides; `IMAD.HI` is the same product's upper half in one. The
// difference is what a rescaling bound costs, and it is most of it: the two
// ceilings this helper exists to remove are worth two instructions between
// them, so a spelling that bills five per register decides the arm on its own.
// docs/records/mulhi-rescale-spelling.md has the census
// and the race.
//
// WHAT THE CHEAP SPELLING GIVES UP is the half-unit round and the low bit of
// the result -- a couple of units, against the ~2.5 the paragraph above
// already budgets on an accumulator the overflow guard holds near 2^30. That
// is an argument, so it was measured rather than believed: the arm's fidelity
// against the fp64 oracle is identical to four decimals either way.
__device__ __forceinline__ int32_t rescale_q31(int32_t v, uint32_t num) {
  return shl1(__mulhi(v, (int)num));
}

__device__ __forceinline__ void mma_u8s8(int32_t (&c)[4], const uint32_t (&a)[4], uint32_t b0,
                                         uint32_t b1) {
  asm volatile(
      "mma.sync.aligned.m16n8k32.row.col.s32.u8.s8.s32 {%0,%1,%2,%3}, {%4,%5,%6,%7}, {%8,%9}, "
      "{%0,%1,%2,%3};\n"
      : "+r"(c[0]), "+r"(c[1]), "+r"(c[2]), "+r"(c[3])
      : "r"(a[0]), "r"(a[1]), "r"(a[2]), "r"(a[3]), "r"(b0), "r"(b1));
}

__device__ __forceinline__ void mma_bf16(float (&c)[4], const uint32_t (&a)[4], uint32_t b0,
                                         uint32_t b1) {
  asm volatile(
      "mma.sync.aligned.m16n8k16.row.col.f32.bf16.bf16.f32 {%0,%1,%2,%3}, {%4,%5,%6,%7}, "
      "{%8,%9}, {%0,%1,%2,%3};\n"
      : "+f"(c[0]), "+f"(c[1]), "+f"(c[2]), "+f"(c[3])
      : "r"(a[0]), "r"(a[1]), "r"(a[2]), "r"(a[3]), "r"(b0), "r"(b1));
}

// The same atom on fp16 operands (the relative-bias product, RB_MMA).
// FP16-accumulate runs at 2x throughput on sm_89 (330 vs 165 TFLOPS) and
// sm_120 (419 vs 209 TFLOPS) for the rank-16 additive bias.
__device__ __forceinline__ void mma_f16_f16acc(uint32_t (&c)[2], const uint32_t (&a)[4], uint32_t b0,
                                               uint32_t b1) {
  asm volatile(
      "mma.sync.aligned.m16n8k16.row.col.f16.f16.f16.f16 {%0,%1}, {%2,%3,%4,%5}, {%6,%7}, {%0,%1};\n"
      : "+r"(c[0]), "+r"(c[1])
      : "r"(a[0]), "r"(a[1]), "r"(a[2]), "r"(a[3]), "r"(b0), "r"(b1));
}

__device__ __forceinline__ void ldsm_x4(uint32_t (&r)[4], uint32_t addr) {
  asm volatile("ldmatrix.sync.aligned.m8n8.x4.shared.b16 {%0,%1,%2,%3}, [%4];\n"
               : "=r"(r[0]), "=r"(r[1]), "=r"(r[2]), "=r"(r[3])
               : "r"(addr));
}

__device__ __forceinline__ void ldsm_x4_trans(uint32_t (&r)[4], uint32_t addr) {
  asm volatile("ldmatrix.sync.aligned.m8n8.x4.trans.shared.b16 {%0,%1,%2,%3}, [%4];\n"
               : "=r"(r[0]), "=r"(r[1]), "=r"(r[2]), "=r"(r[3])
               : "r"(addr));
}

// Logical 16-byte chunk c of a codec s8 V row is stored at s8_chunk(c) ^
// (key & 7). A 128-bit store is served eight lanes at a time, and a phase of
// the producer is the eight parts of ONE key writing chunks 2p (then 2p+1):
// without the flip, parts p and p+4 share a bank group and every phase
// replays. Flipping bit 0 of the chunks with bit 3 set spreads the eight parts
// over eight groups. The V consumer does not pay for it: s8_chunk only moves
// chunks within their 16-aligned pair, so it keeps the address it always
// issued and the flip becomes which O n-tiles that load accumulates into -- a
// compile-time renaming, since ch is an unrolled constant there. The K tile
// keeps the plain layout: flipping it too makes its stores conflict-free but
// measured slower than flipping V alone (the K consumer's address changes).
// docs/records/s8-tile-store-banks.md has the race.
// It is an involution: s8_chunk(s8_chunk(c)) == c.
__host__ __device__ constexpr int s8_chunk(int c) { return c ^ ((c >> 3) & 1); }
// NI8_VT: the pre-decoded build's V scratch is the P.V B operand itself. Per
// (sequence, KV head) every 32 keys from the walk's first key form one slab
// of 32 * D bytes at ((b * Hkv + kvh) * pd_vpad + key0) * D, laid out as
// 16-byte rows ((t * 2 + h) * 8 + g): O n-tile t (dim (t >> 1) * 16 + 2g +
// (t & 1), the codec phase's O column order), k-step half h, MMA group g;
// byte s of a row is key h * 16 + vt_slot_key(s), the k-slot <-> key order pa[]
// is packed in. A plain ldmatrix.x4 at slab + (t >> 1) * 512 + lane * 16 then
// hands lane (g, c) the u8.s8 k32 B fragments of n-tiles t and t + 1 with no
// byte permute, and each 8-lane phase reads 128 contiguous bytes.
#ifndef NI8_VT
#define NI8_VT (NI8_PREDEC && !NI8_FRESH && !NI8_SPARSE)
#endif
__host__ __device__ constexpr int vt_slot_key(int s) { return ((s >> 2) << 1) + (s & 1) + ((s >> 1) & 1) * 8; }
__host__ __device__ constexpr int vt_row_dim(int row) {  // dim of slab row (t * 2 + h) * 8 + g
  return ((row >> 4) >> 1) * 16 + 2 * (row & 7) + ((row >> 4) & 1);
}

__device__ __forceinline__ void cp_async_16(uint32_t dst, const void* src) {
  asm volatile("cp.async.cg.shared.global [%0], [%1], 16;\n" ::"r"(dst), "l"(src));
}

__device__ __forceinline__ void cp_async_16_pred(uint32_t dst, const void* src, bool pred) {
  const int src_bytes = pred ? 16 : 0;
  asm volatile("cp.async.cg.shared.global [%0], [%1], 16, %2;\n" ::"r"(dst), "l"(src), "r"(src_bytes));
}

__device__ __forceinline__ void cp_async_4(uint32_t dst, const void* src) {
  asm volatile("cp.async.ca.shared.global [%0], [%1], 4;\n" ::"r"(dst), "l"(src));
}

__device__ __forceinline__ void cp_async_4_pred(uint32_t dst, const void* src, bool pred) {
  const int src_bytes = pred ? 4 : 0;
  asm volatile("cp.async.ca.shared.global [%0], [%1], 4, %2;\n" ::"r"(dst), "l"(src), "r"(src_bytes));
}

__device__ __forceinline__ void cp_async_commit() { asm volatile("cp.async.commit_group;\n" ::); }

__device__ __forceinline__ void cp_async_wait_all() { asm volatile("cp.async.wait_group 0;\n" ::); }

__device__ __forceinline__ void cp_async_wait_1() { asm volatile("cp.async.wait_group 1;\n" ::); }

// sm_80 mbarrier: the pre-decoded ring's FULL / EMPTY handshake (RINGN).
__device__ __forceinline__ void mbar_init(uint32_t bar, uint32_t count) {
  asm volatile("mbarrier.init.shared.b64 [%0], %1;\n" ::"r"(bar), "r"(count) : "memory");
}
// Arrive once every cp.async this thread issued so far has landed (the pending
// count is not raised: the barrier's count already holds one arrival per thread).
__device__ __forceinline__ void mbar_cp_async_arrive(uint32_t bar) {
  asm volatile("cp.async.mbarrier.arrive.noinc.shared.b64 [%0];\n" ::"r"(bar) : "memory");
}
__device__ __forceinline__ void mbar_arrive(uint32_t bar) {
  asm volatile("{\n\t.reg .b64 st;\n\tmbarrier.arrive.shared.b64 st, [%0];\n\t}\n" ::"r"(bar) : "memory");
}
// Wait until the phase of parity `parity` has completed.
__device__ __forceinline__ void mbar_wait(uint32_t bar, uint32_t parity) {
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 900
  asm volatile(
      "{\n\t.reg .pred done;\n"
      "MBAR_WAIT:\n\t"
      "mbarrier.try_wait.parity.shared::cta.b64 done, [%0], %1;\n\t"
      "@!done bra MBAR_WAIT;\n\t}\n" ::"r"(bar),
      "r"(parity)
      : "memory");
#else
  asm volatile(
      "{\n\t.reg .pred done;\n"
      "MBAR_WAIT:\n\t"
      "mbarrier.test_wait.parity.shared.b64 done, [%0], %1;\n\t"
      "@!done bra MBAR_WAIT;\n\t}\n" ::"r"(bar),
      "r"(parity)
      : "memory");
#endif
}

// sm_90+ TMA 1D bulk copy into shared memory, tracked by mbarrier::complete_tx::bytes.
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 900
#define NI8_TMA (NI8_VT && RINGN)
__device__ __forceinline__ void mbar_arrive_expect_tx(uint32_t bar, uint32_t tx_bytes) {
  asm volatile("mbarrier.arrive.expect_tx.shared::cta.b64 _, [%0], %1;\n" ::"r"(bar), "r"(tx_bytes) : "memory");
}
__device__ __forceinline__ void tma_bulk_1d(uint32_t dst, const void* src, uint32_t bytes, uint32_t bar) {
  asm volatile(
      "cp.async.bulk.shared::cta.global.mbarrier::complete_tx::bytes [%0], [%1], %2, [%3];\n"
      ::"r"(dst), "l"(src), "r"(bytes), "r"(bar)
      : "memory");
}
#else
#define NI8_TMA 0
__device__ __forceinline__ void mbar_arrive_expect_tx(uint32_t, uint32_t) {}
__device__ __forceinline__ void tma_bulk_1d(uint32_t, const void*, uint32_t, uint32_t) {}
#endif

__device__ __forceinline__ uint32_t pack_bf16x2(float lo, float hi) {
  __nv_bfloat162 v = __floats2bfloat162_rn(lo, hi);
  return *reinterpret_cast<uint32_t*>(&v);
}

__device__ __forceinline__ uint32_t pack_f16x2(float lo, float hi) {
  __half2 v = __floats2half2_rn(lo, hi);
  return *reinterpret_cast<uint32_t*>(&v);
}

__device__ __forceinline__ float bf16_bits_to_float(uint32_t bits16) {
  return __uint_as_float(bits16 << 16);
}

// ---------------------------------------------------------------------------
// Code decode: 32 codes of BW bits (tkv bit stream) -> 32 s8 through the
// lane-private table (entry i at element i*32 of the lane's copy).
// ---------------------------------------------------------------------------
template <int BW>
__device__ __forceinline__ uint32_t code_at(const uint32_t* w, int v) {
  constexpr uint32_t MASK = (1u << BW) - 1u;
  const int bit = v * BW;
  const int wi = bit >> 5;
  const int sh = bit & 31;
  if (sh + BW <= 32) return (w[wi] >> sh) & MASK;
  return ((w[wi] >> sh) | (w[wi + 1 < BW ? wi + 1 : wi] << (32 - sh))) & MASK;
}

template <int BW, bool PAIR, int COPIES>
__device__ __forceinline__ void decode32(const uint32_t* w, const uint8_t* lut_lane, uint32_t (&o)[8]) {
  if constexpr (PAIR) {
    const uint16_t* lut = reinterpret_cast<const uint16_t*>(lut_lane);
#pragma unroll
    for (int q = 0; q < 8; ++q) {  // output word q = elements 4q..4q+3 = pairs 2q, 2q+1
      uint32_t i0, i1;
      if constexpr (BW == 4) {  // a pair is a byte
        i0 = (w[q >> 1] >> (16 * (q & 1))) & 0xFFu;
        i1 = (w[q >> 1] >> (16 * (q & 1) + 8)) & 0xFFu;
      } else if constexpr (BW == 2) {  // a pair is a nibble
        i0 = (w[q >> 2] >> (8 * (q & 3))) & 0xFu;
        i1 = (w[q >> 2] >> (8 * (q & 3) + 4)) & 0xFu;
      } else {
        i0 = code_at<BW>(w, 4 * q) | (code_at<BW>(w, 4 * q + 1) << BW);
        i1 = code_at<BW>(w, 4 * q + 2) | (code_at<BW>(w, 4 * q + 3) << BW);
      }
      const uint32_t e0 = lut[i0 * COPIES];
      const uint32_t e1 = lut[i1 * COPIES];
      o[q] = e0 | (e1 << 16);
    }
  } else {
#pragma unroll
    for (int q = 0; q < 8; ++q) {
      uint32_t acc = 0;
#pragma unroll
      for (int j = 0; j < 4; ++j) {
        uint32_t c;
        if constexpr (BW == 8) c = (w[q] >> (8 * j)) & 0xFFu;
        else c = code_at<BW>(w, 4 * q + j);
        acc |= static_cast<uint32_t>(lut_lane[c * COPIES]) << (8 * j);
      }
      o[q] = acc;
    }
  }
}

// prmt decode (#1013): the table lives in registers and the code word's
// own fields are the byte-permute selectors, so 32 codes cost a handful of
// permutes and no shared-memory traffic. A 16-byte table (<= 4 bits) is
// four words; one prmt reads 8 bytes, so the 4-bit chain selects inside
// each table half with bit 3 cleared and picks the half through a byte
// mask built by a third prmt. 2 and 3 bits spread their codes into
// selector nibbles and index one 4- or 8-byte source directly.
template <int BW>
__device__ __forceinline__ uint32_t group4_bits(const uint32_t* w, int q) {  // codes 4q..4q+3
  constexpr int WIDTH = 4 * BW;
  const int bit = q * WIDTH;
  const int wi = bit >> 5;
  const int sh = bit & 31;
  const uint32_t mask = (1u << WIDTH) - 1u;
  if (sh + WIDTH <= 32) return (w[wi] >> sh) & mask;
  return ((w[wi] >> sh) | (w[wi + 1 < BW ? wi + 1 : wi] << (32 - sh))) & mask;
}
template <int BW>
__device__ __forceinline__ uint32_t prmt_lookup4(const uint32_t* tab, uint32_t x) {
  if constexpr (BW == 4) {
    const uint32_t sel = x & 0x7777u;
    const uint32_t a = __byte_perm(tab[0], tab[1], sel);
    const uint32_t b = __byte_perm(tab[2], tab[3], sel);
    const uint32_t m = __byte_perm(0x0000FF00u, 0u, (x >> 3) & 0x1111u);
    return (b & m) | (a & ~m);
  } else if constexpr (BW == 3) {
    const uint32_t sel = (x & 0x7u) | ((x & 0x38u) << 1) | ((x & 0x1C0u) << 2) | ((x & 0xE00u) << 3);
    return __byte_perm(tab[0], tab[1], sel);
  } else {
    const uint32_t sel = (x & 0x3u) | ((x & 0xCu) << 2) | ((x & 0x30u) << 4) | ((x & 0xC0u) << 6);
    return __byte_perm(tab[0], 0u, sel);
  }
}
template <int BW, bool SEP>
__device__ __forceinline__ void decode32_prmt(const uint32_t* w, const uint32_t* tab, uint32_t (&o)[8]) {
#pragma unroll
  for (int q = 0; q < 8; ++q) {
    const uint32_t x = group4_bits<BW>(w, q);
    const uint32_t a = prmt_lookup4<BW>(tab, x);
    if constexpr (SEP) {  // even elements from the low-channel table, odd from the high-channel one
      const uint32_t b = prmt_lookup4<BW>(tab + 4, x);
      o[q] = (a & 0x00FF00FFu) | (b & 0xFF00FF00u);
    } else {
      o[q] = a;
    }
  }
}

// The per-call scratch the launches after the Q quantiser accumulate into:
// the V-norm bound (atomicMax from zero) and the split / carry LSE (-inf is
// "no key seen"). The quantiser runs first in the stream and every thread of
// its grid strides over these, so a call needs no fill launch of its own.
struct Ni8Init {
  float* vmax;  // (B, Hkv) set to 0, or null
  int n_vmax;
  float* lse;   // lse_accum set to -inf, or null
  long long n_lse;
  // Pooled split-KV map (ni8_pool_build), or null: one int4 per pool CTA.
  int* pool_map;
  int pool_items;  // num_m_blocks * pool: the grid's slots x splits of one KV head
  int pool;        // CTAs per sequence the pool starts from
  int pool_wave;   // CTAs one wave of the card holds per KV head
  int num_splits;  // the arena's partials: no sequence takes more
  const int* cu_q;
  const int* cu_k;
  int num_seqs;
  int gqa;
  int causal;
};

// A fresh build's u8 P is dithered: round(x - 1/2 + d) = floor(x + d) with d in
// [0, 1), so E[P] = x and a key whose 255 p' sits under half a step keeps its
// mass ON AVERAGE instead of always rounding to 0 while the fp32 row sum keeps
// all of it. Rounding to nearest attenuates a diffuse row's output by the tail
// it drops, the same direction at every call and every step of a denoise;
// FLUX.3 Klein's 1024^2 joint blocks lost 0.14% of the output's scale that way,
// with 14% of the error a per-channel constant (arbi-serve
// scripts/imagegen/attn_kv_error_budget.py). The LLM builds keep
// round-to-nearest: their rows are sharp and tie bf16 on TVD
// (docs/records/fresh-diagonal-s8.md).
//
// d is a Weyl sequence over the keys, d = frac(seed(row) + key * phi) in 32-bit
// fixed point, rotated by a hash of the query row: per element one integer
// multiply-add and a conversion (a per-element hash measured 10-20% on the
// call), and still unbiased for every key because each row's rotation is
// independent. pdither_seed is the row's rotation; pdither_offset returns d - 1/2.
__device__ __forceinline__ uint32_t pdither_seed(uint32_t row) {
  uint32_t h = row * 0x9E3779B1u;
  h ^= h >> 16;
  h *= 0x7feb352du;
  h ^= h >> 15;
  h *= 0x846ca68bu;
  h ^= h >> 16;
  return h;
}
__device__ __forceinline__ float pdither_offset(uint32_t seed, int key) {
  return (float)((seed + (uint32_t)key * 0x9E3779B9u) >> 8) * (1.f / 16777216.f) - 0.5f;
}

// Walsh-Hadamard butterflies (NI8_FRESH), unnormalised, natural (Sylvester)
// order: stage h pairs index i with i ^ h as (lo + hi, lo - hi). A row of D
// sits as N consecutive values per lane over LANES consecutive lanes, so
// index bits below log2(N) are in registers and the rest are lane bits.
template <int N>
__device__ __forceinline__ void fwht_regs(float (&v)[N]) {
#pragma unroll
  for (int h = 1; h < N; h <<= 1) {
#pragma unroll
    for (int i = 0; i < N; ++i) {
      if ((i & h) == 0) {
        const float a = v[i], b = v[i + h];
        v[i] = a + b;
        v[i + h] = a - b;
      }
    }
  }
}
template <int N, int LANES>
__device__ __forceinline__ void fwht_lanes(float (&v)[N], unsigned mask) {
  const int lane = threadIdx.x & 31;
#pragma unroll
  for (int h = 1; h < LANES; h <<= 1) {
    const bool hi = (lane & h) != 0;
#pragma unroll
    for (int i = 0; i < N; ++i) {
      const float o = __shfl_xor_sync(mask, v[i], h);
      v[i] = hi ? o - v[i] : v[i] + o;
    }
  }
}

#if NI8_FRESH
// The fresh build's QK prologue (tkv.attend_fresh_quantized's qk_norm / rope)
// on N consecutive values v of one row, columns d0.., the row held by LANES
// lanes (mask): the per-head RMSNorm in fp32 with weight w, then the
// interleaved-pair RoPE of token tok (out[2i] = y[2i] c[2i] - y[2i+1] s[2i],
// out[2i+1] = y[2i+1] c[2i+1] + y[2i] s[2i+1]: pairs sit in one lane), then
// the bf16 rounding an eager glue gives its Q/K before attention. So the
// projection's columns are read once, straight into the encode.
template <int N, int LANES>
__device__ __forceinline__ void fresh_qk_prologue(float (&v)[N], const float* __restrict__ w, const Ni8Params& p,
                                                  int d0, long long tok, unsigned mask) {
  if (w == nullptr && p.rope_cos == nullptr) return;
  if (w != nullptr) {
    float ss = 0.f;
#pragma unroll
    for (int i = 0; i < N; ++i) ss = fmaf(v[i], v[i], ss);
#pragma unroll
    for (int o = LANES / 2; o > 0; o >>= 1) ss += __shfl_xor_sync(mask, ss, o);
    const float r = rsqrtf(ss * (1.f / D) + p.norm_eps);
#pragma unroll
    for (int i = 0; i < N; i += 4) {
      const float4 wv = __ldg(reinterpret_cast<const float4*>(w + d0 + i));
      v[i] = v[i] * r * wv.x;
      v[i + 1] = v[i + 1] * r * wv.y;
      v[i + 2] = v[i + 2] * r * wv.z;
      v[i + 3] = v[i + 3] * r * wv.w;
    }
  }
  if (p.rope_cos != nullptr) {
    if (p.rope_pair) {
      // One angle per pair: element 2i and 2i+1 both read entry i.
      const float* cs = p.rope_cos + tok * p.rope_tok + d0 / 2;
      const float* sn = p.rope_sin + tok * p.rope_tok + d0 / 2;
#pragma unroll
      for (int i = 0; i < N; i += 4) {
        const float2 c = __ldg(reinterpret_cast<const float2*>(cs + i / 2));
        const float2 s = __ldg(reinterpret_cast<const float2*>(sn + i / 2));
        const float e0 = v[i], o0 = v[i + 1], e1 = v[i + 2], o1 = v[i + 3];
        v[i] = e0 * c.x - o0 * s.x;
        v[i + 1] = o0 * c.x + e0 * s.x;
        v[i + 2] = e1 * c.y - o1 * s.y;
        v[i + 3] = o1 * c.y + e1 * s.y;
      }
    } else {
      const float* cs = p.rope_cos + tok * p.rope_tok + d0;
      const float* sn = p.rope_sin + tok * p.rope_tok + d0;
#pragma unroll
      for (int i = 0; i < N; i += 4) {
        const float4 c = __ldg(reinterpret_cast<const float4*>(cs + i));
        const float4 s = __ldg(reinterpret_cast<const float4*>(sn + i));
        const float e0 = v[i], o0 = v[i + 1], e1 = v[i + 2], o1 = v[i + 3];
        v[i] = e0 * c.x - o0 * s.x;
        v[i + 1] = o0 * c.y + e0 * s.y;
        v[i + 2] = e1 * c.z - o1 * s.z;
        v[i + 3] = o1 * c.w + e1 * s.w;
      }
    }
  }
#pragma unroll
  for (int i = 0; i < N; ++i) v[i] = __bfloat162float(__float2bfloat16_rn(v[i]));
}
#endif

// One warp's (token, head) row of D bf16 at src -> int8 + scale at row
// (NI8_FRESH: through the QK prologue when pro is set, then rotated, 1/sqrt(D)
// in the scale): the side quantiser's body, and the fresh pre-pass's Q blocks.
__device__ __forceinline__ void quantize_q_src(const __nv_bfloat16* __restrict__ src, int8_t* __restrict__ q_i8,
                                               float* __restrict__ q_scale, int row, float scale_log2e,
                                               const Ni8Params* pro, long long tok) {
  constexpr int PER_LANE = D / 32;  // 8 (uint4) or 4 (uint2) bf16 per lane
  constexpr int NW = PER_LANE / 2;
  const int lane = threadIdx.x % 32;
  uint32_t w[NW];
  if constexpr (NW == 4) {
    const uint4 raw = *reinterpret_cast<const uint4*>(src + lane * PER_LANE);
    w[0] = raw.x; w[1] = raw.y; w[2] = raw.z; w[3] = raw.w;
  } else {
    const uint2 raw = *reinterpret_cast<const uint2*>(src + lane * PER_LANE);
    w[0] = raw.x; w[1] = raw.y;
  }
  float v[PER_LANE];
  float amax = 0.f;
#pragma unroll
  for (int i = 0; i < NW; ++i) {
    v[2 * i] = bf16_bits_to_float(w[i] & 0xFFFFu);
    v[2 * i + 1] = bf16_bits_to_float(w[i] >> 16);
  }
#if NI8_FRESH
  if (pro != nullptr) fresh_qk_prologue<PER_LANE, 32>(v, pro->norm_q, *pro, lane * PER_LANE, tok, 0xffffffffu);
  // Q in K's rotated basis; 1/sqrt(D) rides in the row scale below.
  fwht_regs<PER_LANE>(v);
  fwht_lanes<PER_LANE, 32>(v, 0xffffffffu);
#endif
#pragma unroll
  for (int i = 0; i < PER_LANE; ++i) amax = fmaxf(amax, fabsf(v[i]));
#pragma unroll
  for (int o = 16; o > 0; o >>= 1) amax = fmaxf(amax, __shfl_xor_sync(0xffffffffu, amax, o));
  const float sc = amax > 0.f ? amax * (1.f / 127.f) : 1.f;
  constexpr float ROW_NORM = NI8_FRESH ? 1.f / (D == 128 ? 11.313708498984761f : 16.f) : 1.f;
  const float inv = 1.f / sc;
  uint32_t packed[NW / 2 > 0 ? NW / 2 : 1];
#pragma unroll
  for (int i = 0; i < PER_LANE / 4; ++i) {
    uint32_t pk = 0;
#pragma unroll
    for (int j = 0; j < 4; ++j) {
      int qv = __float2int_rn(v[4 * i + j] * inv);
      qv = max(-127, min(127, qv));
      pk |= (static_cast<uint32_t>(qv) & 0xFFu) << (8 * j);
    }
    packed[i] = pk;
  }
  if constexpr (PER_LANE == 8) {
    *reinterpret_cast<uint2*>(q_i8 + (size_t)row * D + lane * PER_LANE) = make_uint2(packed[0], packed[1]);
  } else {
    *reinterpret_cast<uint32_t*>(q_i8 + (size_t)row * D + lane * PER_LANE) = packed[0];
  }
  if (lane == 0) q_scale[row] = sc * ROW_NORM * scale_log2e;
}
__device__ __forceinline__ void quantize_q_row(const __nv_bfloat16* __restrict__ q, int8_t* __restrict__ q_i8,
                                               float* __restrict__ q_scale, int row, float scale_log2e) {
  quantize_q_src(q + (size_t)row * D, q_i8, q_scale, row, scale_log2e, nullptr, 0);
}

// Key tiles of sequence `b`'s walk on a pooled launch, which the host admits
// only without a window, a fresh chunk or a carried walk: the mainloop's
// [0, ceil(n_keys / TN)) with n_keys its last row's causal bound. -1 for a
// sequence whose rows span two m-blocks, 0 for one with no rows or keys.
__device__ __forceinline__ int ni8_pool_tiles(const Ni8Init& in, int b) {
  const int s_q = in.cu_q[b + 1] - in.cu_q[b];
  const int seq_len = in.cu_k[b + 1] - in.cu_k[b];
  const int rows_total = s_q * in.gqa;
  if (rows_total > TM) return -1;
  if (rows_total <= 0 || seq_len <= 0) return 0;
  const int n_keys = in.causal ? min(seq_len - s_q + (rows_total - 1) / in.gqa + 1, seq_len) : seq_len;
  return n_keys > 0 ? (n_keys + TN - 1) / TN : 0;
}

// Pooled split-KV. A fixed split count per sequence leaves a batch of unequal
// contexts with its longest walk on as few CTAs as its shortest, so the count
// that suits a uniform batch starves a skewed one and the reverse. Here each
// KV head's full-block sequences (the batch's most query rows: a verify's
// speculating rows) x pool CTAs are one pool, cut to whole waves of the card
// (pool_wave CTAs per head each), and every one of them takes ceil(tiles / c):
// c is the smallest chunk whose takes fit the pool and keep each sequence
// within the partials the full-block sequences alone would reserve. They keep
// their fixed count's own slices instead when those take no more CTAs and no
// more whole waves of the longest CTA on the card's wave. Every input of either choice is a full-block
// sequence's or the launch's, so a ragged verify's one-token rows never move a
// speculating row's slices. The other sequences take the chunk that pool over
// the whole batch would give (or the smallest coarser one that fits what is
// left of the grid), or their fixed slices when those are estimated to finish
// no later beside the full-block CTAs. Every input is on the device (cu_q,
// cu_k), so a captured graph replays the decision for each step's contexts.
// One warp of the vmax pre-pass writes it as one int4 per pool CTA g = slot * pool + split:
// {sequence, partial, first tile, end tile}, sequence -1 for an idle CTA and
// -2 everywhere when a sequence spans two m-blocks (walked unpooled).
__device__ __forceinline__ void ni8_pool_build(const Ni8Init& in) {
  const int lane = threadIdx.x & 31;
  const int B = in.num_seqs;
  constexpr unsigned ALL = 0xffffffffu;
  // One redux.sync each (sm_80+): the map's warp is a latency chain of them.
  auto warp_sum = [&](int v) { return __reduce_add_sync(ALL, v); };
  auto warp_max = [&](int v) { return __reduce_max_sync(ALL, v); };
  // The first 32 sequences' tiles and rows stay in their lanes' registers; a
  // wider batch re-reads the rest per pass.
  const int t0 = lane < B ? ni8_pool_tiles(in, lane) : 0;
  const int r0 = lane < B ? in.cu_q[lane + 1] - in.cu_q[lane] : 0;
  auto tiles = [&](int b) { return b < 32 ? t0 : (b < B ? ni8_pool_tiles(in, b) : 0); };
  auto rows = [&](int b) { return b < 32 ? r0 : (b < B ? in.cu_q[b + 1] - in.cu_q[b] : 0); };
  int n_max = 0, rows_max = 0, split_rows = 0;
  for (int b = lane; b < B; b += 32) {
    const int t = tiles(b);
    split_rows |= t < 0;
    n_max = max(n_max, t);
    rows_max = max(rows_max, rows(b));
  }
  n_max = warp_max(n_max);
  rows_max = warp_max(rows_max);
  // A sequence spanning two m-blocks sends the whole launch to its fixed walk,
  // whatever the others hold (its tiles are -1, so n_max alone would idle it).
  const bool unpooled = __any_sync(ALL, split_rows);
  if (unpooled || n_max == 0) {
    const int fill = unpooled ? -2 : -1;
    for (int i = lane; i < in.pool_items; i += 32) in.pool_map[4 * i] = fill;
    return;
  }
  // Sequence classes: 0 full-block, 1 the rest, 2 every sequence.
  auto in_cls = [&](int r, int cls) { return cls == 2 || (r == rows_max) == (cls == 0); };
  // Per class: live sequences, their tiles, their longest walk, and the CTAs
  // their fixed slices take (ceil(t / ceil(t / pool)) each).
  int live_f = 0, total_f = 0, max_f = 0, fix_f = 0, live_p = 0, total_p = 0, max_p = 0, fix_p = 0;
  for (int b = lane; b < B; b += 32) {
    const int t = tiles(b);
    if (t <= 0) continue;
    const int per = (t + in.pool - 1) / in.pool;
    const int n = (t + per - 1) / per;
    if (rows(b) == rows_max) {
      ++live_f;
      total_f += t;
      max_f = max(max_f, t);
      fix_f += n;
    } else {
      ++live_p;
      total_p += t;
      max_p = max(max_p, t);
      fix_p += n;
    }
  }
  live_f = warp_sum(live_f);
  total_f = warp_sum(total_f);
  max_f = warp_max(max_f);
  fix_f = warp_sum(fix_f);
  live_p = warp_sum(live_p);
  total_p = warp_sum(total_p);
  max_p = warp_max(max_p);
  fix_p = warp_sum(fix_p);
  auto takes = [&](int c, int cls) {
    int n = 0;
    for (int b = lane; b < B; b += 32) {
      const int t = tiles(b);
      n += t > 0 && in_cls(rows(b), cls) ? (t + c - 1) / c : 0;
    }
    return warp_sum(n);
  };
  // The smallest chunk whose takes fit `cap` with none past `arena` partials.
  // takes(c) lies in [total / c, total / c + live): the search starts where
  // the pool is first reachable and ends where it is reached for sure.
  auto chunk = [&](int cls, int live, int total, int longest, int cap, int arena) {
    const int lo = max(1, max((longest + arena - 1) / arena, (total + cap - 1) / cap));
    int hi = max(lo, cap > live ? min(longest, (total + cap - live - 1) / (cap - live)) : longest);
    // A uniform batch's chunk is the floor itself: try it before searching.
    int c = lo;
    if (takes(lo, cls) > cap) {
      c = lo + 1;
      while (c < hi) {
        const int mid = (c + hi) >> 1;
        if (takes(mid, cls) <= cap) hi = mid;
        else c = mid + 1;
      }
    }
    return c;
  };
  int base = 0;
  auto emit = [&](int cls, int c) {
    for (int b0 = 0; b0 < B; b0 += 32) {
      const int b = b0 + lane;
      const int t = tiles(b);
      // c == 0: each sequence's fixed slices, ceil(tiles / pool) tiles each.
      const int cc = c > 0 ? c : max(1, (t + in.pool - 1) / in.pool);
      const int mine = t > 0 && in_cls(rows(b), cls) ? (t + cc - 1) / cc : 0;
      int incl = mine;
#pragma unroll
      for (int o = 1; o < 32; o <<= 1) {
        const int v = __shfl_up_sync(ALL, incl, o);
        if (lane >= o) incl += v;
      }
      for (int k = 0; k < mine; ++k) {
        const int g = base + incl - mine + k;
        *reinterpret_cast<int4*>(in.pool_map + 4 * g) = make_int4(b, k, k * cc, min(k * cc + cc, t));
      }
      base += __shfl_sync(ALL, incl, 31);
    }
  };
  const int W = in.pool_wave;
  // `per` CTAs for each of `live` sequences, cut to whole waves.
  auto wave_cap = [&](int live, int per) {
    int cap = live * per;
    if (cap > W) cap = cap / W * W;
    return max(cap, live);
  };
  int c_full = 0;
  if (live_f > 0) {
    // pool CTAs per full-block sequence, at most its longest walk: the host's
    // key-bound clamp then never reaches the slices.
    const int pk = min(in.pool, max_f);
    const int c = chunk(0, live_f, total_f, max_f, wave_cap(live_f, pk), min(in.num_splits, live_f * pk));
    const int c_fix = (max_f + in.pool - 1) / in.pool, n_pool = takes(c, 0);
    // Fixed where it takes no more CTAs and no more whole waves of its longest CTA.
    const bool fixed = fix_f <= n_pool && (fix_f + W - 1) / W * c_fix <= (n_pool + W - 1) / W * c;
    c_full = fixed ? c_fix : c;
    emit(0, fixed ? 0 : c);
  }
  if (live_p > 0) {
    const int live = live_f + live_p, total = total_f + total_p, longest = max(max_f, max_p);
    int c = chunk(2, live, total, longest, wave_cap(live, in.pool), in.num_splits);
    const int left = in.pool_items - base;
    if (takes(c, 1) > left) c = chunk(1, live_p, total_p, max_p, left, in.num_splits);
    // Finish time of n CTAs of cc tiles on a wave's slots, `base` of which run
    // c_full-tile full-block CTAs first.
    const int busy = min(base, W), free_now = W - busy;
    auto finish = [&](int cc, int n) {
      int k0 = 1, k1 = 1;
      while (free_now * k0 + busy * max(0, (k0 * cc - c_full) / cc) < n) ++k0;
      while (free_now * ((c_full + k1 * cc) / cc) + busy * k1 < n) ++k1;
      return min(k0 * cc, c_full + k1 * cc);
    };
    const bool fixed = finish((max_p + in.pool - 1) / in.pool, fix_p) <= finish(c, takes(c, 1));
    emit(1, fixed ? 0 : c);
  }
  // Pool CTAs past the takes are idle.
  for (int i = base + lane; i < in.pool_items; i += 32) in.pool_map[4 * i] = -1;
}

// ---------------------------------------------------------------------------
// Q quantisation: one warp per (token, head) row of D bf16 -> int8 + scale.
// ---------------------------------------------------------------------------
__global__ void ni8_quantize_q_kernel(const __nv_bfloat16* __restrict__ q, int8_t* __restrict__ q_i8,
                                      float* __restrict__ q_scale, int rows, float scale_log2e,
                                      const Ni8Params ring, const Ni8Init init) {
  constexpr int PER_LANE = D / 32;  // 8 (uint4) or 4 (uint2) bf16 per lane
  constexpr int NW = PER_LANE / 2;
  {
    const long long stride = (long long)gridDim.x * blockDim.x;
    const long long t0 = (long long)blockIdx.x * blockDim.x + threadIdx.x;
    for (long long i = t0; i < init.n_vmax; i += stride) init.vmax[i] = 0.f;
    for (long long i = t0; i < init.n_lse; i += stride) init.lse[i] = -INFINITY;
  }
  const int blk = (int)blockIdx.x;
#if NI8_RING_IDX && !NI8_VMAX_RING_IDX
  // Blocks past the Q rows resolve the ring index (Ni8Params::ring_idx).
  const int q_blocks = (rows + blockDim.x / 32 - 1) / (blockDim.x / 32);
  if (blk >= q_blocks) {
    const int i = (blk - q_blocks) * blockDim.x + threadIdx.x;
    if (i >= ring.num_seqs * ring.ring_w) return;
    const int b = i / ring.ring_w;
    const int seq_len = ring.cu_k[b + 1] - ring.cu_k[b];
    const int t = seq_len - ring.ring_w + i % ring.ring_w;
    long long ri = -1;
    if (t >= 0) {
      const int page = __ldg(ring.block_table + (size_t)b * ring.bt_row_stride + t / ring.page_size);
      ri = ni8_ring_row(ring, t, seq_len, (long long)page * ring.page_size + t % ring.page_size);
    }
    ring.ring_idx[i] = (int)ri;
    return;
  }
#endif
  const int row = blk * (blockDim.x / 32) + threadIdx.x / 32;
  if (row >= rows) {
    tkv_pdl_launch_dependents();
    return;
  }
  tkv_pdl_wait();
  quantize_q_row(q, q_i8, q_scale, row, scale_log2e);
  tkv_pdl_launch_dependents();
}

// ---------------------------------------------------------------------------
// vmax pre-pass: per (sequence, KV head) max V norm over the codec keys a
// query row can see (from ni8_window_lo on); with ubits, over the blocks of
// ubb keys that some query selected (ni8_sparse_mark_kernel) only.
// ---------------------------------------------------------------------------
__global__ void ni8_vmax_kernel(const uint8_t* __restrict__ kv, const int* __restrict__ block_table,
                                const int* __restrict__ cu_k, const int* __restrict__ cu_q,
                                const int* __restrict__ cached_len, int has_fresh, int num_kv_heads,
                                int page_size, int bt_row_stride, long long page_stride, int v_norm_off,
                                int code_stride, int norm_pull,
                                float* __restrict__ vmax, const Ni8Params ring, int wsl,
                                const Ni8Init pool, const uint32_t* __restrict__ ubits, int nbw, int ubb) {
  // A pooled launch's map takes one extra block (the host adds it), hidden
  // behind this latency-bound walk instead of lengthening the Q quantiser.
  if (pool.pool_map != nullptr && blockIdx.x == gridDim.x - 1) {
    if (blockIdx.y == 0 && blockIdx.z == 0 && threadIdx.x < 32) ni8_pool_build(pool);
    return;
  }
  const int b = blockIdx.x;
  const int kvh = blockIdx.y;
  const int seq_len = cu_k[b + 1] - cu_k[b];
  const int n = has_fresh ? min(cached_len[b], seq_len) : seq_len;
  const int* bt = block_table + (size_t)b * bt_row_stride;
  const int win_lo = ni8_window_lo(wsl, seq_len, cu_q[b + 1] - cu_q[b]);
  float m = 0.f;
  // Latency-bound (one dependent page -> norm chain per key, each norm its
  // own DRAM sector): the grid's z slices and the unroll keep several
  // chains per thread in flight. Walking every head per key (one sector
  // for all heads) measured no faster: the chain, not the sectors, binds.
  // The walk starts at the first tile the mainloop reads, so the ring index
  // covers every key a producer looks up; only keys from win_lo on bound the
  // scale, the rest of that tile being masked for every row.
#pragma unroll 4
  for (int t = win_lo / TN * TN + blockIdx.z * blockDim.x + threadIdx.x; t < n; t += gridDim.z * blockDim.x) {
    if (ubits && !((__ldg(ubits + (long long)b * nbw + (t / ubb >> 5)) >> ((t / ubb) & 31)) & 1u)) continue;
    const int page = __ldg(bt + t / page_size);
    const long long slot = (long long)page * page_size + (t % page_size);
    const uint8_t* base = kv + (long long)page * page_stride + (t % page_size) * code_stride;
    float vn = bf16_bits_to_float(__ldg(reinterpret_cast<const uint16_t*>(
        base + v_norm_off - (t % page_size) * norm_pull + kvh * 2)));
#if NI8_RING
    // A ring key's P scale is its ring V scale (see the producer), so the
    // bound must cover it or a u8 P would carry into its neighbour's byte.
    const long long ri = ni8_ring_row(ring, t, seq_len, slot);
    if (ri >= 0)
      vn = __ldg(ring.ring_s + ((long long)ring.ring_entries + ri) * num_kv_heads + kvh) / ring.v_unit;
#if NI8_VMAX_RING_IDX
    // Every codec key a producer looks up is below n, so [seq_len - w, n) is
    // all of the index the mainloop reads.
    if (kvh == 0 && t >= seq_len - ring.ring_w) ring.ring_idx[b * ring.ring_w + t - (seq_len - ring.ring_w)] = (int)ri;
#endif
#endif
    if (t >= win_lo) m = fmaxf(m, vn);
  }
#pragma unroll
  for (int o = 16; o > 0; o >>= 1) m = fmaxf(m, __shfl_xor_sync(0xffffffffu, m, o));
  if ((threadIdx.x & 31) == 0) atomicMax(reinterpret_cast<int*>(vmax + b * num_kv_heads + kvh), __float_as_int(m));
}

#if NI8_SPARSE
// ---------------------------------------------------------------------------
// The block-sparse walk's per-m-block lists (Ni8Params.sp_*), one block per slot.
// ids is (total_q, k) logical block ids per query token, -1 or past the
// sequence's blocks for none, in any order and with repeats allowed; a token
// row of ids is the q row it belongs to. A slot's list is the union of its
// tokens' blocks in ascending order, and each listed block carries the bits of
// the tokens that chose it. The union is a bitmap over the sequence's blocks
// in dynamic shared memory (2 words per 32 blocks: the bits and their prefix
// counts), so the host bounds the blocks a sequence holds.
// ---------------------------------------------------------------------------

// Exclusive prefix popcount of bits[0, nw) into off[0, nw), by the whole block; returns the total.
__device__ int ni8_bits_prefix(const uint32_t* bits, int nw, int* off) {
  __shared__ int s_part[256 / 32 + 1];
  const int per = (nw + blockDim.x - 1) / blockDim.x;
  const int w0 = min((int)threadIdx.x * per, nw), w1 = min(w0 + per, nw);
  int run = 0;
  for (int w = w0; w < w1; ++w) run += __popc(bits[w]);
  int incl = run;
#pragma unroll
  for (int o = 1; o < 32; o <<= 1) {
    const int v = __shfl_up_sync(0xffffffffu, incl, o);
    if ((threadIdx.x & 31) >= o) incl += v;
  }
  if ((threadIdx.x & 31) == 31) s_part[threadIdx.x >> 5] = incl;
  __syncthreads();
  if (threadIdx.x == 0) {
    int acc = 0;
    for (int i = 0; i < (int)(blockDim.x >> 5); ++i) {
      const int v = s_part[i];
      s_part[i] = acc;
      acc += v;
    }
    s_part[blockDim.x >> 5] = acc;
  }
  __syncthreads();
  int at = s_part[threadIdx.x >> 5] + incl - run;
  for (int w = w0; w < w1; ++w) {
    off[w] = at;
    at += __popc(bits[w]);
  }
  const int total = s_part[blockDim.x >> 5];
  __syncthreads();
  return total;
}

// The sequence of q row `row` (absolute, cu_q[0] <= row < cu_q[num_seqs]).
__device__ __forceinline__ int ni8_seq_of_row(const int* cu_q, int num_seqs, int row) {
  int lo = 0, hi = num_seqs;
  while (hi - lo > 1) {
    const int mid = (lo + hi) >> 1;
    if (cu_q[mid] <= row) lo = mid;
    else hi = mid;
  }
  return lo;
}

// Every block some token selected, per sequence: ubits (B, nbw), zeroed by the host. One block
// per SPARSE_MARK_ROWS q rows ORs them in shared memory first, so the global words see one OR
// per block and word instead of one per selection.
constexpr int SPARSE_MARK_ROWS = 8;
__global__ void __launch_bounds__(256) ni8_sparse_mark_kernel(
    const int* __restrict__ ids, int k, long long ids_stride, const int* __restrict__ cu_q,
    const int* __restrict__ cu_k, int num_seqs, int bs, int nbw, uint32_t* __restrict__ ubits) {
  extern __shared__ uint32_t sp_sm[];
  int r0 = cu_q[0] + blockIdx.x * SPARSE_MARK_ROWS;
  const int r_end = min(r0 + SPARSE_MARK_ROWS, cu_q[num_seqs]);
  if (r0 >= r_end) return;
  int b = ni8_seq_of_row(cu_q, num_seqs, r0);
  while (r0 < r_end) {
    const int r1 = min(r_end, cu_q[b + 1]);
    const int nb = (cu_k[b + 1] - cu_k[b] + bs - 1) / bs;
    const int nw = (nb + 31) >> 5;
    for (int w = threadIdx.x; w < nw; w += blockDim.x) sp_sm[w] = 0u;
    __syncthreads();
    for (long long i = threadIdx.x; i < (long long)(r1 - r0) * k; i += blockDim.x) {
      const int id = __ldg(ids + (long long)(r0 + i / k) * ids_stride + i % k);
      if (id >= 0 && id < nb) atomicOr(sp_sm + (id >> 5), 1u << (id & 31));
    }
    __syncthreads();
    for (int w = threadIdx.x; w < nw; w += blockDim.x)
      if (sp_sm[w]) atomicOr(ubits + (long long)b * nbw + w, sp_sm[w]);
    __syncthreads();
    r0 = r1;
    ++b;
  }
}

// Per sequence: the marked blocks ascending (upage, (B, ucap)), their count (ucnt) and each
// word's exclusive prefix count (uoff, (B, nbw)), so a block's place in upage is
// uoff[w] + popc(ubits[w] below it).
__global__ void __launch_bounds__(256) ni8_sparse_scan_kernel(
    const uint32_t* __restrict__ ubits, const int* __restrict__ cu_k, int bs, int nbw, int ucap,
    int* __restrict__ uoff, int* __restrict__ upage, int* __restrict__ ucnt) {
  const int b = blockIdx.x;
  const int nb = (cu_k[b + 1] - cu_k[b] + bs - 1) / bs;
  const int nw = (nb + 31) >> 5;
  const uint32_t* bits = ubits + (long long)b * nbw;
  int* off = uoff + (long long)b * nbw;
  const int total = ni8_bits_prefix(bits, nw, off);
  int* out = upage + (long long)b * ucap;
  for (int w = threadIdx.x; w < nw; w += blockDim.x) {
    uint32_t m = bits[w];
    int e = off[w];
    while (m) {
      const int bit = __ffs(m) - 1;
      m &= m - 1;
      out[e++] = (w << 5) + bit;
    }
  }
  if (threadIdx.x == 0) ucnt[b] = total;
}

__global__ void __launch_bounds__(256) ni8_sparse_tiles_kernel(
    const int* __restrict__ ids, int k, long long ids_stride, const int* __restrict__ cu_q,
    const int* __restrict__ cu_k, int num_seqs, int gqa, int bs, int cap, int mw,
    int* __restrict__ cnt, int* __restrict__ idx, uint32_t* __restrict__ mask,
    const uint32_t* __restrict__ ubits, const int* __restrict__ uoff, int nbw, int* __restrict__ cidx,
    int causal, uint32_t* __restrict__ kmask, uint32_t* __restrict__ tfull, int tfw,
    const int* __restrict__ bt, int bt_row_stride, int page_size, int sp_direct) {
  extern __shared__ uint32_t sp_sm[];
  const int slot = blockIdx.x;
  int lo = 0, hi = num_seqs;  // invariant: slot base(lo) <= slot < base(hi)
  while (hi - lo > 1) {
    const int mid = (lo + hi) >> 1;
    if (ni8_sparse_slot(cu_q, mid, 0, gqa) <= slot) lo = mid;
    else hi = mid;
  }
  const int b = lo;
  const int mb = slot - ni8_sparse_slot(cu_q, b, 0, gqa);
  const int s_q = cu_q[b + 1] - cu_q[b];
  const int rows = s_q * gqa;
  if (mb * TM >= rows) {
    if (threadIdx.x == 0) cnt[slot] = 0;
    return;
  }
  const int t0 = mb * TM / gqa;
  const int t1 = (min(mb * TM + TM, rows) - 1) / gqa + 1;
  const int n_tok = t1 - t0;
  const int nb = (cu_k[b + 1] - cu_k[b] + bs - 1) / bs;
  const int nw = (nb + 31) >> 5;
  uint32_t* bits = sp_sm;
  int* off = reinterpret_cast<int*>(sp_sm + nw);
  for (int w = threadIdx.x; w < nw; w += blockDim.x) bits[w] = 0u;
  __syncthreads();
  const int* row0 = ids + (long long)(cu_q[b] + t0) * ids_stride;
  for (int i = threadIdx.x; i < n_tok * k; i += blockDim.x) {
    const int id = __ldg(row0 + (long long)(i / k) * ids_stride + i % k);
    if (id >= 0 && id < nb) atomicOr(bits + (id >> 5), 1u << (id & 31));
  }
  __syncthreads();
  const int total = ni8_bits_prefix(bits, nw, off);
  int* const out_idx = idx + (long long)slot * cap;
  int* const out_cidx = cidx ? cidx + (long long)slot * cap : nullptr;
  const uint32_t* const ub = ubits ? ubits + (long long)b * nbw : nullptr;
  const int* const uo = uoff ? uoff + (long long)b * nbw : nullptr;
  uint32_t* const out_mask = mask + (long long)slot * cap * mw;
  for (int w = threadIdx.x; w < nw; w += blockDim.x) {
    uint32_t m = bits[w];
    int e = off[w];
    const uint32_t uw = out_cidx ? __ldg(ub + w) : 0u;
    const int u0 = out_cidx ? __ldg(uo + w) : 0;
    while (m) {
      const int bit = __ffs(m) - 1;
      m &= m - 1;
      if (out_cidx) out_cidx[e] = u0 + __popc(uw & ((1u << bit) - 1u));
      out_idx[e++] = (w << 5) + bit;
    }
  }
  for (int i = threadIdx.x; i < total * mw; i += blockDim.x) out_mask[i] = 0u;
  // Counted in keys that exist: a final block chosen by a row may run past the sequence, and the
  // slots behind its end hold whatever the page held before. The mainloop clamps to this count.
  const int seq_len = cu_k[b + 1] - cu_k[b];
  const bool last = nb > 0 && ((bits[(nb - 1) >> 5] >> ((nb - 1) & 31)) & 1u);
  if (threadIdx.x == 0) cnt[slot] = total * bs - (last ? nb * bs - seq_len : 0);
  __syncthreads();
  for (int i = threadIdx.x; i < n_tok * k; i += blockDim.x) {
    const int id = __ldg(row0 + (long long)(i / k) * ids_stride + i % k);
    if (id < 0 || id >= nb) continue;
    const int e = off[id >> 5] + __popc(bits[id >> 5] & ((1u << (id & 31)) - 1u));
    const int tok = i / k;
    atomicOr(out_mask + (long long)e * mw + (tok >> 5), 1u << (tok & 31));
  }
  __syncthreads();
  // Per walked key: the tokens that see it -- chose its block, the key exists, and (causal) it
  // is at or before the token's own position, seq_len - s_q + token.
  const int base = seq_len - s_q + t0;
  uint32_t* const out_k = kmask + (long long)slot * cap * bs * mw;
  for (int i = threadIdx.x; i < total * bs * mw; i += blockDim.x) {
    const int w = i % mw, kk = (i / mw) % bs, e = i / (mw * bs);
    const int key = out_idx[e] * bs + kk;
    uint32_t m = key < seq_len ? out_mask[(long long)e * mw + w] : 0u;
    const int lo = causal ? key - base - 32 * w : 0;  // first visible token, relative to the word
    const int hi = n_tok - 32 * w;                    // tokens past the tile's last
    if (lo > 0) m = lo >= 32 ? 0u : m & (0xffffffffu << lo);
    if (hi < 32) m = hi <= 0 ? 0u : m & (0xffffffffu >> (32 - hi));
    out_k[i] = m;
  }
  uint32_t* const out_t = tfull + (long long)slot * tfw;
  const int walked = total * bs;
  for (int w = threadIdx.x; w < tfw; w += blockDim.x) out_t[w] = 0u;
  __syncthreads();
  if (sp_direct) {
    // Pre-resolve each selected logical block to its physical (page, slot_offset)
    // once here so ni8_prefill_kernel skips the dependent block_table chase on
    // every key and KV head.
    const int ps_shift = __ffs(page_size) - 1;
    const int ps_mask = page_size - 1;
    const int* const btb = bt + (long long)b * bt_row_stride;
    for (int e = threadIdx.x; e < total; e += blockDim.x) {
      const int raw = out_idx[e] * bs;
      const int page = __ldg(btb + (raw >> ps_shift));
      out_idx[e] = (page << ps_shift) | (raw & ps_mask);
    }
  }
  if (mw == 1) {
    // One warp per walk tile: the tile is whole when all its keys' words are every token's.
    const uint32_t all = n_tok >= 32 ? 0xffffffffu : (1u << n_tok) - 1u;
    const int lane = threadIdx.x & 31;
    for (int t = threadIdx.x >> 5; t < walked / TN && t < 32 * tfw; t += blockDim.x >> 5) {
      bool whole = true;
      for (int kk = lane; kk < TN; kk += 32) whole &= out_k[t * TN + kk] == all;
      if (__all_sync(0xffffffffu, whole) && lane == 0) atomicOr(out_t + (t >> 5), 1u << (t & 31));
    }
  }
}
#endif  // NI8_SPARSE

#if NI8_PREDEC
// Packed code words of one 32-element group, as the mainloop's producer loads them.
template <int BW>
__device__ __forceinline__ void ld_group_words(const uint8_t* src, uint32_t* w) {
  if constexpr (BW == 4) {
    const uint4 r = __ldg(reinterpret_cast<const uint4*>(src));
    w[0] = r.x; w[1] = r.y; w[2] = r.z; w[3] = r.w;
  } else if constexpr (BW == 8) {
    const uint4 r0 = __ldg(reinterpret_cast<const uint4*>(src));
    const uint4 r1 = __ldg(reinterpret_cast<const uint4*>(src + 16));
    w[0] = r0.x; w[1] = r0.y; w[2] = r0.z; w[3] = r0.w;
    w[4] = r1.x; w[5] = r1.y; w[6] = r1.z; w[7] = r1.w;
  } else if constexpr (BW == 2) {
    const uint2 r = __ldg(reinterpret_cast<const uint2*>(src));
    w[0] = r.x; w[1] = r.y;
  } else {
#pragma unroll
    for (int i = 0; i < BW; ++i) w[i] = __ldg(reinterpret_cast<const uint32_t*>(src) + i);
  }
}

template <int BW, bool PAIR, int DEC>
__device__ __forceinline__ void predecode_group(const uint32_t* w, const uint8_t* lut, const uint32_t* tab,
                                                int8_t* dst, bool swap) {
  uint32_t o[8];
  if constexpr (DEC != 0) {
    decode32_prmt<(BW <= 4 ? BW : 4), DEC == 2>(w, tab, o);
  } else {
    decode32<BW, PAIR, 1>(w, lut, o);  // one copy: entry i at element i, the table the mainloop replicates
  }
  // swap: write the group's two 16-byte chunks in each other's slot (s8_chunk).
  *reinterpret_cast<uint4*>(dst + (swap ? 16 : 0)) = make_uint4(o[0], o[1], o[2], o[3]);
  *reinterpret_cast<uint4*>(dst + (swap ? 0 : 16)) = make_uint4(o[4], o[5], o[6], o[7]);
}

// One 32-element group of a row (fp32) as per-row symmetric s8, in the same
// byte order and chunk placement predecode_group writes a decoded codec group
// in. The row's |max| is reduced over the GROUPS threads that hold it, which
// are GROUPS consecutive lanes of one warp taking the same key, so the
// shuffle mask is theirs alone. Returns the row's |max|.
__device__ __forceinline__ float store_group_s8_rowmax(const float (&v)[GROUP], int8_t* dst, bool swap) {
  float amax = 0.f;
#pragma unroll
  for (int i = 0; i < GROUP; ++i) amax = fmaxf(amax, fabsf(v[i]));
  const int lane = threadIdx.x & 31;
  const unsigned mask = ((GROUPS == 32 ? 0u : (1u << GROUPS)) - 1u) << (lane & ~(GROUPS - 1));
#pragma unroll
  for (int o = GROUPS / 2; o > 0; o >>= 1) amax = fmaxf(amax, __shfl_xor_sync(mask, amax, o));
  const float inv = amax > 0.f ? 127.f / amax : 0.f;
  uint32_t o[8];
#pragma unroll
  for (int w = 0; w < 8; ++w) {
    uint32_t pk = 0;
#pragma unroll
    for (int j = 0; j < 4; ++j) {
      const int c = max(-127, min(127, __float2int_rn(v[4 * w + j] * inv)));
      pk |= (static_cast<uint32_t>(c) & 0xFFu) << (8 * j);
    }
    o[w] = pk;
  }
  *reinterpret_cast<uint4*>(dst + (swap ? 16 : 0)) = make_uint4(o[0], o[1], o[2], o[3]);
  *reinterpret_cast<uint4*>(dst + (swap ? 0 : 16)) = make_uint4(o[4], o[5], o[6], o[7]);
  return amax;
}

// One 32-element group of a fresh bf16 row as per-token symmetric s8.
__device__ __forceinline__ float quantize_group_s8(const __nv_bfloat16* src, int8_t* dst, bool swap) {
  float v[GROUP];
#pragma unroll
  for (int i = 0; i < GROUP / 8; ++i) {
    const uint4 r = __ldg(reinterpret_cast<const uint4*>(src) + i);
    const uint32_t w[4] = {r.x, r.y, r.z, r.w};
#pragma unroll
    for (int j = 0; j < 4; ++j) {
      v[8 * i + 2 * j] = bf16_bits_to_float(w[j] & 0xFFFFu);
      v[8 * i + 2 * j + 1] = bf16_bits_to_float(w[j] >> 16);
    }
  }
  return store_group_s8_rowmax(v, dst, swap);
}

// One 32-element group of a row-requantized side (RQ_K / RQ_V): the codes'
// cells as fp32 through the cell table, then s8 at the row's |max|. Returns
// the row's |max| in table units.
template <int BW>
__device__ __forceinline__ float requant_group(const uint32_t* w, const float* cells, int8_t* dst, bool swap) {
  float v[GROUP];
#pragma unroll
  for (int i = 0; i < GROUP; ++i) v[i] = __ldg(cells + code_at<BW>(w, i));
  return store_group_s8_rowmax(v, dst, swap);
}

#if !NI8_FRESH
// Decode every codec key of (sequence, KV head) once into the NI8_PREDEC
// scratch. K rows are in logical column order; V rows hold logical chunk
// s8_chunk(c) at chunk c, the order the V consumer reads (s8_chunk swaps the
// two chunks of group p when p >= 4). The mainloop's cp.async copies chunk c
// to slot c ^ (key & 7) on both sides, so the ring ends up exactly as the
// in-loop producer writes it. The V-norm max the mainloop's P scale reads is
// reduced here too, so a pre-decoded launch has no separate vmax pass.
__global__ void __launch_bounds__(256) ni8_predecode_kernel(const Ni8Params p) {
  constexpr int KPB = 256 / GROUPS;  // keys per block pass
  const int b = blockIdx.x;
  const int kvh = blockIdx.y;
  const int seq_len = p.cu_k[b + 1] - p.cu_k[b];
  // Keys [kv_lo, hi) of this piece land at scratch rows [0, hi - kv_lo).
  const int kv_lo = p.kv_lo;
  const int hi = min(p.kv_hi > 0 ? p.kv_hi : seq_len, kv_lo + p.pd_keys);
  // A block-sparse call decodes its selected blocks (sp_upage), packed in ascending order.
  const int n_codec = SPARSE ? min(__ldg(p.sp_ucnt + b) * p.sp_bs, p.pd_keys)
                             : min(p.has_fresh ? min(p.cached_len[b], seq_len) : seq_len, hi);
  // pd_fresh: the hybrid chunk's keys follow the codec keys in the scratch.
  const int n = p.pd_fresh ? min(seq_len, hi) : n_codec;
  const int fresh_off = p.pd_fresh ? p.fresh_off[b] : 0;
  // A sliding layer decodes from the window, not the piece's start. The walk
  // starts on a whole pass (and V slab) at or below the first tile the
  // mainloop reads; keys of it below win_lo are masked for every row and get
  // zero rows, so neither their bytes nor their norms reach the output.
  const int win_lo = ni8_window_lo(p.wsl, seq_len, p.cu_q[b + 1] - p.cu_q[b]);
  constexpr int PD_ALIGN = TN > KPB ? TN : KPB;
  const int pd_lo = kv_lo + max(win_lo - kv_lo, 0) / PD_ALIGN * PD_ALIGN;
  const int* bt = p.block_table + (size_t)b * p.bt_row_stride;
  const int part = threadIdx.x % GROUPS;
  uint32_t ktab[8], vtab[8];
#pragma unroll
  for (int i = 0; i < 8; ++i) {
    ktab[i] = PRMT_K ? __ldg(p.k_tab + i) : 0u;
    vtab[i] = PRMT_V ? __ldg(p.v_tab + i) : 0u;
  }
  float m = 0.f;
#if NI8_VT
  // The V rows of one 32-key pass, staged in logical dim order, then written
  // to the scratch transposed into the slab layout (see NI8_VT).
  __shared__ __align__(16) uint8_t vstage[KPB][D + 16];
  // Pad to whole TN-key tiles inside pd_vpad so every tile (including the last
  // partial tile) is a complete contiguous slab for linear cp.async / TMA bulk.
  const int n_loop = min(kv_lo + ((max(n - kv_lo, 0) + TN - 1) / TN) * TN, kv_lo + p.pd_vpad);
#else
  const int n_loop = n;
#endif
  for (int t0 = pd_lo + blockIdx.z * KPB; t0 < n_loop; t0 += gridDim.z * KPB) {
    const int t = t0 + threadIdx.x / GROUPS;
    const long long pd_row = NI8_VT ? ((long long)b * p.num_kv_heads + kvh) * p.pd_vpad + (t - kv_lo)
                           : SPARSE ? ((long long)b * p.num_kv_heads + kvh) * p.pd_keys + (t - kv_lo)
                                    : ((long long)b * p.pd_keys + (t - kv_lo)) * p.num_kv_heads + kvh;
    const int k_sw = NI8_VT ? ((t - kv_lo) & 7) : 0;
    const bool k_swap = NI8_VT ? ((k_sw & 1) != 0) : false;
    auto kdst = [&](long long row) -> int8_t* {
      return const_cast<int8_t*>(p.pd_k) + row * D + (part ^ (k_sw >> 1)) * GROUP;
    };
    auto vdst = [&](long long row) -> int8_t* {
#if NI8_VT
      return reinterpret_cast<int8_t*>(&vstage[threadIdx.x / GROUPS][part * GROUP]);
#else
      return const_cast<int8_t*>(p.pd_v) + row * D + part * GROUP;
#endif
    };
    auto vswap = [](bool sw) { return NI8_VT ? false : sw; };
    auto one_key = [&]() {
      const long long row = pd_row;
      if (t < win_lo) {
        int8_t* dk = kdst(row);
        int8_t* dv = vdst(row);
        *reinterpret_cast<uint4*>(dk) = make_uint4(0u, 0u, 0u, 0u);
        *reinterpret_cast<uint4*>(dk + 16) = make_uint4(0u, 0u, 0u, 0u);
        *reinterpret_cast<uint4*>(dv) = make_uint4(0u, 0u, 0u, 0u);
        *reinterpret_cast<uint4*>(dv + 16) = make_uint4(0u, 0u, 0u, 0u);
        if (part == 0) {
          const_cast<float*>(p.pd_kn)[row] = 0.f;
          const_cast<float*>(p.pd_vn)[row] = 0.f;
          if (NI8_VFOLD) const_cast<float*>(p.pd_iv)[row] = 0.f;
        }
        return;
      }
      if (t >= n_codec) {
        // A fresh key: its bf16 rotated row, per-token s8. K = code * (amax/127)
        // is what the codec tile's score reads through pd_kn (the codec's
        // norm * k_unit); V = code * pd_vn * v_unit, so pd_vn carries
        // amax / (127 * v_unit) and joins the V-norm max the P scale reads.
        const int frow = max(min(t + fresh_off, p.total_fresh - 1), 0);
        const size_t src = ((size_t)frow * p.num_kv_heads + kvh) * D + part * GROUP;
        const float ka = quantize_group_s8(p.fresh_k + src, kdst(row), k_swap);
        const float va = quantize_group_s8(p.fresh_v + src, vdst(row), vswap(s8_chunk(2 * part) & 1));
        if (part == 0) {
          const float vn = va * (1.f / 127.f) / p.v_unit;
          const_cast<float*>(p.pd_kn)[row] = ka * (1.f / 127.f);
          if (NI8_VFOLD) {
            const float vns = fmaxf(vn, 1e-18f);
            const_cast<float*>(p.pd_vn)[row] = log2f(vns);
            const_cast<float*>(p.pd_iv)[row] = 1.f / vns;
          } else {
            const_cast<float*>(p.pd_vn)[row] = vn;
          }
          m = fmaxf(m, vn);
        }
        return;
      }
      // A selected block may run past the sequence's last key; those keys are masked.
      const int lt = SPARSE ? min(__ldg(p.sp_upage + (long long)b * p.sp_ucap + t / p.sp_bs) * p.sp_bs + t % p.sp_bs,
                                  seq_len - 1)
                            : t;
      const int page = __ldg(bt + lt / p.page_size);
      const long long slot = (long long)page * p.page_size + (lt % p.page_size);
      const uint8_t* base =
          p.kv + (long long)page * p.page_stride + (lt % p.page_size) * p.code_stride;
      const int nrel = -(lt % p.page_size) * p.norm_pull;
  #if NI8_RING
      // A ring key: its ring row's bytes and scales in the decoded row's place,
      // the chunk placement the codec decode below would have written.
      const long long ri = ni8_ring_row(p, t, seq_len, slot);
      if (ri >= 0) {
        const long long rk = ri * p.num_kv_heads + kvh;
        const long long rv = ((long long)p.ring_entries + ri) * p.num_kv_heads + kvh;
        const uint4* kq = reinterpret_cast<const uint4*>(p.ring_q + rk * D + part * GROUP);
        const uint4* vq = reinterpret_cast<const uint4*>(p.ring_q + rv * D + part * GROUP);
        int8_t* dk = kdst(row);
        int8_t* dv = vdst(row);
        const bool vsw = vswap(s8_chunk(2 * part) & 1);
        *reinterpret_cast<uint4*>(dk + (k_swap ? 16 : 0)) = __ldg(kq);
        *reinterpret_cast<uint4*>(dk + (k_swap ? 0 : 16)) = __ldg(kq + 1);
        *reinterpret_cast<uint4*>(dv + (vsw ? 16 : 0)) = __ldg(vq);
        *reinterpret_cast<uint4*>(dv + (vsw ? 0 : 16)) = __ldg(vq + 1);
        if (part == 0) {
          const float vn = __ldg(p.ring_s + rv) / p.v_unit;
          const_cast<float*>(p.pd_kn)[row] = __ldg(p.ring_s + rk);
          if (NI8_VFOLD) {
            const float vns = fmaxf(vn, 1e-18f);
            const_cast<float*>(p.pd_vn)[row] = log2f(vns);
            const_cast<float*>(p.pd_iv)[row] = 1.f / vns;
          } else {
            const_cast<float*>(p.pd_vn)[row] = vn;
          }
          m = fmaxf(m, vn);
        }
        return;
      }
  #endif
      uint32_t wk[BWK], wv[BWV];
      ld_group_words<BWK>(base + p.k_packed_off + kvh * PACKED_ROW_K + part * 4 * BWK, wk);
      ld_group_words<BWV>(base + p.v_packed_off + kvh * PACKED_ROW_V + part * 4 * BWV, wv);
      // A requantized side's row is code * (row |max| / 127) in LUT units, so
      // that factor rides in its scale; a LUT side's is 1. requant_group lays
      // its group down in predecode_group's chunk placement.
      float krs = 1.f, vrs = 1.f;
      if constexpr (RQ_K) {
        krs = requant_group<BWK>(wk, reinterpret_cast<const float*>(p.k_tab), kdst(row), k_swap) *
              (1.f / 127.f);
      } else {
        predecode_group<BWK, PAIR_K, DEC_K>(wk, p.k_lut, ktab, kdst(row), k_swap);
      }
      if constexpr (RQ_V) {
        vrs = requant_group<BWV>(wv, reinterpret_cast<const float*>(p.v_tab), vdst(row),
                                 vswap(s8_chunk(2 * part) & 1)) *
              (1.f / 127.f);
      } else {
        predecode_group<BWV, PAIR_V, DEC_V>(wv, p.v_lut, vtab, vdst(row), vswap(s8_chunk(2 * part) & 1));
      }
      if (part == 0) {
        const float kn = bf16_bits_to_float(__ldg(reinterpret_cast<const uint16_t*>(base + p.k_norm_off + nrel + kvh * 2)));
        const float vn = bf16_bits_to_float(__ldg(reinterpret_cast<const uint16_t*>(base + p.v_norm_off + nrel + kvh * 2))) * vrs;
        const_cast<float*>(p.pd_kn)[row] = kn * p.k_unit * krs;
        if (NI8_VFOLD) {
          const float vns = fmaxf(vn, 1e-18f);
          const_cast<float*>(p.pd_vn)[row] = log2f(vns);
          const_cast<float*>(p.pd_iv)[row] = 1.f / vns;
        } else {
          const_cast<float*>(p.pd_vn)[row] = vn;
        }
        m = fmaxf(m, vn);
      }

    };
    if (t < n) {
      one_key();
    } else if (NI8_VT) {
      int8_t* dk = kdst(pd_row);
      *reinterpret_cast<uint4*>(dk) = make_uint4(0u, 0u, 0u, 0u);
      *reinterpret_cast<uint4*>(dk + 16) = make_uint4(0u, 0u, 0u, 0u);
      *reinterpret_cast<uint4*>(vdst(0)) = make_uint4(0u, 0u, 0u, 0u);  // past the walk: P is 0 there
      *reinterpret_cast<uint4*>(vdst(0) + 16) = make_uint4(0u, 0u, 0u, 0u);
      if (part == 0) {
        const_cast<float*>(p.pd_kn)[pd_row] = 0.f;
        const_cast<float*>(p.pd_vn)[pd_row] = 0.f;
        if (NI8_VFOLD) const_cast<float*>(p.pd_iv)[pd_row] = 0.f;
      }
    }
#if NI8_VT
    __syncthreads();
    static_assert(KPB % 32 == 0, "a pre-decode pass is whole 32-key slabs");
    int8_t* const slab0 = const_cast<int8_t*>(p.pd_v) +
                          (((long long)b * p.num_kv_heads + kvh) * p.pd_vpad + (t0 - kv_lo)) * D;
    for (int idx = threadIdx.x; idx < (KPB / 32) * 2 * D; idx += blockDim.x) {
      const int sl = idx / (2 * D), row = idx % (2 * D);
      int8_t* const slab = slab0 + sl * 32 * D;
      const int dim = vt_row_dim(row);
      const int h16 = sl * 32 + ((row >> 3) & 1) * 16;
      uint32_t w[4];
#pragma unroll
      for (int q = 0; q < 4; ++q) {
        uint32_t x = 0;
#pragma unroll
        for (int i = 0; i < 4; ++i) x |= (uint32_t)vstage[h16 + vt_slot_key(4 * q + i)][dim] << (8 * i);
        w[q] = x;
      }
      *reinterpret_cast<uint4*>(slab + row * 16) = make_uint4(w[0], w[1], w[2], w[3]);
    }
    __syncthreads();
#endif
  }
  // A folded row now has a unit reference. Only the separate pair
  // implementation and walks scaling P still read this reduction.
  if ((!NI8_VFOLD || NI8_PAIR) && p.vmax != nullptr) {
#pragma unroll
    for (int o = 16; o > 0; o >>= 1) m = fmaxf(m, __shfl_xor_sync(0xffffffffu, m, o));
    if ((threadIdx.x & 31) == 0)
      atomicMax(reinterpret_cast<int*>(const_cast<float*>(p.vmax) + b * p.num_kv_heads + kvh), __float_as_int(m));
  }
#if NI8_RELBIAS == 3
  if (p.rel_pt != nullptr && b == 0 && kvh == 0) {
    const int kp = threadIdx.x & 7;
    const int r0_d = threadIdx.x >> 3;
    const float* const t0 = p.rel_p + (size_t)(2 * kp) * p.rel_e;
    const float* const t1 = t0 + p.rel_e;
    uint32_t* const dst = const_cast<uint32_t*>(p.rel_pt);
    for (int d = (int)blockIdx.z * 32 + r0_d; d < p.rel_e; d += (int)gridDim.z * 32) {
      dst[(size_t)d * 8 + kp] = pack_f16x2(__ldg(t0 + d), __ldg(t1 + d));
    }
  }
#endif
}
#else   // NI8_FRESH
// 32 bf16 of a fresh row as fp32.
__device__ __forceinline__ void load_group_f32(const __nv_bfloat16* src, float (&v)[GROUP]) {
#pragma unroll
  for (int i = 0; i < GROUP / 8; ++i) {
    const uint4 r = __ldg(reinterpret_cast<const uint4*>(src) + i);
    const uint32_t w[4] = {r.x, r.y, r.z, r.w};
#pragma unroll
    for (int j = 0; j < 4; ++j) {
      v[8 * i + 2 * j] = bf16_bits_to_float(w[j] & 0xFFFFu);
      v[8 * i + 2 * j + 1] = bf16_bits_to_float(w[j] >> 16);
    }
  }
}

// One transformed 32-element group on the TKV codec: each element of the
// row's unit vector takes the Lloyd cell its boundaries put it in (bnd: 255
// sorted boundaries, the unused tail +inf; half = cells / 2, so a width's
// search takes its own log2(cells) steps), and the cell's s8 code (tab), in the byte order and chunk
// placement predecode_group writes a decoded codec group in. Returns the
// row's least-squares scale, decoded = scale * code: the codec's per-token
// norm, fitted to the codes the row actually took (exact for any table scale).
// The row's sums are reduced over the GROUPS lanes that hold it (mask).
__device__ __forceinline__ float codec_group_s8(const float (&v)[GROUP], const float* bnd, const int8_t* tab,
                                                int half, int8_t* dst, bool swap, unsigned mask) {
  float n2 = 0.f;
#pragma unroll
  for (int i = 0; i < GROUP; ++i) n2 = fmaf(v[i], v[i], n2);
#pragma unroll
  for (int o = GROUPS / 2; o > 0; o >>= 1) n2 += __shfl_xor_sync(mask, n2, o);
  const float inv = n2 > 0.f ? rsqrtf(n2) : 0.f;
  float rc = 0.f, cc = 0.f;
  uint32_t o[8];
#pragma unroll
  for (int w = 0; w < 8; ++w) {
    uint32_t pk = 0;
#pragma unroll
    for (int j = 0; j < 4; ++j) {
      const float u = v[4 * w + j] * inv;
      int idx = 0;
#pragma unroll
      for (int st = 128; st > 0; st >>= 1)
        if (st <= half) idx += (u > bnd[idx + st - 1]) ? st : 0;  // half is block-uniform
      const int c = tab[idx];
      rc = fmaf(v[4 * w + j], (float)c, rc);
      cc = fmaf((float)c, (float)c, cc);
      pk |= (static_cast<uint32_t>(c) & 0xFFu) << (8 * j);
    }
    o[w] = pk;
  }
#pragma unroll
  for (int off = GROUPS / 2; off > 0; off >>= 1) {
    rc += __shfl_xor_sync(mask, rc, off);
    cc += __shfl_xor_sync(mask, cc, off);
  }
  *reinterpret_cast<uint4*>(dst + (swap ? 16 : 0)) = make_uint4(o[0], o[1], o[2], o[3]);
  *reinterpret_cast<uint4*>(dst + (swap ? 0 : 16)) = make_uint4(o[4], o[5], o[6], o[7]);
  return cc > 0.f ? fmaxf(rc / cc, 0.f) : 0.f;
}

// The fresh-quantized pass (see NI8_FRESH): every key of (sequence, KV head)
// smoothed (K), rotated and quantised into the scratch rows the pre-decoded
// mainloop reads, and the V-scale max its P scale reads. Grid (B, Hkv, z).
__global__ void __launch_bounds__(256) ni8_predecode_kernel(const Ni8Params p) {
  constexpr int KPB = 256 / GROUPS;  // keys per block pass, and the smoothing sample size
  constexpr int NWARP = 256 / 32;
  constexpr float ROW_NORM = 1.f / (D == 128 ? 11.313708498984761f : 16.f);  // 1/sqrt(D): H normalised
  __shared__ float s_part[NWARP][D];
  __shared__ float s_mean[D];
  // The codec of each side (fresh build: k_tab / v_tab carry the boundaries,
  // k_lut / v_lut the cells' s8 codes; see turbo_attn_int8_fresh.codec_tables).
  __shared__ float s_kb[256], s_vb[256];
  __shared__ int8_t s_kc[256], s_vc[256];
  if ((int)blockIdx.x >= p.num_seqs) {
    // Blocks past the sequences are the Q quantiser, one warp per (token,
    // head) row: the same launch, so a call is this pass and the mainloop.
    const int qb = ((blockIdx.x - p.num_seqs) * gridDim.y + blockIdx.y) * gridDim.z + blockIdx.z;
    const int row = qb * NWARP + (int)(threadIdx.x >> 5);
    if (row < p.q_rows_total) {
      const int tok = row / p.num_q_heads, head = row % p.num_q_heads;
      quantize_q_src(reinterpret_cast<const __nv_bfloat16*>(p.q_bf16) + (size_t)tok * p.q_tok + (size_t)head * D,
                     const_cast<int8_t*>(p.q_i8), const_cast<float*>(p.q_scale), row, p.scale_log2e, &p, tok);
    }
    return;
  }
  for (int i = threadIdx.x; i < 256; i += blockDim.x) {
    s_kb[i] = i < 255 ? __uint_as_float(p.k_tab[i]) : INFINITY;
    s_vb[i] = i < 255 ? __uint_as_float(p.v_tab[i]) : INFINITY;
    s_kc[i] = static_cast<int8_t>(p.k_lut[i]);
    s_vc[i] = static_cast<int8_t>(p.v_lut[i]);
  }
  // Each side's cell count from its finite boundaries (2^bits - 1 of them).
  const int nk = __syncthreads_count(threadIdx.x < 255 && __uint_as_float(p.k_tab[threadIdx.x]) < INFINITY);
  const int nv = __syncthreads_count(threadIdx.x < 255 && __uint_as_float(p.v_tab[threadIdx.x]) < INFINITY);
  const int half_k = (nk + 1) >> 1, half_v = (nv + 1) >> 1;
  // An 8-bit side (255 finite boundaries) is encoded at its row |max| instead:
  // the 8-bit table's s8 codes collapse (turbo_attn_int8_fresh.codec_tables), the
  // same reason the cached pre-decode re-quantizes RQ sides.
  const bool k_s8 = nk == 255, v_s8 = nv == 255;
  const int b = blockIdx.x;
  const int kvh = blockIdx.y;
  const int k0 = p.cu_k[b];
  const int seq_len = p.cu_k[b + 1] - k0;
  const int part = threadIdx.x % GROUPS;
  const int slot = threadIdx.x / GROUPS;
  const int lane = threadIdx.x & 31;
  const int warp = threadIdx.x >> 5;
  const unsigned gmask = ((GROUPS == 32 ? 0u : (1u << GROUPS)) - 1u) << (lane & ~(GROUPS - 1));
  // The smoothing vector: the mean of min(seq_len, KPB) keys at evenly spaced
  // positions, summed in one fixed order, so every z block of this (b, kvh)
  // holds the same m bit for bit.
  const int n_s = min(seq_len, KPB);
  float v[GROUP];
  if (slot < n_s) {
    const int t = (int)(((long long)slot * seq_len) / n_s);
    load_group_f32(p.fresh_k + (size_t)(k0 + t) * p.kv_tok + (size_t)kvh * D + part * GROUP, v);
    fresh_qk_prologue<GROUP, GROUPS>(v, p.norm_k, p, part * GROUP, k0 + t, gmask);
  } else {
#pragma unroll
    for (int i = 0; i < GROUP; ++i) v[i] = 0.f;
  }
#pragma unroll
  for (int o = GROUPS; o < 32; o <<= 1) {
#pragma unroll
    for (int i = 0; i < GROUP; ++i) v[i] += __shfl_xor_sync(0xffffffffu, v[i], o);
  }
  if (lane < GROUPS) {
#pragma unroll
    for (int i = 0; i < GROUP; ++i) s_part[warp][part * GROUP + i] = v[i];
  }
  __syncthreads();
  if (threadIdx.x < D) {
    float s = 0.f;
#pragma unroll
    for (int w = 0; w < NWARP; ++w) s += s_part[w][threadIdx.x];
    // A fresh build reads no codec unit; k_unit carries the smoothing switch
    // (turbo_attn_int8_fresh: 1 smooths K, 0 encodes it as it is).
    s_mean[threadIdx.x] = (n_s > 0 && p.k_unit != 0.f) ? s / (float)n_s : 0.f;
  }
  __syncthreads();
  float mk[GROUP];
#pragma unroll
  for (int i = 0; i < GROUP; ++i) mk[i] = s_mean[part * GROUP + i];
  const bool vswap = s8_chunk(2 * part) & 1;
  float m = 0.f;
  for (int t = blockIdx.z * KPB + slot; t < seq_len; t += gridDim.z * KPB) {
    const long long row = (long long)(k0 + t) * p.num_kv_heads + kvh;
    const size_t src = (size_t)(k0 + t) * p.kv_tok + (size_t)kvh * D + part * GROUP;
    load_group_f32(p.fresh_k + src, v);
    fresh_qk_prologue<GROUP, GROUPS>(v, p.norm_k, p, part * GROUP, k0 + t, gmask);
#pragma unroll
    for (int i = 0; i < GROUP; ++i) v[i] -= mk[i];
    fwht_regs<GROUP>(v);
    fwht_lanes<GROUP, GROUPS>(v, gmask);
    // Smoothed and rotated as for the codec; at 8 bits the last step is s8 at the
    // row's |max| (store_group_s8_rowmax, the cached RQ sides' encoder), below 8 the table.
    int8_t* const kdst = const_cast<int8_t*>(p.pd_k) + row * D + part * GROUP;
    const float ka = k_s8 ? store_group_s8_rowmax(v, kdst, false) * (1.f / 127.f)
                          : codec_group_s8(v, s_kb, s_kc, half_k, kdst, false, gmask);
    load_group_f32(p.fresh_v + src, v);
    fwht_regs<GROUP>(v);
    fwht_lanes<GROUP, GROUPS>(v, gmask);
    int8_t* const vdst = const_cast<int8_t*>(p.pd_v) + row * D + part * GROUP;
    const float va = v_s8 ? store_group_s8_rowmax(v, vdst, vswap) * (1.f / 127.f)
                          : codec_group_s8(v, s_vb, s_vc, half_v, vdst, vswap, gmask);
    if (part == 0) {
      // K = code * pd_kn; V = code * vn with vn carried as log2 (pd_vn) and
      // reciprocal (pd_iv) for the mainloop's score fold. A zero row keeps a
      // floor so its key still takes its softmax mass in the row sum.
      const float vn = fmaxf(va * ROW_NORM, 1e-18f);
      const_cast<float*>(p.pd_kn)[row] = ka * ROW_NORM;
      const_cast<float*>(p.pd_vn)[row] = log2f(vn);
      const_cast<float*>(p.pd_iv)[row] = 1.f / vn;
      m = fmaxf(m, vn);
    }
  }
  // This slice's V-scale max, one plain store per block: no atomics and no
  // zeroed buffer, so nothing else has to run before this launch.
#pragma unroll
  for (int o = 16; o > 0; o >>= 1) m = fmaxf(m, __shfl_xor_sync(0xffffffffu, m, o));
  __syncthreads();  // s_part is free again
  if (lane == 0) s_part[warp][0] = m;
  __syncthreads();
  if (threadIdx.x == 0) {
#pragma unroll
    for (int w = 1; w < NWARP; ++w) m = fmaxf(m, s_part[w][0]);
    const_cast<float*>(p.vmax)[(b * p.num_kv_heads + kvh) * p.pd_z + blockIdx.z] = m;
  }
}
#endif  // NI8_FRESH
#endif  // NI8_PREDEC

// ---------------------------------------------------------------------------
// Attention mainloop.
// ---------------------------------------------------------------------------
// Flat m-block index -> (sequence, m-block). The grid carries ONE index over
// the whole batch (see the bound in ni8_prefill_forward), and the split of it
// across sequences lives in cu_q on the device, so the CTA resolves its own
// index -- a device-side map for a host-fixed grid, the same reason the
// CuTeDSL varlen route scans cu_seqlens_q on device
// (SingleTileVarlenScheduler._varlen_coord_map, tkv/kernels/cute/_fa/
// tile_scheduler.py).
//
// Sequence b owns the slots from base(b), with
//     base(b) = cu_q[b] * G / TM + b,
// which is strictly increasing, so the owner is a binary search over cu_q --
// no prefix sum, no scratch, no warp collective, and no barrier. base is a
// PREFIX of the batch, not a per-sequence sum, which is what makes it
// readable straight from cu_q; the + b covers the block that straddles the
// sequence boundary in the global packed-row space, at a cost of at most ONE
// dead slot per sequence. That slot is the LAST of the sequence's run, so it
// dispatches behind that sequence's real tiles instead of ahead of them, and
// the m-block runs DOWN the run, so the longest causal tile of each sequence
// is still the first block id the hardware scheduler hands out.
//
// Kept __forceinline__: behind an ABI call the mainloop spills its live state
// across the call site, which cuobjdump -res-usage reports as a much larger
// stack frame than the few registers this costs inlined.
__device__ __forceinline__ bool ni8_m_block_coord(const Ni8Params& p, int fm, int& b_out,
                                                  int& mb_out) {
  const int G = p.gqa;
  // A sequence group of a larger batch (turbo_attn_int8._grouped) passes its
  // own slice of cu_q, whose first boundary is its first row rather than 0:
  // the index starts at that slot, so the group's blocks hold the low item
  // ids and the grid's surplus (the rest of the batch's rows) is the tail.
  fm += p.cu_q[0] * G / TM;
  int lo = 0, hi = p.num_seqs;  // invariant: base(lo) <= fm < base(hi)
#pragma unroll 1
  while (hi - lo > 1) {
    const int mid = (lo + hi) >> 1;
    if (p.cu_q[mid] * G / TM + mid <= fm) lo = mid;
    else hi = mid;
  }
  const int q0 = p.cu_q[lo];
  const int j = fm - (q0 * G / TM + lo);
  const int nmb = ((p.cu_q[lo + 1] - q0) * G + TM - 1) / TM;
  b_out = lo;  // always a real sequence, so the caller's cu_q reads stay in
  mb_out = nmb - 1 - j;  // bounds on the dead slots it then drops
  return j < nmb;
}

// Shared codec Q.K^T tile body for both NI8_PREDEC and in-loop decode paths.
// Each K fragment feeds every m-tile of the warp.
template <bool VT, int MT_>
__device__ __forceinline__ void ni8_qk_codec_tile(
    uint32_t k_sm_u32, int stage, int lane, uint32_t q_sm_u32,
    const uint32_t (&qa_m)[Q_SMEM ? 1 : MT_][KSTEPS_S8][4],
    int32_t (&s_acc)[MT_][NT_S][4]) {
  (void)VT;
  const int lm = lane >> 3;
  const int lr = lane & 7;
  const int k_row_lane = (lm >> 1) * 8 + lr;
  const int k_xor = (lm & 1) ^ lr;
  const uint32_t kbase = k_sm_u32 + stage * K_STAGE;
#pragma unroll
  for (int mt = 0; mt < MT_; ++mt)
#pragma unroll
    for (int i = 0; i < NT_S; ++i) s_acc[mt][i][0] = s_acc[mt][i][1] = s_acc[mt][i][2] = s_acc[mt][i][3] = I2F_BIAS;
#pragma unroll
  for (int ks = 0; ks < KSTEPS_S8; ++ks) {
    // Q_SMEM: matrices {rows 0-7, 8-15} x {bytes 0-15, 16-31} of the k32
    // step are exactly the A fragment's registers 0..3.
    uint32_t qf[Q_SMEM ? MT_ : 1][4];
    if constexpr (Q_SMEM) {
#pragma unroll
      for (int mt = 0; mt < MT_; ++mt) {
        const int qr = mt * 16 + (lm & 1) * 8 + lr;
        ldsm_x4(qf[mt], q_sm_u32 + qr * D + (((2 * ks + (lm >> 1)) ^ lr) << 4));
      }
    }
#pragma unroll
    for (int np = 0; np < NT_S / 2; ++np) {
      uint32_t bfrag[4];
      const int row = np * 16 + k_row_lane;
      if constexpr ((NI8_ABLATE & 1024) != 0) { bfrag[0] = qa_m[0][ks][0] ^ np; bfrag[1] = qa_m[0][ks][1]; bfrag[2] = qa_m[0][ks][2]; bfrag[3] = qa_m[0][ks][3] ^ row; }
      else ldsm_x4(bfrag, kbase + row * K8_ROW + (((2 * ks) ^ k_xor) << 4));
#pragma unroll
      for (int mt = 0; mt < MT_; ++mt) {
        const uint32_t (&qam)[4] =
            Q_SMEM ? static_cast<const uint32_t (&)[4]>(qf[Q_SMEM ? mt : 0]) : qa_m[Q_SMEM ? 0 : mt][ks];
        if constexpr ((NI8_ABLATE & 4) == 0) {
          mma_s8(s_acc[mt][2 * np], qam, bfrag[0], bfrag[1]);
          mma_s8(s_acc[mt][2 * np + 1], qam, bfrag[2], bfrag[3]);
        } else {
          s_acc[mt][2 * np][0] += (int)bfrag[0]; s_acc[mt][2 * np + 1][0] += (int)bfrag[2];
        }
      }
    }
  }
}

// Shared codec P.V tile body (O_i32 += P_u8 V_s8) for both NI8_PREDEC and
// in-loop decode paths. Each V fragment feeds every m-tile of the warp.
// VT=true reads the pre-transposed V slab (NI8_VT) with plain ldmatrix.x4;
// VT=false reads row-major V via ldmatrix.x4.trans over b16 dim pairs + prmt
// (chunk ch's even dims -> O n-tile 2*lc, odd dims -> 2*lc+1; o_to_natural()
// undoes that once).
template <bool VT, int MT_>
__device__ __forceinline__ void ni8_pv_codec_tile(
    uint32_t v_sm_u32, int stage, int lane,
    const uint32_t (&pa_m)[MT_][KSTEPS_PV8][4],
    int32_t (&o_acc)[MT_][NT_O][4]) {
  const uint32_t v8base = v_sm_u32 + stage * V_STAGE;
  if constexpr (VT) {
#pragma unroll
    for (int ks8 = 0; ks8 < KSTEPS_PV8; ++ks8) {
      const uint32_t slab = v8base + ks8 * 32 * D + lane * 16;
#pragma unroll
      for (int lc = 0; lc < NT_O / 2; ++lc) {
        uint32_t r[4];
        if constexpr ((NI8_ABLATE & 1024) != 0) { r[0] = pa_m[0][ks8][0] ^ lc; r[1] = pa_m[0][ks8][1]; r[2] = pa_m[0][ks8][2]; r[3] = pa_m[0][ks8][3]; }
        else ldsm_x4(r, slab + lc * 512);
        if constexpr ((NI8_ABLATE & 8) == 0) {
#pragma unroll
          for (int mt = 0; mt < MT_; ++mt) {
            mma_u8s8(o_acc[mt][2 * lc], pa_m[mt][ks8], r[0], r[1]);
            mma_u8s8(o_acc[mt][2 * lc + 1], pa_m[mt][ks8], r[2], r[3]);
          }
        } else {
          o_acc[0][2 * lc][0] += (int)(r[0] ^ pa_m[0][ks8][0]);
          o_acc[0][2 * lc + 1][0] += (int)(r[3] ^ pa_m[0][ks8][1]);
        }
      }
    }
  } else {
#pragma unroll
    for (int ks8 = 0; ks8 < KSTEPS_PV8; ++ks8) {
      const int key = ks8 * 32 + lane;
      const uint32_t rowaddr = v8base + key * K8_ROW;
      const int kx = key & 7;
#pragma unroll
      for (int ch = 0; ch < NT_O / 2; ++ch) {
        uint32_t r[4];
        if constexpr ((NI8_ABLATE & 1024) != 0) { r[0] = pa_m[0][ks8][0] ^ ch; r[1] = pa_m[0][ks8][1]; r[2] = pa_m[0][ks8][2]; r[3] = pa_m[0][ks8][3] ^ kx; }
        else ldsm_x4_trans(r, rowaddr + ((ch ^ kx) << 4));
        const uint32_t bE0 = __byte_perm(r[0], r[1], 0x6420);
        const uint32_t bO0 = __byte_perm(r[0], r[1], 0x7531);
        const uint32_t bE1 = __byte_perm(r[2], r[3], 0x6420);
        const uint32_t bO1 = __byte_perm(r[2], r[3], 0x7531);
        // The address above is logical chunk s8_chunk(ch) (ch unrolled).
        const int lc = s8_chunk(ch);
        if constexpr ((NI8_ABLATE & 8) == 0) {
#pragma unroll
          for (int mt = 0; mt < MT_; ++mt) {
            mma_u8s8(o_acc[mt][2 * lc], pa_m[mt][ks8], bE0, bE1);
            mma_u8s8(o_acc[mt][2 * lc + 1], pa_m[mt][ks8], bO0, bO1);
          }
        } else {
          o_acc[0][2 * ch][0] += (int)(bE0 ^ pa_m[0][ks8][0]);
          o_acc[0][2 * ch + 1][0] += (int)(bO1 ^ pa_m[0][ks8][1]);
        }
      }
    }
  }
}

__global__ void __launch_bounds__(NTHREADS, NI8_MINB) ni8_prefill_kernel(const Ni8Params p) {
  extern __shared__ __align__(128) uint8_t smem[];
  uint8_t* const k_sm = smem;
  uint8_t* const v_sm = smem + STAGES * K_STAGE;
  float* const ks_sm = reinterpret_cast<float*>(smem + STAGES * (K_STAGE + V_STAGE));
  float* const vf_sm = ks_sm + STAGES * TN;
  uint32_t* const spk_sm = reinterpret_cast<uint32_t*>(smem + SMEM_BYTES - SMEM_BAR - SMEM_SPK);
  uint8_t* const rb_sm = smem + SMEM_BYTES - SMEM_BAR - SMEM_SPK - SMEM_RB;  // RB_MMA: the warps' bias bands
  uint8_t* const klut_sm = smem + STAGES * (K_STAGE + V_STAGE + KS_STAGE + VF_STAGE + TMX_STAGE);
  uint8_t* const vlut_sm = klut_sm + SMEM_LUT_K;
  float* const iv_sm = reinterpret_cast<float*>(vlut_sm + SMEM_LUT_V);  // NI8_FRESH only (IV_STAGE)

  const int tid_ = threadIdx.x;
  // Replicate a table LUT_COPIES times (entry i, copy c at element
  // i*LUT_COPIES + c). When a replicated entry spans whole 16-byte lines the
  // prologue is a few uint4 stores per thread (the verify shapes' fixed cost,
  // #1017); below that it writes elements. A prmt side keeps its 1-D tables in
  // registers instead (no smem).
  auto stage_lut = [&](uint8_t* dst, const uint8_t* src, auto ent_tag, auto pair_tag) {
    constexpr int entries = decltype(ent_tag)::value;
    constexpr bool PAIR = decltype(pair_tag)::value;
    constexpr int ELEM = PAIR ? 2 : 1;
    constexpr int PER_ENTRY = LUT_COPIES * ELEM;
    if constexpr (PER_ENTRY % 16 == 0) {
      constexpr int VEC = PER_ENTRY / 16;
      for (int i = tid_; i < entries * VEC; i += NTHREADS) {
        const int e = i / VEC;
        uint32_t pat;
        if constexpr (PAIR) {
          const uint32_t v = reinterpret_cast<const uint16_t*>(src)[e];
          pat = v | (v << 16);
        } else {
          pat = 0x01010101u * src[e];
        }
        *reinterpret_cast<uint4*>(dst + e * PER_ENTRY + (i % VEC) * 16) =
            make_uint4(pat, pat, pat, pat);
      }
    } else {
      for (int i = tid_; i < entries * LUT_COPIES; i += NTHREADS) {
        if constexpr (PAIR) {
          reinterpret_cast<uint16_t*>(dst)[i] = reinterpret_cast<const uint16_t*>(src)[i / LUT_COPIES];
        } else {
          dst[i] = src[i / LUT_COPIES];
        }
      }
    }
  };
  auto stage_luts = [&]() {
    if constexpr (!PRMT_K) {
      stage_lut(klut_sm, p.k_lut, std::integral_constant<int, ENT_K>{},
                std::integral_constant<bool, PAIR_K>{});
    }
    if constexpr (!PRMT_V) {
      stage_lut(vlut_sm, p.v_lut, std::integral_constant<int, ENT_V>{},
                std::integral_constant<bool, PAIR_V>{});
    }
  };
  // Staged by the first item that walks a tile (below): an empty split
  // slice never pays for it, and its table loads overlap the page fetch.
  bool luts_staged = false;
  uint32_t ktab[8], vtab[8];
#pragma unroll
  for (int i = 0; i < 8; ++i) {
    ktab[i] = PRMT_K ? __ldg(p.k_tab + i) : 0u;
    vtab[i] = PRMT_V ? __ldg(p.v_tab + i) : 0u;
  }
  // Work items: an m-block slot, then KV head, then split (SEQGRID: sequence
  // between them). The m-block runs DOWN each sequence's slots, so the
  // longest causal tiles are the low item indices. The item index IS the
  // linear block id -- the grid's axes are only a factorisation of it, and
  // the hardware block scheduler hands low ids out first, which is what turns
  // that ordering into a longest-processing-time hand-out. A persistent grid
  // strides over the items; a one-item-per-CTA grid sees exactly its blockIdx.
  // The SEQGRID arm's expressions and their order are left exactly as they
  // were before the flat index existed -- including the factor order here,
  // which decides the order of the constant-bank loads and so the uniform
  // register assignment. The build the host selects for B == 1 is meant to be
  // the same SASS, not just the same answer (see ni8_prefill_forward).
  const int items_per_mb = SEQGRID ? p.num_kv_heads * p.num_seqs * p.splits_launch
                                   : p.num_kv_heads * p.splits_launch;
  constexpr bool DYN = NI8_PERSIST && NI8_SCHED == 1;
#if NI8_PERSIST && NI8_SCHED == 1
  __shared__ int s_item;
#endif
#if NI8_PREDEC && NI8_STAGES == 3
  unsigned long long* const s_ring_bar = reinterpret_cast<unsigned long long*>(smem + SMEM_BYTES - SMEM_BAR);
  const uint32_t full_bar = smem_u32(s_ring_bar);
  const uint32_t empty_bar = full_bar + STAGES * 8;
  const bool use_tma = NI8_TMA && (NI8_CODEC_ONLY || p.has_fresh == 0);
  if (threadIdx.x == 0) {
#pragma unroll
    for (int s = 0; s < STAGES; ++s) {
      mbar_init(full_bar + 8 * s, use_tma ? 1 : NTHREADS);
      mbar_init(empty_bar + 8 * s, NTHREADS);
    }
  }
  uint32_t full_ph = 0, empty_ph = 0;
#else
  constexpr uint32_t full_bar = 0, empty_bar = 0;
  constexpr bool use_tma = false;
  uint32_t full_ph = 0, empty_ph = 0;
#endif
  tkv_pdl_wait();
  for (int item = blockIdx.x + (blockIdx.y + blockIdx.z * gridDim.y) * gridDim.x; DYN || item < p.n_items;
       item += (DYN || !NI8_PERSIST) ? p.n_items : gridDim.x * gridDim.y * gridDim.z) {
#if NI8_PERSIST && NI8_SCHED == 1
  if constexpr (DYN) {
    // Dynamic hand-out: thread 0 takes the next item, the CTA reads it
    // after the barrier below (which also fences the previous item's
    // reads of s_item and of the ring).
    if (threadIdx.x == 0) s_item = atomicAdd(p.tile_counter, 1);
  }
#endif
  __syncthreads();  // the previous item's ring reads of the ring and of s_item are done
#if NI8_PERSIST && NI8_SCHED == 1
  if constexpr (DYN) {
    item = s_item;
    if (item >= p.n_items) break;
  }
#endif
  int mb = SEQGRID ? p.num_m_blocks - 1 - item / items_per_mb : 0;
  const int rem = item % items_per_mb;
  int split = rem % p.splits_launch;
  const int kvh = (rem / p.splits_launch) % p.num_kv_heads;
  int b = SEQGRID ? (rem / p.splits_launch) / p.num_kv_heads : 0;
  // Pooled launches (p.pool > 0) take their slice from the map (ni8_pool_build);
  // a batch it declines walks `pool` fixed splits per sequence in the same arena.
  // pool_range: the pooled slice's tiles as lo | hi << 16, -1 for a fixed one;
  // one register across the prologue, which is register-bound.
  int pool_range = -1;
  if constexpr (!SEQGRID) {
    if (p.num_seqs == 1 && !p.pool) {
      b = 0;
      mb = p.num_m_blocks - 1 - item / items_per_mb;
    } else {
      int4 e = make_int4(-2, 0, 0, 0);
      if (p.pool) {
        e = *reinterpret_cast<const int4*>(p.pool_map + 4 * ((item / items_per_mb) * p.splits_launch + split));
        if (e.x == -1) continue;
      }
      if (e.x >= 0) {
        b = e.x;
        mb = 0;
        split = e.y;
        pool_range = e.z | (e.w << 16);
      } else if (!ni8_m_block_coord(p, item / items_per_mb, b, mb)) {
        continue;
      }
    }
  }
  const int G = p.gqa;
  const int q0 = p.cu_q[b];
  const int s_q = p.cu_q[b + 1] - q0;
  const int seq_len = p.cu_k[b + 1] - p.cu_k[b];
  const int rows_total = s_q * G;
  const int r0 = mb * TM;
  if (r0 >= rows_total || seq_len <= 0) continue;
  // A carried walk's sequence whose last key an earlier piece held is done:
  // that piece wrote its bf16 rows.
  if (p.carry && seq_len <= p.kv_lo) continue;
  // Hybrid seam: [0, codec_end) from the paged codec cache, [codec_end,
  // seq_len) from the fresh bf16 chunk. Without a fresh chunk the codec
  // cache holds every key.
  const bool has_fresh = !NI8_CODEC_ONLY && !SPARSE && p.has_fresh != 0;
  const int codec_end = has_fresh ? min(p.cached_len[b], seq_len) : seq_len;
  const int fresh_off = has_fresh ? p.fresh_off[b] : 0;
  // Query token t of this sequence sits at KV position (seq_len - s_q) + t.
  const int q_pos0 = seq_len - s_q;
  // NI8_SPARSE: this m-block's list (its first entry, flat) and the keys it walks.
  const long long sp_e0 = SPARSE ? (long long)ni8_sparse_slot(p.cu_q, b, mb, G) * p.sp_cap : 0;
  const int sp_keys = SPARSE ? __ldg(p.sp_cnt + sp_e0 / p.sp_cap) : 0;
  const int sp_tok0 = r0 / G;

  const int tid = threadIdx.x;
  const int warp = tid / 32;
  const int lane = tid % 32;
  const int g = lane >> 2;  // MMA group id: row within the 8-row half
  const int c = lane & 3;   // thread-in-group: column pair / k quad

  // The lane's copy: entry i sits LUT_COPIES elements apart.
  const int lut_copy = LUT_COPIES == 32 ? lane : (lane & LUT_LANE_MASK);
  const uint8_t* const klut_lane = klut_sm + lut_copy * LUT_ELEM_K;
  const uint8_t* const vlut_lane = vlut_sm + lut_copy * LUT_ELEM_V;
  // P scale: u8 P = round(p * 255 * vnorm / vref) against a RUNNING
  // power-of-two bound vref on the V norms seen so far (the norm analogue of
  // the integer-grid row max): when a tile's max norm passes it the int32 O
  // shifts right exactly and vref doubles. O_f32 = O_i32 * vref * v_unit / 255
  // at the seam or epilogue, per CTA — no pre-pass over the cache, no scratch.
#if NI8_FRESH
  float vref = 0.f;
  for (int i = lane; i < p.pd_z; i += 32) vref = fmaxf(vref, p.vmax[(b * p.num_kv_heads + kvh) * p.pd_z + i]);
#pragma unroll
  for (int o = 16; o > 0; o >>= 1) vref = fmaxf(vref, __shfl_xor_sync(0xffffffffu, vref, o));
  vref = fmaxf(vref, 1e-30f);
#else
  constexpr float VN_FLOOR = 1e-18f;
  float vref = NI8_VREF ? 0.f : fmaxf(p.vmax[b * p.num_kv_heads + kvh], NI8_VFOLD ? VN_FLOOR : 1e-30f);
#endif
  // A sequence-wide or tile-wide V reference can see a causal row's
  // masked suffix. Even a common score offset changes fp32 rounding.
  // Fold the norm with a unit reference and track the accumulator mass
  // separately from the softmax denominator below. Fresh int8 uses its
  // own dithered bound and precomputed scales.
  constexpr bool ROW_FOLD = NI8_VFOLD && !NI8_FRESH;
  constexpr bool TILE_MASS = ROW_FOLD && NI8_PREDEC && D == 256 && !SPARSE;
  // The extra branch helps the first 2048-token chunk on Ada but
  // slows that same shape on Ampere. Keep the ordinary lift elsewhere.
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ == 890
  constexpr bool SKIP_ZERO_LIFT = ROW_FOLD && D == 256 && (!NI8_PREDEC || !SPARSE) && NI8_JBOUND == 2;
#else
  constexpr bool SKIP_ZERO_LIFT = false;
#endif
  // Seeding the initial maximum avoids a lift of the empty accumulator
  // on Ampere without branching around the full rescale and down-move.
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ == 860
  constexpr bool SEED_FIRST_MAX = TILE_MASS && NI8_RING && NI8_JBOUND == 2;
#else
  constexpr bool SEED_FIRST_MAX = false;
#endif
  if constexpr (ROW_FOLD) vref = 1.f;
  float inv_vref = (NI8_VREF || NI8_VFOLD || NI8_FRESH) ? 0.f : 255.f / vref;
  // NI8_FRESH and NI8_VFOLD: the V scale rides in the SCORE, not in P. Key k's
  // score takes lv_k = log2(vn_k / vref), so the running row max (the
  // exact-max lift, the flush, the down-move) tracks max(p * vn) and
  // u8 P = round(255 * p'), p' = exp2(s + lv - m), puts the whole grid on the
  // largest p * vn of the row instead of on vref. The row sum takes
  // p' * vref / vn = exp2(s - m), so l and the LSE are the plain softmax's.
  // Only the fresh build keeps vref >= every vn and therefore l >= sum p'.
  // ROW_FOLD instead tracks the guard independently in mass_r.
  float lvref = (NI8_FRESH || (NI8_VFOLD && !NI8_VREF)) ? log2f(vref) : 0.f;

  // ---- Q fragments (register resident) and row bookkeeping --------------
  const int rmax = min(r0 + TM, rows_total) - 1;
  auto row_token = [&](int r) { return min(r, rows_total - 1) / G; };
  auto q_row_index = [&](int r) {  // flat (token, head) row in the (total_q, Hq) space
    const int rr = min(r, rows_total - 1);
    return (size_t)(q0 + rr / G) * p.num_q_heads + kvh * G + (rr % G);
  };
  // Per half-row state is indexed h = 2 * mt + {0: row g, 1: row g + 8} of
  // m-tile mt; the unsuffixed names below are m-tile 0's, which is all a
  // one-m-tile build has.
  int row_r[2 * MT];
  size_t qrow_r[2 * MT];
#pragma unroll
  for (int h = 0; h < 2 * MT; ++h) {
    row_r[h] = r0 + warp * WROWS + (h >> 1) * 16 + (h & 1) * 8 + g;
    qrow_r[h] = q_row_index(row_r[h]);
  }
  const int row_g = row_r[0];
  const int row_g8 = row_r[1];
  const size_t qrow_g = qrow_r[0];
  const size_t qrow_g8 = qrow_r[1];
#if NI8_FRESH
  // pdither_seed of each half-row: the flat (token, head) row.
  uint32_t pd_row_r[2 * MT];
#pragma unroll
  for (int h = 0; h < 2 * MT; ++h) pd_row_r[h] = pdither_seed((uint32_t)qrow_r[h]);
  const uint32_t pd_row_g = pd_row_r[0];
  const uint32_t pd_row_g8 = pd_row_r[1];
#endif
  // An O row's address: token-major at out_tok_stride, heads packed at D.
  auto out_row = [&](size_t qr) {
    return p.out + (qr / (size_t)p.num_q_heads) * (size_t)p.out_tok_stride + (qr % (size_t)p.num_q_heads) * D;
  };
  // Q quantised in place: each lane rounds exactly the 128 bf16 of rows g and
  // g+8 its s8 A fragments hold; the row's maxabs is a quad reduction (the
  // four lanes of a quad cover the whole row). Same rounding as the
  // standalone quantiser, no scratch, no side launch.
  uint32_t qa_m[Q_SMEM ? 1 : MT][KSTEPS_S8][4];
  uint32_t (&qa)[KSTEPS_S8][4] = qa_m[0];
  float qs_r[2 * MT];
  float& qs_g = qs_r[0];
  float& qs_g8 = qs_r[1];
  // Q_SMEM: this warp's WROWS s8 rows, row r's 16-byte chunk ch at ch ^ (r & 7).
  uint8_t* const q_sm_warp = smem + SMEM_MAIN + warp * WROWS * D;
  if (Q_SMEM) {
    // The previous item's reads of these rows are behind the item-top barrier.
    constexpr int CH = D / 16;
#pragma unroll
    for (int i = 0; i < WROWS * CH / 32; ++i) {
      const int idx = i * 32 + lane;
      const int r = idx / CH, ch = idx % CH;
      const uint4 v = *reinterpret_cast<const uint4*>(p.q_i8 + q_row_index(r0 + warp * WROWS + r) * D + ch * 16);
      *reinterpret_cast<uint4*>(q_sm_warp + r * D + ((ch ^ (r & 7)) << 4)) = v;
    }
#pragma unroll
    for (int h = 0; h < 2 * MT; ++h) qs_r[h] = p.q_scale[qrow_r[h]];
    __syncwarp();
  } else if (!NI8_QINK) {
#pragma unroll
    for (int mt = 0; mt < MT; ++mt) {
      const int8_t* qg = p.q_i8 + qrow_r[2 * mt] * D;
      const int8_t* qg8 = p.q_i8 + qrow_r[2 * mt + 1] * D;
#pragma unroll
      for (int ks = 0; ks < KSTEPS_S8; ++ks) {
        qa_m[mt][ks][0] = *reinterpret_cast<const uint32_t*>(qg + ks * 32 + c * 4);
        qa_m[mt][ks][1] = *reinterpret_cast<const uint32_t*>(qg8 + ks * 32 + c * 4);
        qa_m[mt][ks][2] = *reinterpret_cast<const uint32_t*>(qg + ks * 32 + 16 + c * 4);
        qa_m[mt][ks][3] = *reinterpret_cast<const uint32_t*>(qg8 + ks * 32 + 16 + c * 4);
      }
      qs_r[2 * mt] = p.q_scale[qrow_r[2 * mt]];
      qs_r[2 * mt + 1] = p.q_scale[qrow_r[2 * mt + 1]];
    }
  } else {
    const __nv_bfloat16* qg = p.q_bf16 + qrow_g * D + 4 * c;
    const __nv_bfloat16* qg8 = p.q_bf16 + qrow_g8 * D + 4 * c;
    auto load4 = [](const __nv_bfloat16* src, float (&v)[4]) {
      const uint2 r = *reinterpret_cast<const uint2*>(src);
      v[0] = bf16_bits_to_float(r.x & 0xFFFFu);
      v[1] = bf16_bits_to_float(r.x >> 16);
      v[2] = bf16_bits_to_float(r.y & 0xFFFFu);
      v[3] = bf16_bits_to_float(r.y >> 16);
    };
    auto amax4 = [](const float (&v)[4]) {
      return fmaxf(fmaxf(fabsf(v[0]), fabsf(v[1])), fmaxf(fabsf(v[2]), fabsf(v[3])));
    };
    float amax_g = 0.f, amax_g8 = 0.f;
#pragma unroll
    for (int ks = 0; ks < KSTEPS_S8; ++ks) {
      float v[4];
      load4(qg + ks * 32, v);
      amax_g = fmaxf(amax_g, amax4(v));
      load4(qg + ks * 32 + 16, v);
      amax_g = fmaxf(amax_g, amax4(v));
      load4(qg8 + ks * 32, v);
      amax_g8 = fmaxf(amax_g8, amax4(v));
      load4(qg8 + ks * 32 + 16, v);
      amax_g8 = fmaxf(amax_g8, amax4(v));
    }
    amax_g = fmaxf(amax_g, __shfl_xor_sync(0xffffffffu, amax_g, 1));
    amax_g = fmaxf(amax_g, __shfl_xor_sync(0xffffffffu, amax_g, 2));
    amax_g8 = fmaxf(amax_g8, __shfl_xor_sync(0xffffffffu, amax_g8, 1));
    amax_g8 = fmaxf(amax_g8, __shfl_xor_sync(0xffffffffu, amax_g8, 2));
    const float sc_g = amax_g > 0.f ? amax_g * (1.f / 127.f) : 1.f;
    const float sc_g8 = amax_g8 > 0.f ? amax_g8 * (1.f / 127.f) : 1.f;
    const float inv_g = 1.f / sc_g, inv_g8 = 1.f / sc_g8;
    qs_g = sc_g * p.scale_log2e;
    qs_g8 = sc_g8 * p.scale_log2e;
    auto quant4 = [](const float (&v)[4], float inv) {
      uint32_t pk = 0;
#pragma unroll
      for (int j = 0; j < 4; ++j) {
        int qv = __float2int_rn(v[j] * inv);
        qv = max(-127, min(127, qv));
        pk |= (static_cast<uint32_t>(qv) & 0xFFu) << (8 * j);
      }
      return pk;
    };
#pragma unroll
    for (int ks = 0; ks < KSTEPS_S8; ++ks) {
      float v[4];
      load4(qg + ks * 32, v);
      qa[ks][0] = quant4(v, inv_g);
      load4(qg8 + ks * 32, v);
      qa[ks][1] = quant4(v, inv_g8);
      load4(qg + ks * 32 + 16, v);
      qa[ks][2] = quant4(v, inv_g);
      load4(qg8 + ks * 32 + 16, v);
      qa[ks][3] = quant4(v, inv_g8);
    }
  }
  const __nv_bfloat16* qbf_r[2 * MT];
#pragma unroll
  for (int h = 0; h < 2 * MT; ++h) qbf_r[h] = p.q_bf16 + qrow_r[h] * D + 2 * c;
  // Visible key range per row: [lo, hi] from the causal flag and the window.
  auto lim_hi = [&](int r) {
    const int pos = q_pos0 + row_token(r);
    if (p.wsr >= 0) return min(pos + p.wsr, seq_len - 1);
    return p.causal ? pos : seq_len - 1;
  };
  auto lim_lo = [&](int r) {
    const int pos = p.wsr == -2 ? q_pos0 : q_pos0 + row_token(r);
    return p.wsl >= 0 ? max(pos - p.wsl, 0) : 0;
  };
  int lim_r[2 * MT], lo_r[2 * MT];
#pragma unroll
  for (int h = 0; h < 2 * MT; ++h) {
    lim_r[h] = lim_hi(row_r[h]);  // inclusive last visible key
    lo_r[h] = lim_lo(row_r[h]);   // first visible key
  }
  const int lim_g = lim_r[0];
  const int lim_g8 = lim_r[1];
  const int lo_g = lo_r[0];
  const int lo_g8 = lo_r[1];
  const int lim_warp_min = lim_hi(r0 + warp * WROWS);
  const int lo_warp_max = lim_lo(min(r0 + warp * WROWS + WROWS - 1, rows_total - 1));
  // Keys below it are hidden from every row of the warp (a window's first tile).
  const int lo_warp_min = lim_lo(r0 + warp * WROWS);
  const int n_keys = SPARSE ? sp_keys : lim_hi(rmax) + 1;
  const int n_codec_keys = SPARSE ? sp_keys : min(codec_end, n_keys);
  const int n_codec = (n_codec_keys + TN - 1) / TN;
  const int n_fresh = has_fresh ? (max(n_keys - codec_end, 0) + TNF - 1) / TNF : 0;
  // A bounded walk's piece owns codec tiles [kv_lo, kv_hi) / TN; a
  // sequence's last piece -- the walk's last (kv_hi <= 0), or the one that
  // holds its last key -- owns the rest, from wherever the codec tiles end,
  // and ends its carry. So a sequence is pieced, and rounded, exactly as it
  // is walked alone, whatever the longest sequence of its batch is.
  const bool last_piece = p.kv_hi <= 0 || seq_len <= p.kv_hi;
  const int n_tiles_all = last_piece ? n_codec + n_fresh : min(p.kv_hi / TN, n_codec);
  // Tiles entirely below every row's window are skipped for the whole CTA.
  const int t_first = max(lim_lo(r0) / TN, last_piece ? min(p.kv_lo / TN, n_codec) : p.kv_lo / TN);
  // Split-KV: this CTA walks its 1/num_splits slice of the tile range.
  const int split_div = p.pool ? p.pool : p.num_splits;
  const int per_split = (n_tiles_all - t_first + split_div - 1) / split_div;
  const int t_begin = pool_range >= 0 ? t_first + (pool_range & 0xffff) : t_first + split * per_split;
  const int t_end = pool_range >= 0 ? min(t_first + (pool_range >> 16), n_tiles_all) : min(t_begin + per_split, n_tiles_all);
  auto tile_key0 = [&](int j) { return j < n_codec ? j * TN : codec_end + (j - n_codec) * TNF; };
  // An empty split slice (a split past this row's keys) walks nothing and
  // stages nothing: the arena pre-fills its -inf partial marker, and a
  // carried walk's rows already hold what the other pieces merged -- except
  // in its last piece, which still converts them to bf16.
  if (t_begin >= t_end && !(p.carry && last_piece)) continue;
  // Ancestor (tree-verify) mask over the trailing s_q keys.
  const int block_lo = seq_len - s_q;
  const bool has_anc = p.ancestor != nullptr;
  int node_r[2 * MT];
#pragma unroll
  for (int h = 0; h < 2 * MT; ++h) node_r[h] = row_token(row_r[h]);
  const int node_g = node_r[0];
  const int node_g8 = node_r[1];

  // Score modifiers (NI8_SOFTCAP / NI8_ALIBI) on one tile's scores, which are
  // in the log2 domain: cap*tanh(s/cap) is homogeneous, so the cap and the
  // slopes are carried in that domain too (softcap_l2, slope * log2e) and no
  // score is converted back. Applied before the mask, so a hidden key's
  // sentinel never passes through tanh. `nt_n` is the tile's live n-tiles.
  float alibi_r[2 * MT];
  int qp_r[2 * MT];
#pragma unroll
  for (int h = 0; h < 2 * MT; ++h) {
    alibi_r[h] = 0.f;
    qp_r[h] = 0;
    if (NI8_ALIBI) {
      alibi_r[h] = p.alibi_slopes[kvh * G + min(row_r[h], rows_total - 1) % G] * NI8_LOG2E;
      qp_r[h] = q_pos0 + node_r[h];
    }
    if (NI8_RELBIAS) qp_r[h] = q_pos0 + node_r[h];
  }
  // `mt` is the m-tile whose scores sc_t holds (its rows' slopes and positions).
  // NI8_RELBIAS: each half-row's factors, one 16-float row of rel_r per (token, head).
  const float* rb_r[2 * MT];
#pragma unroll
  for (int h = 0; h < 2 * MT; ++h) rb_r[h] = NI8_RELBIAS ? p.rel_r + qrow_r[h] * (NI8_RELBIAS == 2 ? p.rel_e : NI8_RB_RANK) : nullptr;
  // RB_MMA: hoist each m-tile's fp16 factor fragments (with log2(e) folded in) out of the tile loop.
  uint32_t rb_a_g[MT][2], rb_a_g8[MT][2];
  if constexpr (RB_MMA) {
#pragma unroll
    for (int mt = 0; mt < MT; ++mt) {
      const float* const ra = rb_r[2 * mt];
      const float* const rb8 = rb_r[2 * mt + 1];
      rb_a_g[mt][0] = pack_f16x2(__ldg(ra + 2 * c) * NI8_LOG2E, __ldg(ra + 2 * c + 1) * NI8_LOG2E);
      rb_a_g[mt][1] = pack_f16x2(__ldg(ra + 2 * c + 8) * NI8_LOG2E, __ldg(ra + 2 * c + 9) * NI8_LOG2E);
      rb_a_g8[mt][0] = pack_f16x2(__ldg(rb8 + 2 * c) * NI8_LOG2E, __ldg(rb8 + 2 * c + 1) * NI8_LOG2E);
      rb_a_g8[mt][1] = pack_f16x2(__ldg(rb8 + 2 * c + 8) * NI8_LOG2E, __ldg(rb8 + 2 * c + 9) * NI8_LOG2E);
    }
  }
  // RB_MMA: the bias of m-tile `mt` against the codec tile at `key0`, accumulated onto its scores (log2 domain).
  auto rel_bias_mma = [&](float (&sc_t)[NT_S][4], int key0, int mt) {
    const int row0 = r0 + warp * WROWS + mt * 16;
    const int tok0 = row_token(row0);
    const int noff = row_token(row0 + 15) - tok0 + 1;  // token offsets the m-tile's rows take, <= RB_OFFS
    // Band row i holds the table at distance d_base - i: a row `o` tokens in reads the key at `kk` of the tile
    // from band row kk + (RB_OFFS - 1 - o).
    const int d_base = q_pos0 + tok0 - key0 + (RB_OFFS - 1);
    // Near: some row and key of the tile sit inside [0, E). Warp-uniform.
    if (d_base - (RB_OFFS - 1) + (noff - 1) < 0 || d_base - (RB_BAND - 1) >= p.rel_e) return;
    uint8_t* const band = rb_sm + warp * (RB_BAND * RB_ROW);
    if (p.rel_pt != nullptr) {
      // Coalesced 16-byte loads from pre-transposed (E, 16) fp16 table: 2 lanes per band row (16 rows / iter).
      const int half = lane & 1;
      const uint4 zero4 = make_uint4(0u, 0u, 0u, 0u);
      for (int i = (lane >> 1) + ((RB_OFFS - noff) & ~15); i < RB_BAND; i += 16) {
        const int d = d_base - i;
        const bool in = d >= 0 && d < p.rel_e;
        *reinterpret_cast<uint4*>(band + i * RB_ROW + half * 16) =
            in ? __ldg(reinterpret_cast<const uint4*>(p.rel_pt + (size_t)d * 8 + half * 4)) : zero4;
      }
    } else {
      // Fallback: stage from (16, E) fp32 table when scratch had no room for rel_pt.
      const int kp = lane & 7;
      const float* const t0 = p.rel_p + (size_t)(2 * kp) * p.rel_e;
      const float* const t1 = t0 + p.rel_e;
      for (int i = (lane >> 3) + ((RB_OFFS - noff) & ~3); i < RB_BAND; i += 4) {
        const int d = d_base - i;
        const bool in = d >= 0 && d < p.rel_e;
        *reinterpret_cast<uint32_t*>(band + i * RB_ROW + kp * 4) = in ? pack_f16x2(__ldg(t0 + d), __ldg(t1 + d)) : 0u;
      }
    }
    __syncwarp();
    const uint32_t (&a_g)[2] = rb_a_g[mt];
    const uint32_t (&a_g8)[2] = rb_a_g8[mt];
    const int off_g = node_r[2 * mt] - tok0, off_g8 = node_r[2 * mt + 1] - tok0;
    // ldmatrix x4: lanes 0-7 name the rows of n-tile nt (rank 0-7), 8-15 the same rows (rank 8-15), 16-31 nt + 1.
    const uint32_t ld0 = smem_u32(band) + ((lane & 7) + ((lane >> 4) << 3)) * RB_ROW + ((lane >> 3) & 1) * 16;
    uint32_t rb_c[NT_S][2];
#pragma unroll
    for (int nt = 0; nt < NT_S; ++nt) { rb_c[nt][0] = 0u; rb_c[nt][1] = 0u; }
    for (int o = 0; o < noff; ++o) {
      const uint32_t a[4] = {off_g == o ? a_g[0] : 0u, off_g8 == o ? a_g8[0] : 0u,
                             off_g == o ? a_g[1] : 0u, off_g8 == o ? a_g8[1] : 0u};
#pragma unroll
      for (int nt = 0; nt < NT_S; nt += 2) {
        uint32_t bq[4];
        ldsm_x4(bq, ld0 + (nt * 8 + (RB_OFFS - 1) - o) * RB_ROW);
        mma_f16_f16acc(rb_c[nt], a, bq[0], bq[1]);
        mma_f16_f16acc(rb_c[nt + 1], a, bq[2], bq[3]);
      }
    }
#pragma unroll
    for (int nt = 0; nt < NT_S; ++nt) {
      const float2 f0 = __half22float2(*reinterpret_cast<const __half2*>(&rb_c[nt][0]));
      const float2 f1 = __half22float2(*reinterpret_cast<const __half2*>(&rb_c[nt][1]));
      sc_t[nt][0] += f0.x;
      sc_t[nt][1] += f0.y;
      sc_t[nt][2] += f1.x;
      sc_t[nt][3] += f1.y;
    }
    __syncwarp();
  };
  // The bias of half-row h for a key `back` positions before its query, in the log2 domain.
  auto rel_bias_l2 = [&](const float* r, int back) {
    float acc = 0.f;
    if (back >= 0 && back < p.rel_e) {
#pragma unroll 4
      for (int k = 0; k < NI8_RB_RANK; ++k) acc = fmaf(__ldg(r + k), __ldg(p.rel_p + k * p.rel_e + back), acc);
    }
    return acc * NI8_LOG2E;
  };
  // The logits build (NI8_RELBIAS 2) adds the dot as one explicit fused multiply-add, the contraction the
  // factors build's `sc += acc * L` compiles to, so both forms round alike.
  auto rb_apply = [&](float& sc, const float* r, int back) {
    if (RB_MMA) return;  // rel_bias_mma, per tile
    if (NI8_RELBIAS == 2) {
      const float acc = (back >= 0 && back < p.rel_e) ? __ldg(r + back) : 0.f;
      sc = fmaf(acc, NI8_LOG2E, sc);
    } else {
      sc += rel_bias_l2(r, back);
    }
  };
  auto score_mod = [&](auto nt_n, float (&sc_t)[NT_S][4], int tile_key0_, int mt) {
    if (!NI8_SOFTCAP && !NI8_ALIBI && !NI8_RELBIAS) return;
    const float alibi_g = alibi_r[2 * mt], alibi_g8 = alibi_r[2 * mt + 1];
    const int qp_g = qp_r[2 * mt], qp_g8 = qp_r[2 * mt + 1];
    // NI8_RELBIAS 1: a tile no row of the m-tile reads inside the table's extent adds nothing (the bias is zero
    // outside [0, E)), and is skipped whole. The test is the m-tile's, so the branch is warp-uniform: past the
    // extent a walk pays one compare a tile, not a compare and a divergent branch a score. Adding the zero it
    // skips would leave every score's value as it is. The factors build only: the logits build (2) reads one
    // float a score, and the extra live state measured slower there (docs/records/relbias-far-tile-skip.md).
    bool rb_near = NI8_RELBIAS != 1;
    if (NI8_RELBIAS == 1) {
      const int row0 = r0 + warp * WROWS + mt * 16;
      const int back_hi = q_pos0 + row_token(row0 + 15) - tile_key0_;                                    // furthest back
      const int back_lo = q_pos0 + row_token(row0) - (tile_key0_ + 8 * decltype(nt_n)::value - 1);       // nearest
      rb_near = back_hi >= 0 && back_lo < p.rel_e;
    }
#pragma unroll
    for (int nt = 0; nt < decltype(nt_n)::value; ++nt) {
      const int key = tile_key0_ + nt * 8 + 2 * c;
      if (NI8_SOFTCAP) {
#pragma unroll
        for (int i = 0; i < 4; ++i) sc_t[nt][i] = p.softcap_l2 * ni8_tanh(sc_t[nt][i] * p.inv_softcap_l2);
      }
      if (NI8_ALIBI) {
        sc_t[nt][0] += alibi_g * (float)(key - qp_g);
        sc_t[nt][1] += alibi_g * (float)(key + 1 - qp_g);
        sc_t[nt][2] += alibi_g8 * (float)(key - qp_g8);
        sc_t[nt][3] += alibi_g8 * (float)(key + 1 - qp_g8);
      }
      if (NI8_RELBIAS && rb_near) {
        rb_apply(sc_t[nt][0], rb_r[2 * mt], qp_r[2 * mt] - key);
        rb_apply(sc_t[nt][1], rb_r[2 * mt], qp_r[2 * mt] - key - 1);
        rb_apply(sc_t[nt][2], rb_r[2 * mt + 1], qp_r[2 * mt + 1] - key);
        rb_apply(sc_t[nt][3], rb_r[2 * mt + 1], qp_r[2 * mt + 1] - key - 1);
      }
    }
  };

  // ---- producer bookkeeping ---------------------------------------------
  const int p_part = tid % GROUPS;         // 32-element group of the row
  const int p_key0 = tid / GROUPS;         // key within the pass
  const int* bt = p.block_table + (size_t)b * p.bt_row_stride;
  const uint8_t* const kv = p.kv;
  uint32_t raw_k[PASSES][BWK], raw_v[PASSES][BWV];
  uint32_t raw_kn[PASSES], raw_vn[PASSES];

  // Two-level prefetch: the block-table lookup for tile t is issued one
  // iteration before tile t's packed bytes, so the dependent page -> data
  // chain never sits inside one tile's time.
  const uint8_t* pg_k[PASSES];
  int pg_n[PASSES];  // norm offset from the code row (page-tail slots)
  const bool ps_pow2 = (p.page_size & (p.page_size - 1)) == 0;
  const int ps_shift = __ffs(p.page_size) - 1;
  const int ps_mask = p.page_size - 1;
  const bool sp_pow2 = SPARSE && (p.sp_bs & (p.sp_bs - 1)) == 0;
  const int sp_shift = SPARSE ? (__ffs(p.sp_bs) - 1) : 0;
  const int sp_mask = SPARSE ? (p.sp_bs - 1) : 0;
  auto slot_base = [&](int kg, int& nrel) {
    nrel = 0;
    if (NI8_ABLATE & 256) return kv + (long long)kg * p.total_bytes;
    // A listed block may run past the sequence's last key; those keys are masked.
    int page, e;
    if (SPARSE && !(NI8_ABLATE & 16384)) {
      const int sb = sp_pow2 ? (kg >> sp_shift) : (kg / p.sp_bs);
      const int so = sp_pow2 ? (kg & sp_mask) : (kg % p.sp_bs);
      const int blk = __ldg(p.sp_idx + sp_e0 + sb);
      if (p.sp_direct) {
        page = blk >> ps_shift;
        e = (blk & ps_mask) + so;
      } else {
        kg = min(sp_pow2 ? ((blk << sp_shift) + so) : (blk * p.sp_bs + so), seq_len - 1);
        page = __ldg(bt + (ps_pow2 ? (kg >> ps_shift) : (kg / p.page_size)));
        e = ps_pow2 ? (kg & ps_mask) : (kg % p.page_size);
      }
    } else {
      page = __ldg(bt + (ps_pow2 ? (kg >> ps_shift) : (kg / p.page_size)));
      e = ps_pow2 ? (kg & ps_mask) : (kg % p.page_size);
    }
    nrel = -e * p.norm_pull;
    return kv + (long long)page * p.page_stride + e * p.code_stride;
  };
  auto prefetch_pages = [&](int j) {
    if (SMEM_SPK && p.sp_mw == 1) {
      // Tile j's visibility words and whole-tile word into slot j % 4 (landed by the barrier
      // that opens tile j - 2; keys past the walk are zero-padded so the consumer mask skips
      // per-key bounds checks).
      uint32_t* const slot = spk_sm + (j & 3) * SPK_WORDS;
      if (threadIdx.x < TN) {
        const int kk = j * TN + (int)threadIdx.x;
        if (kk < n_codec_keys)
          cp_async_4(smem_u32(slot + threadIdx.x), p.sp_kmask + sp_e0 * p.sp_bs + kk);
        else
          slot[threadIdx.x] = 0u;
      } else if (threadIdx.x == TN) {
        cp_async_4(smem_u32(slot + TN), p.sp_tfull + (sp_e0 / p.sp_cap) * p.sp_tfw + (j >> 5));
      }
    }
    if (NI8_ABLATE & 16) return;
#pragma unroll
    for (int ps = 0; ps < PASSES; ++ps) {
      const int key = min(ps * KEYS_PER_PASS + p_key0, TN - 1);  // idle threads mirror the last key
      pg_k[ps] = slot_base(min(j * TN + key, n_codec_keys - 1), pg_n[ps]);  // duplicates a valid row, never garbage
    }
  };
  // Codec tile: this thread's bw words of K and of V codes into registers
  // (pages already resolved). One group is 32 elements = 4*bw bytes at a
  // 4-byte aligned offset; widths 2/4/8 vectorise, the rest load words.
  auto load_words = [](const uint8_t* src, uint32_t* w, auto bw_tag) {
    constexpr int BW = decltype(bw_tag)::value;
    if constexpr (BW == 4) {
      const uint4 r = __ldg(reinterpret_cast<const uint4*>(src));
      w[0] = r.x; w[1] = r.y; w[2] = r.z; w[3] = r.w;
    } else if constexpr (BW == 8) {
      const uint4 r0 = __ldg(reinterpret_cast<const uint4*>(src));
      const uint4 r1 = __ldg(reinterpret_cast<const uint4*>(src + 16));
      w[0] = r0.x; w[1] = r0.y; w[2] = r0.z; w[3] = r0.w;
      w[4] = r1.x; w[5] = r1.y; w[6] = r1.z; w[7] = r1.w;
    } else if constexpr (BW == 2) {
      const uint2 r = __ldg(reinterpret_cast<const uint2*>(src));
      w[0] = r.x; w[1] = r.y;
    } else {
#pragma unroll
      for (int i = 0; i < BW; ++i) w[i] = __ldg(reinterpret_cast<const uint32_t*>(src) + i);
    }
  };
  auto load_raw = [&]() {
    if (NI8_ABLATE & 16) return;
#pragma unroll
    for (int ps = 0; ps < PASSES; ++ps) {
      load_words(pg_k[ps] + p.k_packed_off + kvh * PACKED_ROW_K + p_part * 4 * BWK, raw_k[ps],
                 std::integral_constant<int, BWK>{});
      load_words(pg_k[ps] + p.v_packed_off + kvh * PACKED_ROW_V + p_part * 4 * BWV, raw_v[ps],
                 std::integral_constant<int, BWV>{});
      raw_kn[ps] = __ldg(reinterpret_cast<const uint16_t*>(pg_k[ps] + p.k_norm_off + pg_n[ps] + kvh * 2));
      raw_vn[ps] = __ldg(reinterpret_cast<const uint16_t*>(pg_k[ps] + p.v_norm_off + pg_n[ps] + kvh * 2));
    }
  };

  // One group -> 32 s8 through the lane-private table, into two swizzled
  // 16-byte chunks (logical 2*part, 2*part+1) of the key's row.
  auto decode_group = [&](const uint32_t* w, const uint8_t* lut_lane, const uint32_t* tab, uint8_t* row,
                          int sw, bool skip_store, bool flip, auto bw_tag, auto pair_tag, auto dec_tag) {
    constexpr int BW = decltype(bw_tag)::value;
    constexpr bool PAIR = decltype(pair_tag)::value;
    constexpr int DEC = decltype(dec_tag)::value;
    uint32_t o[8];
    if (NI8_ABLATE & 128) {
#pragma unroll
      for (int i = 0; i < 8; ++i) o[i] = w[i % BW] ^ (0x5A5A5A5Au * i);
    } else if constexpr (DEC != 0) {
      decode32_prmt<(BW <= 4 ? BW : 4), DEC == 2>(w, tab, o);
    } else {
      decode32<BW, PAIR, LUT_COPIES>(w, lut_lane, o);
    }
    // s8_chunk(2p + 1) == s8_chunk(2p) ^ 1, and (2p + 1) ^ sw == ((2p) ^ sw) ^ 1.
    const int ch0 = (2 * p_part) ^ (flip ? (p_part >> 2) & 1 : 0) ^ sw;
    const int ch1 = ch0 ^ 1;
    if (!skip_store) {
      *reinterpret_cast<uint4*>(row + ch0 * 16) = make_uint4(o[0], o[1], o[2], o[3]);
      *reinterpret_cast<uint4*>(row + ch1 * 16) = make_uint4(o[4], o[5], o[6], o[7]);
    } else if (o[0] == 0x12345678u && o[4] == 0x9ABCDEF0u) {
      *reinterpret_cast<uint4*>(row + ch0 * 16) = make_uint4(o[1], o[2], o[3], o[5]);
    }
  };

  auto decode_store = [&](int stage) {
    uint8_t* kst = k_sm + stage * K_STAGE;
    uint8_t* vst = v_sm + stage * V_STAGE;
    float* kss = ks_sm + stage * TN;
    float* vfs = vf_sm + stage * TN;
    if (NI8_ABLATE & 1) {  // keep the loads live, skip the decode
#pragma unroll
      for (int ps = 0; ps < PASSES; ++ps) {
        const uint32_t x = raw_k[ps][0] ^ raw_v[ps][0] ^ raw_kn[ps] ^ raw_vn[ps];
        if (x == 0x12345678u) kss[p_key0] = __uint_as_float(x);
      }
      return;
    }
#pragma unroll
    for (int ps = 0; ps < PASSES; ++ps) {
      const int key = ps * KEYS_PER_PASS + p_key0;
      if (key >= TN) break;
      const int sw = key & 7;
      decode_group(raw_k[ps], klut_lane, ktab, kst + key * K8_ROW, sw, (NI8_ABLATE & 64) != 0, false,
                   std::integral_constant<int, BWK>{}, std::integral_constant<bool, PAIR_K>{},
                   std::integral_constant<int, DEC_K>{});
      decode_group(raw_v[ps], vlut_lane, vtab, vst + key * K8_ROW, sw, (NI8_ABLATE & 32) != 0, true,
                   std::integral_constant<int, BWV>{}, std::integral_constant<bool, PAIR_V>{},
                   std::integral_constant<int, DEC_V>{});
      if (p_part == 0) {
        kss[key] = bf16_bits_to_float(raw_kn[ps]) * p.k_unit;
        const float vn = bf16_bits_to_float(raw_vn[ps]);
        if constexpr (NI8_VFOLD) {
          const float vns = fmaxf(vn, 1e-18f);
          vfs[key] = log2f(vns);
          iv_sm[stage * TN + key] = 1.f / vns;
        } else {
          vfs[key] = vn;
        }
      }
    }
  };

  // NI8_RING: after tile j's decode, a key of it the ring holds is rewritten
  // from its ring row by the thread that decoded it, into the same chunks, so
  // no barrier is added. Only a tile reaching the newest ring_w keys enters (a
  // CTA-uniform test): a sequence's last tiles. Every other tile runs the
  // decode alone.
  auto ring_store = [&](int j, int stage) {
#if NI8_RING
    const int key0 = j * TN;
    if (key0 + TN <= seq_len - p.ring_w) return;
    uint8_t* kst = k_sm + stage * K_STAGE;
    uint8_t* vst = v_sm + stage * V_STAGE;
    const long long ring_v0 = p.ring_entries;
#pragma unroll 1
    for (int ps = 0; ps < PASSES; ++ps) {
      const int key = ps * KEYS_PER_PASS + p_key0;
      if (key >= TN) break;
      const int kg = key0 + key;
      if (kg >= n_codec_keys) break;
#if NI8_RING_IDX
      const int jw = kg - (seq_len - p.ring_w);
      if (jw < 0) continue;
      const long long ri = p.ring_idx[b * p.ring_w + jw];
#else
      const long long slot = (long long)__ldg(bt + kg / p.page_size) * p.page_size + kg % p.page_size;
      const long long ri = ni8_ring_row(p, kg, seq_len, slot);
#endif
      if (ri < 0) continue;
      const long long rk = ri * p.num_kv_heads + kvh;
      const long long rv = (ring_v0 + ri) * p.num_kv_heads + kvh;
      const uint4* kq = reinterpret_cast<const uint4*>(p.ring_q + rk * D + p_part * GROUP);
      const uint4* vq = reinterpret_cast<const uint4*>(p.ring_q + rv * D + p_part * GROUP);
      const int sw = key & 7;
      const int kc = (2 * p_part) ^ sw;                       // decode_group, flip off
      const int vc = (2 * p_part) ^ ((p_part >> 2) & 1) ^ sw;  // decode_group, flip on
      *reinterpret_cast<uint4*>(kst + key * K8_ROW + kc * 16) = __ldg(kq);
      *reinterpret_cast<uint4*>(kst + key * K8_ROW + (kc ^ 1) * 16) = __ldg(kq + 1);
      *reinterpret_cast<uint4*>(vst + key * K8_ROW + vc * 16) = __ldg(vq);
      *reinterpret_cast<uint4*>(vst + key * K8_ROW + (vc ^ 1) * 16) = __ldg(vq + 1);
      if (p_part == 0) {
        ks_sm[stage * TN + key] = __ldg(p.ring_s + rk);
        const float vn = __ldg(p.ring_s + rv) / p.v_unit;
        if constexpr (NI8_VFOLD) {
          const float vns = fmaxf(vn, 1e-18f);
          vf_sm[stage * TN + key] = log2f(vns);
          iv_sm[stage * TN + key] = 1.f / vns;
        } else {
          vf_sm[stage * TN + key] = vn;
        }
      }
    }
#else
    (void)j;
    (void)stage;
#endif
  };

  // NI8_PREDEC codec tile: this thread's two 16-byte chunks of each s8 row
  // (the chunks decode_group would have written) and the row's two norms,
  // cp.async'd from the side kernel's scratch into the same swizzled slots.
  // Like a fresh tile, the wait sits at the top of the consuming iteration.
  // NI8_FRESH scratch rows are packed like K (by cu_k), the others padded per sequence.
  const long long pd_row0 = NI8_FRESH    ? (long long)p.cu_k[b] * p.num_kv_heads + kvh
                            : (NI8_PREDEC && SPARSE) ? ((long long)b * p.num_kv_heads + kvh) * p.pd_keys
                            : NI8_PREDEC ? (long long)b * p.pd_keys * p.num_kv_heads + kvh
                                         : 0;
  auto predec_issue = [&](int j, int stage) {
    const uint32_t kst = smem_u32(k_sm + stage * K_STAGE);
    const uint32_t vst = smem_u32(v_sm + stage * V_STAGE);
#if NI8_VT
    // NI8_VT: K, V, kn, vn are all (b, kvh, key)-major in whole TN-key slabs,
    // with K already swizzled and V already transposed into ring order.
    const long long tile_base = ((long long)b * p.num_kv_heads + kvh) * p.pd_vpad + (j * TN - p.kv_lo);
    const int8_t* srck = p.pd_k + tile_base * D;
    const int8_t* srcv = p.pd_v + tile_base * D;
    static_assert(TN * D / 16 % NTHREADS == 0, "the K/V slab splits evenly over the CTA");
#pragma unroll
    for (int k = 0; k < TN * D / 16 / NTHREADS; ++k) {
      const int i = tid_ + k * NTHREADS;
      cp_async_16(kst + i * 16, srck + i * 16);
      cp_async_16(vst + i * 16, srcv + i * 16);
    }
    static_assert(TN % 4 == 0 && TN / 4 <= NTHREADS, "contiguous norm copy: 16-byte bursts");
    if (tid_ < TN / 4) {
      cp_async_16(smem_u32(ks_sm + stage * TN + tid_ * 4), p.pd_kn + tile_base + tid_ * 4);
      cp_async_16(smem_u32(vf_sm + stage * TN + tid_ * 4), p.pd_vn + tile_base + tid_ * 4);
      if (VFOLD_IV_SMEM) cp_async_16(smem_u32(iv_sm + stage * TN + tid_ * 4), p.pd_iv + tile_base + tid_ * 4);
    }
    cp_async_commit();
#else
    if constexpr (SPARSE && (TN % 4 == 0) && (D % 16 == 0) &&
                  (NTHREADS == (TN / 4) * (D / 16) || NTHREADS == 2 * (TN / 4) * (D / 16))) {
      if (p.sp_bs == 4) {
        // Fast coalesced path for bs=4 across D=128/256 and 1-CTA (TN=64) / 2-CTA (TN=32):
        // Each CHUNKS_PER_ROW-thread group copies a full D-byte row contiguously per cp_async_16
        // (100% coalesced), sharing a single sp_cidx lookup across the block's keys, and copies
        // 4 norms + 4 sp_kmask words with a single 16-byte cp_async_16.
        constexpr int CHUNKS_PER_ROW = D / 16;
        constexpr int BLKS_PER_TILE = TN / 4;
        constexpr int HALF_SPLIT = NTHREADS / (BLKS_PER_TILE * CHUNKS_PER_ROW);  // 1 (D=256) or 2 (D=128)
        constexpr int SO_PER_THR = 4 / HALF_SPLIT;
        const int half_id = HALF_SPLIT == 2 ? (tid_ / (BLKS_PER_TILE * CHUNKS_PER_ROW)) : 0;
        const int local_tid = HALF_SPLIT == 2 ? (tid_ % (BLKS_PER_TILE * CHUNKS_PER_ROW)) : tid_;
        const int blk_in_tile = local_tid / CHUNKS_PER_ROW;
        const int ch = local_tid % CHUNKS_PER_ROW;
        const int sb_raw = j * BLKS_PER_TILE + blk_in_tile;
        const int max_sb = (n_codec_keys - 1) >> 2;
        const int sb = min(sb_raw, max_sb);
        const long long blk_row0 = pd_row0 + ((long long)__ldg(p.sp_cidx + sp_e0 + sb) << 2);
        const int8_t* const srck0 = p.pd_k + blk_row0 * D + ch * 16;
        const int8_t* const srcv0 = p.pd_v + blk_row0 * D + ch * 16;
        const int key0_blk = blk_in_tile << 2;
        const int so0 = half_id * SO_PER_THR;
#pragma unroll
        for (int s = 0; s < SO_PER_THR; ++s) {
          const int so = so0 + s;
          const int key = key0_blk + so;
          const int sw = key & 7;
          const int dst_off = key * K8_ROW + (ch ^ sw) * 16;
          cp_async_16(kst + dst_off, srck0 + so * D);
          cp_async_16(vst + dst_off, srcv0 + so * D);
        }
        if (half_id == 0 && ch == 0) {
          cp_async_16(smem_u32(ks_sm + stage * TN + key0_blk), p.pd_kn + blk_row0);
          cp_async_16(smem_u32(vf_sm + stage * TN + key0_blk), p.pd_vn + blk_row0);
          if (VFOLD_IV_SMEM) cp_async_16(smem_u32(iv_sm + stage * TN + key0_blk), p.pd_iv + blk_row0);
          if constexpr (SPK_PREDEC) {
            if (p.sp_mw == 1) {
              uint32_t* const slot = spk_sm + stage * SPK_WORDS;
              cp_async_16_pred(smem_u32(slot + key0_blk), p.sp_kmask + (sp_e0 + sb) * 4, sb_raw <= max_sb);
              if (blk_in_tile == 0) {
                cp_async_4(smem_u32(slot + TN), p.sp_tfull + (sp_e0 / p.sp_cap) * p.sp_tfw + (j >> 5));
              }
            }
          }
        }
        cp_async_commit();
        return;
      }
    }
    // Every tile but the walk's last lies wholly inside the codec keys and the
    // scratch: its rows sit one stride apart from a per-tile (warp-uniform)
    // base, and only the last one needs the per-key clamp.
    const bool whole = !SPARSE && (j + 1) * TN <= n_codec_keys && (j + 1) * TN - p.kv_lo <= p.pd_keys;
    const long long row_t = pd_row0 + (long long)(j * TN - p.kv_lo) * p.num_kv_heads;
    auto key_row = [&](int key) {
      if (whole) return row_t + (long long)key * p.num_kv_heads;
      if (SPARSE) {  // the listed block's packed rows (sp_cidx)
        const int kg = min(j * TN + key, n_codec_keys - 1);
        const int sb = sp_pow2 ? (kg >> sp_shift) : (kg / p.sp_bs);
        const int so = sp_pow2 ? (kg & sp_mask) : (kg % p.sp_bs);
        const int cidx = __ldg(p.sp_cidx + sp_e0 + sb);
        return pd_row0 + (long long)(sp_pow2 ? ((cidx << sp_shift) + so) : (cidx * p.sp_bs + so));
      }
      const int kg = min(min(j * TN + key, n_codec_keys - 1) - p.kv_lo, p.pd_keys - 1);  // a valid row, never garbage
      return pd_row0 + (long long)kg * p.num_kv_heads;
    };
#pragma unroll
    for (int ps = 0; ps < PASSES; ++ps) {
      const int key = ps * KEYS_PER_PASS + p_key0;
      if (KEYS_PER_PASS * PASSES > TN && key >= TN) break;
      const long long row = key_row(key);
      const int8_t* srck = p.pd_k + row * D;
      const int8_t* srcv = p.pd_v + row * D;
      const int sw = key & 7;
      const int ch0 = 2 * p_part, ch1 = 2 * p_part + 1;
      cp_async_16(kst + key * K8_ROW + (ch0 ^ sw) * 16, srck + ch0 * 16);
      cp_async_16(kst + key * K8_ROW + (ch1 ^ sw) * 16, srck + ch1 * 16);
      cp_async_16(vst + key * K8_ROW + (ch0 ^ sw) * 16, srcv + ch0 * 16);
      cp_async_16(vst + key * K8_ROW + (ch1 ^ sw) * 16, srcv + ch1 * 16);
    }
    // The per-key norms: thread `key` of the first TN threads (whole warps, so
    // the branch never diverges inside a warp).
    static_assert(TN % 32 == 0 && TN <= NTHREADS, "norm copy: whole warps, one key each");
    if (tid_ < TN) {
      const int key = tid_;
      const long long row = key_row(key);
      cp_async_4(smem_u32(ks_sm + stage * TN + key), p.pd_kn + row);
      cp_async_4(smem_u32(vf_sm + stage * TN + key), p.pd_vn + row);
      if (VFOLD_IV_SMEM) cp_async_4(smem_u32(iv_sm + stage * TN + key), p.pd_iv + row);
    }
    if constexpr (SPK_PREDEC) {
      if (p.sp_mw == 1) {
        uint32_t* const slot = spk_sm + stage * SPK_WORDS;
        if (tid_ < TN) {
          const int kk = j * TN + tid_;
          cp_async_4_pred(smem_u32(slot + tid_), p.sp_kmask + sp_e0 * p.sp_bs + min(kk, n_codec_keys - 1), kk < n_codec_keys);
        } else if (tid_ == TN) {
          cp_async_4(smem_u32(slot + TN), p.sp_tfull + (sp_e0 / p.sp_cap) * p.sp_tfw + (j >> 5));
        }
      }
    }
    cp_async_commit();
#endif
  };
  auto tma_issue = [&](int j, int stage) {
    const uint32_t bar = full_bar + 8 * stage;
    const long long tile_base = ((long long)b * p.num_kv_heads + kvh) * p.pd_vpad + (j * TN - p.kv_lo);
    constexpr uint32_t K_BYTES = TN * D;
    constexpr uint32_t N_BYTES = TN * 4;
    tma_bulk_1d(smem_u32(k_sm + stage * K_STAGE), p.pd_k + tile_base * D, K_BYTES, bar);
    tma_bulk_1d(smem_u32(v_sm + stage * V_STAGE), p.pd_v + tile_base * D, K_BYTES, bar);
    tma_bulk_1d(smem_u32(ks_sm + stage * TN), p.pd_kn + tile_base, N_BYTES, bar);
    tma_bulk_1d(smem_u32(vf_sm + stage * TN), p.pd_vn + tile_base, N_BYTES, bar);
    if (VFOLD_IV_SMEM) tma_bulk_1d(smem_u32(iv_sm + stage * TN), p.pd_iv + tile_base, N_BYTES, bar);
    mbar_arrive_expect_tx(bar, 2 * K_BYTES + (VFOLD_IV_SMEM ? 3 : 2) * N_BYTES);
  };

  // Fresh tile (bf16 K and V rows of 2D bytes): cp.async straight into the
  // swizzled ring; the wait sits at the top of the consuming iteration.
  auto fresh_issue = [&](int j, int stage) {
    const int key0 = tile_key0(j);
    const uint32_t kst = smem_u32(k_sm + stage * K_STAGE);
    const uint32_t vst = smem_u32(v_sm + stage * V_STAGE);
#pragma unroll
    for (int ps = 0; ps < PASSES; ++ps) {
      const int key = ps * KEYS_PER_PASS + p_key0;
      if (key >= TNF) break;
      const int kg = min(key0 + key, seq_len - 1);
      const int frow = max(min(kg + fresh_off, p.total_fresh - 1), 0);
      const __nv_bfloat16* fk = p.fresh_k + ((size_t)frow * p.num_kv_heads + kvh) * D;
      const __nv_bfloat16* fv = p.fresh_v + ((size_t)frow * p.num_kv_heads + kvh) * D;
      const int sw = key & 7;
#pragma unroll
      for (int i = 0; i < FRESH_CHUNKS_PER_THREAD; ++i) {
        const int ch = p_part + i * GROUPS;
        const int pch = ch ^ sw;
        cp_async_16(kst + key * BF_ROW + pch * 16, reinterpret_cast<const uint8_t*>(fk) + ch * 16);
        cp_async_16(vst + key * BF_ROW + pch * 16, reinterpret_cast<const uint8_t*>(fv) + ch * 16);
      }
    }
    cp_async_commit();
  };

  // ---- consumer bookkeeping ---------------------------------------------
  // ldmatrix lane geometry: matrix m = lane>>3, row-in-matrix rr = lane&7.
  const int lm = lane >> 3;
  const int lr = lane & 7;
  // K (non-trans): matrices {n-tile A k-lo, A k-hi, B k-lo, B k-hi}.
  const int k_row_lane = (lm >> 1) * 8 + lr;  // + np*16
  const int k_xor = (lm & 1) ^ lr;            // chunk = (2*ks) ^ k_xor
  // V (trans): matrices {keys lo / dims A, keys hi / dims A, keys lo / dims B, keys hi / dims B}.
  const int v_key_lane = (lm & 1) * 8 + lr;   // + kk*16
  const int v_xor = (lm >> 1) ^ lr;           // chunk = (2*ntp) ^ v_xor
  // s8 V (trans over dim pairs, codec): matrices = key octets 0-7, 8-15, 16-23,
  // 24-31 of one 16-dim chunk; lane row = key.
  const int v8_key_lane = lm * 8 + lr;
  const uint32_t k_sm_u32 = smem_u32(k_sm);
  const uint32_t v_sm_u32 = smem_u32(v_sm);
  const uint32_t q_sm_u32 = smem_u32(q_sm_warp);

  // ONE accumulator register file: int32 fixed-point O during the codec
  // phase, fp32 O after the one-time conversion (seam or epilogue). The bit
  // pattern is reinterpreted in place so the two views never cost two
  // register sets.
  // m-tile mt's rows (g, g+8) are o_acc[mt][.][0..1] and [2..3]; o_i is m-tile 0.
  int32_t o_acc[MT][NT_O][4];
  int32_t (&o_i)[NT_O][4] = o_acc[0];
#define O_F(nt, i) (*reinterpret_cast<float*>(&o_i[nt][i]))
#pragma unroll
  for (int mt = 0; mt < MT; ++mt)
#pragma unroll
    for (int i = 0; i < NT_O; ++i) o_acc[mt][i][0] = o_acc[mt][i][1] = o_acc[mt][i][2] = o_acc[mt][i][3] = 0;
  // Row state: m_* is the codec phase's P scale -- the exact running row max
  // under NI8_JBOUND 2, on the integer log2 grid under 0, raised a bit by each
  // flush -- and a plain fp32 max afterwards.
  // For folded rows the codes are rounded from 255 * p', whereas l
  // adds p' / vn. Only sum(p') bounds the integer product when vn > 1.
  // Move this sum with the accumulator on every lift, flush and down-move.
  float mass_r[2 * MT] = {};
  float m_r[2 * MT], l_r[2 * MT];
#pragma unroll
  for (int h = 0; h < 2 * MT; ++h) {
    m_r[h] = -1e30f;
    l_r[h] = 0.f;
  }
  float& m_g = m_r[0];
  float& m_g8 = m_r[1];
  float& l_g = l_r[0];
  float& l_g8 = l_r[1];
  // THE ROW SUM AT WHICH P IS HALVED, AND WHY IT IS NOT 2^15.
  //
  // Every firing of this guard costs a WHOLE BIT of the u8 P grid for the rest
  // of the row -- it bumps m_g, which halves every later p, so the top code
  // goes 255 -> 127 -> 63 -- and it fires exactly where the row sum is large,
  // which is diffuse attention at long context. So the constant is worth
  // choosing against the real overflow bound rather than a round number.
  //
  // The bound, stated so it can be checked rather than believed. For one
  // output column of one row, |O| <= 127 * sum_k P_k: V codes are clamped to
  // +/-127 at LUT build (turbo_attn_int8.py's `build_luts`). Each code obeys
  // BOTH P_k <= 255*p_k*(vnorm_k/vref) + 1/2 <= 255*p_k + 1/2, since vnorm_k
  // <= vref by the running bound, AND P_k <= 510*p_k, since round(x) is zero
  // below 1/2 and at most 2x above it. Summing the tighter of the two over the
  // keys accumulated at one scale gives
  //
  //     |O| <= 127 * min(255 * l + N/2, 510 * l)
  //
  // where l is the row sum and N the key count. This guard holds l <= L_FLUSH
  // before a tile and a tile adds at most TILE_N more, so the worst case is
  // 127 * (255 * (L_FLUSH + TILE_N) + N/2) and it must stay under INT32_MAX.
  // At 49152 that is 1.60e9 against 2.147e9 and it stays under for any N up to
  // about 8.7 million keys -- far past any served context, which is the margin
  // this constant is chosen for. 65536 would buy a further half bit and hold
  // only to about 362k keys, so it is rejected: a guard that depends on the
  // context never exceeding a number nobody checks is not a guard.
  // tests/kernels/test_int8_prefill_accumulator_bound.py re-derives this from
  // the source and fails if it is ever violated.
  constexpr float L_FLUSH = 49152.f;
  // THE ROW SUM A DOWN-MOVE MAY FIRE AT, AND WHY IT IS NOT L_FLUSH / 2.
  //
  // The bound above charges each key half a step of rounding slack once. A
  // down-move doubles the accumulator, and the slack with it: a code of 1 can
  // stand for p*vf as small as 1/2, and every later doubling keeps that 2x
  // overshoot. Carry the slack as E, so |O| <= 127 * (255*l + E). A key adds at
  // most min(1/2, 255*p) to E, a doubling doubles it and every other move shrinks
  // it, so E <= 255*l always, and E <= 510*L_DOWN + N/2 because the last
  // doubling fired at l <= L_DOWN. With l <= L_FLUSH + TILE_N as before:
  //
  //     |O| <= 127 * (255 * (L_FLUSH + TILE_N) + min(255 * (L_FLUSH + TILE_N),
  //                                                  510 * L_DOWN + N/2))
  //
  // At L_FLUSH / 2 the second term is the first one and the bound is past
  // INT32_MAX at any N. At 4096 it holds to about 4.5 million keys, which covers
  // the served bound tests/kernels/test_int8_prefill_accumulator_bound.py proves
  // it at; the next power of two up would not.
  constexpr float L_DOWN = 4096.f;
  // A FRESH build's P is dithered (pdither_offset), so a key's rounding slack is up to
  // one step whatever its mass, not min(1/2, 255 p): the slack is no longer a
  // multiple of l, and each doubling doubles all of it. The row sum is at least
  // 1 once the row max's key is in (p = 1 there, vref >= vn), and a doubling
  // fires only at l <= L_DOWN_FRESH, so a row doubles at most
  // log2(L_DOWN_FRESH) + 1 times and E <= N * 2 * L_DOWN_FRESH:
  //
  //     |O| <= 127 * (255 * (L_FLUSH + TILE_N) + 2 * L_DOWN_FRESH * N)
  //
  // At 8 that holds to about 270k keys per segment, which the launcher enforces
  // (turbo_attn_int8_fresh.FRESH_MAX_KEYS); the down-move keeps its early
  // firings, where a diffuse row's scale settles.
  // tests/kernels/test_int8_prefill_accumulator_bound.py re-derives it.
  constexpr float L_DOWN_FRESH = 8.f;
  constexpr float L_DOWN_EFF = NI8_FRESH ? L_DOWN_FRESH : L_DOWN;
  constexpr int LOG2_2LDOWN = 13;  // NI8_PDOWN 2's room cap, 2 * L_DOWN as a power of two
  static_assert((float)(1 << LOG2_2LDOWN) == 2.f * L_DOWN, "LOG2_2LDOWN is log2(2 * L_DOWN)");
  constexpr float MAGIC = 8388608.f;  // 2^23: x + MAGIC has round(x) in its low byte for 0 <= x < 256
  // Leave the int32 grid AND the codec column order: per 16-dim chunk the
  // codec phase holds even dims in n-tile 2ch and odd dims in 2ch+1 (lane c
  // owns dims 4c, 4c+2 | 4c+1, 4c+3); the natural bf16 order (n-tile 2ch =
  // dims 0-7, lane c owns 2c, 2c+1) is restored with quad shuffles, once.
  auto o_to_float = [&]() {
    const float o_unit = vref * p.v_unit * (1.f / 255.f);
    const int src_lo = (lane & ~3) | (c >> 1);
    const int src_hi = (lane & ~3) | (2 + (c >> 1));
    const bool odd = (c & 1) != 0;
#pragma unroll
    for (int mt = 0; mt < MT; ++mt) {
    int32_t (&o_i)[NT_O][4] = o_acc[mt];
#pragma unroll
    for (int ch = 0; ch < NT_O / 2; ++ch) {
      float e[4], o[4];
#pragma unroll
      for (int i = 0; i < 4; ++i) {
        e[i] = (float)o_i[2 * ch][i] * o_unit;
        o[i] = (float)o_i[2 * ch + 1][i] * o_unit;
      }
      float a[4], b[4];
#pragma unroll
      for (int i = 0; i < 4; i += 2) {  // i = 0: row g (regs 0,1); i = 2: row g+8 (regs 2,3)
        const float e0l = __shfl_sync(0xffffffffu, e[i], src_lo), e1l = __shfl_sync(0xffffffffu, e[i + 1], src_lo);
        const float o0l = __shfl_sync(0xffffffffu, o[i], src_lo), o1l = __shfl_sync(0xffffffffu, o[i + 1], src_lo);
        const float e0h = __shfl_sync(0xffffffffu, e[i], src_hi), e1h = __shfl_sync(0xffffffffu, e[i + 1], src_hi);
        const float o0h = __shfl_sync(0xffffffffu, o[i], src_hi), o1h = __shfl_sync(0xffffffffu, o[i + 1], src_hi);
        a[i] = odd ? e1l : e0l;      // dim 2c      (= 4c' + 0/2)
        a[i + 1] = odd ? o1l : o0l;  // dim 2c + 1  (= 4c' + 1/3)
        b[i] = odd ? e1h : e0h;      // dim 8 + 2c
        b[i + 1] = odd ? o1h : o0h;  // dim 9 + 2c
      }
#pragma unroll
      for (int i = 0; i < 4; ++i) {
        o_i[2 * ch][i] = __float_as_int(a[i]);
        o_i[2 * ch + 1][i] = __float_as_int(b[i]);
      }
    }
    }  // m-tiles
  };

#if NI8_FRESH
  // Back from the rotated basis V was quantised in: O <- O H / sqrt(D), per
  // row, on the natural-order fp32 O that o_to_float leaves. Dim
  // nt * 8 + 2c + j: bit 0 is the register pair, bits 1-2 the quad lane c,
  // the rest the n-tile; the transform is a product over index bits, so each
  // bit is butterflied once wherever it lives.
  auto o_unrotate = [&]() {
    constexpr float ROW_NORM = 1.f / (D == 128 ? 11.313708498984761f : 16.f);
#pragma unroll
    for (int r = 0; r < 4; r += 2) {
      float x[2 * NT_O];
#pragma unroll
      for (int nt = 0; nt < NT_O; ++nt) {
        x[2 * nt] = O_F(nt, r);
        x[2 * nt + 1] = O_F(nt, r + 1);
      }
      fwht_regs<2 * NT_O>(x);
      fwht_lanes<2 * NT_O, 4>(x, 0xffffffffu);
#pragma unroll
      for (int nt = 0; nt < NT_O; ++nt) {
        O_F(nt, r) = x[2 * nt] * ROW_NORM;
        O_F(nt, r + 1) = x[2 * nt + 1] * ROW_NORM;
      }
    }
  };
#endif

  unsigned long long prof_t[8] = {0, 0, 0, 0, 0, 0, 0, 0};
  long long prof_last = NI8_PROFILE ? clock64() : 0;
  auto prof_mark = [&](int slot) {
    if (NI8_PROFILE) {
      const long long now = clock64();
      prof_t[slot] += (unsigned long long)(now - prof_last);
      prof_last = now;
    }
  };
  // ---- prologue: tile 0 decoded into stage 0, tile 1's bytes and tile 2's
  // pages in flight ---------------------------------------------------------
  const int n_tiles = t_end;  // exclusive end of this CTA's slice; tiles run j = t_begin .. n_tiles-1
  // Tile j lives in stage j % STAGES (the pre-decoded ring hands it over
  // through the stage's FULL / EMPTY mbarriers, see ring_issue).
  auto issue_tile = [&](int j) {
    if (j >= n_tiles) {
      cp_async_commit();
    } else if (j < n_codec) {
      predec_issue(j, j % STAGES);
    } else if (!NI8_CODEC_ONLY) {
      fresh_issue(j, j % STAGES);
    } else {
      cp_async_commit();
    }
  };
  // RINGN: a tile's copies arrive on its stage's FULL barrier; nothing is issued
  // past the slice, so every FULL phase is consumed exactly once.
  auto ring_issue = [&](int j) {
    if (j < n_tiles) {
      issue_tile(j);
      mbar_cp_async_arrive(full_bar + 8 * (j % STAGES));
    }
  };
  if (RINGN) {
#pragma unroll
    for (int i = 0; i < STAGES - 1; ++i) {
      if (use_tma) {
        if (tid == 0 && t_begin + i < n_tiles) tma_issue(t_begin + i, (t_begin + i) % STAGES);
      } else {
        ring_issue(t_begin + i);
      }
    }
  } else if (t_begin < n_tiles) {
    if (NI8_PREDEC && t_begin < n_codec) {
      predec_issue(t_begin, t_begin & 1);
    } else if (t_begin < n_codec) {
      prefetch_pages(t_begin);
      if (!luts_staged) {
        if (!(NI8_ABLATE & 2048)) stage_luts();
        luts_staged = true;
      }
      load_raw();
      __syncthreads();  // tables visible before the first decode
      if (t_begin + 1 < n_codec) prefetch_pages(t_begin + 1);
      decode_store(t_begin & 1);
      ring_store(t_begin, t_begin & 1);
      if (t_begin + 1 < n_codec) load_raw();
      if (t_begin + 2 < n_codec) prefetch_pages(t_begin + 2);
    } else if (!NI8_CODEC_ONLY) {
      fresh_issue(t_begin, t_begin & 1);
    }
  }

  // Running V-norm bound (NI8_VREF): lift vref to a power of two above this
  // tile's max norm, shifting O exactly (rare after the first tiles). Keys
  // behind every row's window do not lift it. Under NI8_VFOLD this runs before
  // score conversion so lvref = log2(vref) is current when log2(vn / vref) is
  // folded in; otherwise it runs in the softmax chain.
  auto update_vref = [&](int stage, int key0) {
    if constexpr (ROW_FOLD) return;
    const float* vfs = vf_sm + stage * TN;
    const bool lo_tile = key0 < lo_warp_min;
#if NI8_VFOLD && !NI8_FRESH
    float tv = -1e30f;
#pragma unroll
    for (int nt = 0; nt < NT_S; ++nt) {
      float2 vn2 = *reinterpret_cast<const float2*>(vfs + nt * 8 + 2 * c);
      if (lo_tile) {
        if (key0 + nt * 8 + 2 * c < lo_warp_min) vn2.x = -1e30f;
        if (key0 + nt * 8 + 2 * c + 1 < lo_warp_min) vn2.y = -1e30f;
      }
      tv = fmaxf(tv, fmaxf(vn2.x, vn2.y));
    }
    if (__any_sync(0xffffffffu, tv > lvref) || vref == 0.f) {
      tv = fmaxf(tv, __shfl_xor_sync(0xffffffffu, tv, 1));
      tv = fmaxf(tv, __shfl_xor_sync(0xffffffffu, tv, 2));
      const float new_lv = ceilf(fmaxf(tv, -59.7947057f));
      if (vref > 0.f) {
        const int k = min((int)(new_lv - lvref), 31);
#pragma unroll
        for (int mt = 0; mt < MT; ++mt)
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_acc[mt][nt][0] >>= k; o_acc[mt][nt][1] >>= k; o_acc[mt][nt][2] >>= k; o_acc[mt][nt][3] >>= k;
          }
      }
      lvref = new_lv;
      vref = exp2f(lvref);
    }
#else
    float tv = 0.f;
#pragma unroll
    for (int nt = 0; nt < NT_S; ++nt) {
      float2 vn2 = *reinterpret_cast<const float2*>(vfs + nt * 8 + 2 * c);
      if (lo_tile) {
        if (key0 + nt * 8 + 2 * c < lo_warp_min) vn2.x = 0.f;
        if (key0 + nt * 8 + 2 * c + 1 < lo_warp_min) vn2.y = 0.f;
      }
      tv = fmaxf(tv, fmaxf(vn2.x, vn2.y));
    }
    if (__any_sync(0xffffffffu, tv > vref)) {
      tv = fmaxf(tv, __shfl_xor_sync(0xffffffffu, tv, 1));
      tv = fmaxf(tv, __shfl_xor_sync(0xffffffffu, tv, 2));
      const float nref = exp2f(ceilf(log2f(fmaxf(tv, 1e-30f))));
      if (vref > 0.f) {
        const int k = min((int)rintf(log2f(nref / vref)), 31);
#pragma unroll
        for (int mt = 0; mt < MT; ++mt)
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_acc[mt][nt][0] >>= k; o_acc[mt][nt][1] >>= k; o_acc[mt][nt][2] >>= k; o_acc[mt][nt][3] >>= k;
          }
      }
      vref = nref;
      inv_vref = 255.f / vref;
    }
#endif
  };

#if NI8_PREDEC
  // ---- the codec tile's pieces (scores, mask + row max, softmax) ----
  // Q.K^T and P.V share ni8_qk_codec_tile / ni8_pv_codec_tile across both
  // builds. The pre-decoded build's mainloop calls these lambdas for the
  // softmax chain; the in-loop build keeps the same softmax arithmetic inline
  // because ptxas schedules them differently and each build is faster in its
  // own (docs/records/predec-transposed-v.md); both are torch.equal to the
  // other's output.
  // -- int32 scores -> fp32 log2-domain scores (+ score modifiers) --
  auto score_codec = [&](int j, int stage, const int32_t (&s_acc_m)[MT][NT_S][4], float (&sc_m)[MT][NT_S][4]) {
    const float* kss = ks_sm + stage * TN;
    // int32 -> fp32: the accumulators are already biased (I2F_BIAS).
#pragma unroll
    for (int nt = 0; nt < NT_S; ++nt) {
      const float2 kpair = *reinterpret_cast<const float2*>(kss + nt * 8 + 2 * c);
#if NI8_FRESH || (NI8_VFOLD && !NI8_SOFTCAP)
      // + log2(vn / vref) per key (see lvref), in the addend the conversion already takes.
      const float2 lvp = *reinterpret_cast<const float2*>(vf_sm + stage * TN + nt * 8 + 2 * c);
      const float lvx = lvp.x - lvref, lvy = lvp.y - lvref;
#endif
#pragma unroll
      for (int mt = 0; mt < MT; ++mt) {
      const int32_t (&s_acc)[NT_S][4] = s_acc_m[mt];
      float (&sc)[NT_S][4] = sc_m[mt];
      const float sx_g = qs_r[2 * mt] * kpair.x, sy_g = qs_r[2 * mt] * kpair.y;
      const float sx_g8 = qs_r[2 * mt + 1] * kpair.x, sy_g8 = qs_r[2 * mt + 1] * kpair.y;
#if NI8_FRESH || (NI8_VFOLD && !NI8_SOFTCAP)
      sc[nt][0] = fmaf(__int_as_float(s_acc[nt][0]), sx_g, fmaf(-I2F_MAGIC, sx_g, lvx));
      sc[nt][1] = fmaf(__int_as_float(s_acc[nt][1]), sy_g, fmaf(-I2F_MAGIC, sy_g, lvy));
      sc[nt][2] = fmaf(__int_as_float(s_acc[nt][2]), sx_g8, fmaf(-I2F_MAGIC, sx_g8, lvx));
      sc[nt][3] = fmaf(__int_as_float(s_acc[nt][3]), sy_g8, fmaf(-I2F_MAGIC, sy_g8, lvy));
#else
      sc[nt][0] = fmaf(__int_as_float(s_acc[nt][0]), sx_g, -I2F_MAGIC * sx_g);
      sc[nt][1] = fmaf(__int_as_float(s_acc[nt][1]), sy_g, -I2F_MAGIC * sy_g);
      sc[nt][2] = fmaf(__int_as_float(s_acc[nt][2]), sx_g8, -I2F_MAGIC * sx_g8);
      sc[nt][3] = fmaf(__int_as_float(s_acc[nt][3]), sy_g8, -I2F_MAGIC * sy_g8);
#endif
      }  // m-tiles
    }
#pragma unroll
    for (int mt = 0; mt < MT; ++mt) {
      if (RB_MMA) rel_bias_mma(sc_m[mt], tile_key0(j), mt);
      else score_mod(std::integral_constant<int, NT_S>{}, sc_m[mt], tile_key0(j), mt);
    }
#if NI8_VFOLD && !NI8_FRESH && NI8_SOFTCAP
#pragma unroll
    for (int nt = 0; nt < NT_S; ++nt) {
      const float2 lvp = *reinterpret_cast<const float2*>(vf_sm + stage * TN + nt * 8 + 2 * c);
      const float lvx = lvp.x - lvref, lvy = lvp.y - lvref;
#pragma unroll
      for (int mt = 0; mt < MT; ++mt) {
        sc_m[mt][nt][0] += lvx;
        sc_m[mt][nt][1] += lvy;
        sc_m[mt][nt][2] += lvx;
        sc_m[mt][nt][3] += lvy;
      }
    }
#endif
  };
  // -- mask (only tiles that touch the diagonal or the codec/fresh seam) and the row max --
  auto mask_max = [&](int j, bool fresh, float (&sc_m)[MT][NT_S][4], float (&mx_r)[2 * MT]) {
    // -- mask: only tiles that touch the diagonal or the codec/fresh seam ---
    const int key0 = tile_key0(j);
    const int key_end = fresh ? n_keys : n_codec_keys;  // exclusive, keys past it are masked
    const int tn_cur = fresh ? TNF : TN;
    const bool anc_tile = has_anc && (key0 + tn_cur) > block_lo;
    const uint32_t* const spk = SPK_PREDEC ? (spk_sm + (RINGN ? (j % STAGES) : (j & 1)) * SPK_WORDS) : nullptr;
    const bool spk_on = SPK_PREDEC && p.sp_mw == 1;
    const bool need_mask = SPARSE ? !(NI8_ABLATE & 8192) && !(((spk_on ? spk[TN] : __ldg(p.sp_tfull + (sp_e0 / p.sp_cap) * p.sp_tfw + (j >> 5))) >> (j & 31)) & 1u)
                                  : ((key0 + tn_cur - 1) > lim_warp_min || key0 < lo_warp_max || (key0 + tn_cur) > key_end || anc_tile);
    if (SPARSE && need_mask && p.sp_mw == 1) {
      // One visibility word per key, shared by every row this thread holds.
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        uint2 w;
        if (spk_on) {
          w = *reinterpret_cast<const uint2*>(spk + nt * 8 + 2 * c);
        } else {
          const int key = key0 + nt * 8 + 2 * c;
          const uint32_t* wk = p.sp_kmask + sp_e0 * p.sp_bs + key;
          w = key + 1 < key_end ? __ldg(reinterpret_cast<const uint2*>(wk))
                                : make_uint2(key < key_end ? __ldg(wk) : 0u, 0u);
        }
#pragma unroll
        for (int mt = 0; mt < MT; ++mt) {
          float (&sc)[NT_S][4] = sc_m[mt];
          const int bg = node_r[2 * mt] - sp_tok0, bg8 = node_r[2 * mt + 1] - sp_tok0;
          if (!((w.x >> bg) & 1u)) sc[nt][0] = -1e30f;
          if (!((w.y >> bg) & 1u)) sc[nt][1] = -1e30f;
          if (!((w.x >> bg8) & 1u)) sc[nt][2] = -1e30f;
          if (!((w.y >> bg8) & 1u)) sc[nt][3] = -1e30f;
        }
      }
    } else if (need_mask) {
      auto hidden = [&](int key, int lim, int lo, int node) {
        if (SPARSE) {  // the key's visibility word (ni8_sparse_tiles_kernel)
          if (key >= key_end) return true;
          const int bit = node - sp_tok0;
          return ((__ldg(p.sp_kmask + (sp_e0 * p.sp_bs + key) * p.sp_mw + (bit >> 5)) >> (bit & 31)) & 1u) == 0u;
        }
        if (key > lim || key < lo || key >= key_end) return true;
        if (anc_tile && key >= block_lo) {
          const int kidx = key - block_lo;
          return kidx >= p.ancestor_m || p.ancestor[(size_t)b * p.ancestor_seq_stride + node * p.ancestor_m + kidx] == 0;
        }
        return false;
      };
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        const int key = key0 + nt * 8 + 2 * c;
#pragma unroll
        for (int mt = 0; mt < MT; ++mt) {
          float (&sc)[NT_S][4] = sc_m[mt];
          const int lim_g = lim_r[2 * mt], lo_g = lo_r[2 * mt], node_g = node_r[2 * mt];
          const int lim_g8 = lim_r[2 * mt + 1], lo_g8 = lo_r[2 * mt + 1], node_g8 = node_r[2 * mt + 1];
          if (hidden(key, lim_g, lo_g, node_g)) sc[nt][0] = -1e30f;
          if (hidden(key + 1, lim_g, lo_g, node_g)) sc[nt][1] = -1e30f;
          if (hidden(key, lim_g8, lo_g8, node_g8)) sc[nt][2] = -1e30f;
          if (hidden(key + 1, lim_g8, lo_g8, node_g8)) sc[nt][3] = -1e30f;
        }
      }
    }
#pragma unroll
    for (int mt = 0; mt < MT; ++mt) {
      const float (&sc)[NT_S][4] = sc_m[mt];
      float& mx_g = mx_r[2 * mt];
      float& mx_g8 = mx_r[2 * mt + 1];
      mx_g = sc[0][0];
      mx_g8 = sc[0][2];
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        mx_g = fmaxf(mx_g, fmaxf(sc[nt][0], sc[nt][1]));
        mx_g8 = fmaxf(mx_g8, fmaxf(sc[nt][2], sc[nt][3]));
      }
    }
#pragma unroll
    for (int h = 0; h < 2 * MT; ++h) {
      mx_r[h] = fmaxf(mx_r[h], __shfl_xor_sync(0xffffffffu, mx_r[h], 1));
      mx_r[h] = fmaxf(mx_r[h], __shfl_xor_sync(0xffffffffu, mx_r[h], 2));
    }
  };
  // -- codec phase: exact-max or integer-grid lift, exact rescale (lever 9 + 11), u8 P --
  auto softmax_codec = [&](bool first, int stage, int key0, const float (&sc_m)[MT][NT_S][4], const float (&mx_r)[2 * MT],
                           uint32_t (&pa_m)[MT][KSTEPS_PV8][4]) {
    const float* vfs = vf_sm + stage * TN;
    // The flush guard below is a bound on the ROW sum, but each lane of a
    // quad holds only the quarter of it summed over its own keys (the quad
    // reduction is the epilogue's). Gated on the partial, a row could reach
    // four times the sum the bound is proved for, and the four lanes of one
    // row could flush on different tiles and quantise P at different scales
    // into one MMA. So the guard reads the quad sum. A row sum above L_FLUSH
    // needs some lane's partial above a quarter of it, so one warp vote
    // decides the common case and the two shuffles run only when one might
    // fire; the vote and the shuffles are warp-uniform, taken by every lane.
    float lq_r[2 * MT];
    if constexpr (TILE_MASS) {
#pragma unroll
      for (int h = 0; h < 2 * MT; ++h) lq_r[h] = mass_r[h];
    } else {
      const auto& guard_r = ROW_FOLD ? mass_r : l_r;
      float l_max = guard_r[0];
#pragma unroll
      for (int h = 0; h < 2 * MT; ++h) {
        lq_r[h] = 0.f;
        if (h > 0) l_max = fmaxf(l_max, guard_r[h]);
      }
      if (NI8_PDOWN == 2 || __any_sync(0xffffffffu, l_max > 0.25f * (NI8_PDOWN ? L_DOWN_EFF : L_FLUSH))) {
#pragma unroll
        for (int h = 0; h < 2 * MT; ++h) {
          lq_r[h] = guard_r[h] + __shfl_xor_sync(0xffffffffu, guard_r[h], 1);
          lq_r[h] += __shfl_xor_sync(0xffffffffu, lq_r[h], 2);
        }
      }
    }
    // Each m-tile's rows lift, flush or move down on their own.
#pragma unroll
    for (int mt = 0; mt < MT; ++mt) {
    int32_t (&o_i)[NT_O][4] = o_acc[mt];
    float& m_g = m_r[2 * mt];
    float& m_g8 = m_r[2 * mt + 1];
    float& l_g = l_r[2 * mt];
    float& l_g8 = l_r[2 * mt + 1];
    const float mx_g = mx_r[2 * mt], mx_g8 = mx_r[2 * mt + 1];
    const float lq_g = lq_r[2 * mt], lq_g8 = lq_r[2 * mt + 1];
    // At the first tile of each walk both sums and O are still zero.
    // A Q31 rescale of all O registers would leave them unchanged.
    if (SEED_FIRST_MAX && first) {
      m_g = fmaxf(m_g, mx_g);
      m_g8 = fmaxf(m_g8, mx_g8);
    }
    if (SKIP_ZERO_LIFT && first) {
      m_g = fmaxf(m_g, mx_g);
      m_g8 = fmaxf(m_g8, mx_g8);
    } else {
      if (NI8_JBOUND == 2 && mx_g > m_g) {
        // EXACT row max, no integer grid. The ceil exists only to make the
        // rescale a shift; a Q31 multiply lifts that constraint at an event
        // that already touches every O register, so it needs no new reduction
        // and no per-tile state.
        const float r = exp2f(fmaxf(m_g - mx_g, -126.f));
        // The clamp is on the INTEGER. A lift small enough that exp2f returns
        // 1.0f puts the product at exactly 2^31, and no fp32 constant below
        // that exists nearer than 2^31 - 128: the literal 2147483647.f IS 2^31,
        // and (int)2^31 is INT_MIN, which would make rescale_q31 negate the
        // accumulator. min() on the converted value keeps it at INT32_MAX.
        const uint32_t num = min((uint32_t)fmaf(r, 2147483648.f, 0.5f), 0x7fffffffu);
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) {
          o_i[nt][0] = rescale_q31(o_i[nt][0], num);
          o_i[nt][1] = rescale_q31(o_i[nt][1], num);
        }
        l_g *= r;
        if constexpr (ROW_FOLD) mass_r[2 * mt] *= r;
        m_g = mx_g;
      } else if (mx_g > m_g) {
        const float mq = ceilf(mx_g);
        // `l` takes the TRUE delta and only the SHIFT is clamped. They are not
        // the same number: a lift past 31 bits shifts the accumulator to zero,
        // which is RIGHT -- everything in it is negligible at the new scale --
        // but scaling `l` by the clamped count would leave the row sum 2^(d-31)
        // too large and the row silently wrong.
        const float d = mq - m_g;
        const int k = min((int)fminf(d, 31.f), 31);
        l_g *= exp2f(fmaxf(-d, -126.f));
        if constexpr (ROW_FOLD) mass_r[2 * mt] *= exp2f(fmaxf(-d, -126.f));
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) { o_i[nt][0] >>= k; o_i[nt][1] >>= k; }
        m_g = mq;
      } else if (lq_g > L_FLUSH) {
        l_g *= 0.5f;
        if constexpr (ROW_FOLD) mass_r[2 * mt] *= 0.5f;
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) { o_i[nt][0] >>= 1; o_i[nt][1] >>= 1; }
        m_g += 1.f;
      } else if (NI8_PDOWN == 1 && mx_g <= m_g - 1.f && lq_g <= L_DOWN_EFF) {
        // This tile reaches at most half the grid the row scale offers and the
        // accumulator has room to be doubled: quantise it one bit finer. The
        // left shift is exact, and the condition keeps p <= 1 for every key of
        // the tile at the new scale. The gate reads the QUAD sum for the same
        // reason the flush does: on a lane's partial the four lanes of a row
        // move on different tiles and feed P at mixed scales into one MMA.
        l_g += l_g;
        if constexpr (ROW_FOLD) mass_r[2 * mt] += mass_r[2 * mt];
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) {
          o_i[nt][0] = shl1(o_i[nt][0]);
          o_i[nt][1] = shl1(o_i[nt][1]);
        }
        m_g -= 1.f;
      } else if (NI8_PDOWN == 2 && m_g - mx_g >= 2.f && lq_g <= L_DOWN && mx_g > -1e29f) {
        // The deficit less one bit, in one rewrite. The gate is exactly
        // pdown_deficit_bits > 0, so it is computed only for a tile that moves.
        // The shift is exact and 2^kd is an exact fp32 power of two.
        const int kd_g = pdown_deficit_bits<LOG2_2LDOWN>(m_g, mx_g, lq_g);
        l_g *= __int_as_float((127 + kd_g) << 23);
        if constexpr (ROW_FOLD) mass_r[2 * mt] *= __int_as_float((127 + kd_g) << 23);
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) {
          o_i[nt][0] = shlk(o_i[nt][0], kd_g);
          o_i[nt][1] = shlk(o_i[nt][1], kd_g);
        }
        m_g -= (float)kd_g;
      }
      if (NI8_JBOUND == 2 && mx_g8 > m_g8) {
        const float r = exp2f(fmaxf(m_g8 - mx_g8, -126.f));
        const uint32_t num = min((uint32_t)fmaf(r, 2147483648.f, 0.5f), 0x7fffffffu);
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) {
          o_i[nt][2] = rescale_q31(o_i[nt][2], num);
          o_i[nt][3] = rescale_q31(o_i[nt][3], num);
        }
        l_g8 *= r;
        if constexpr (ROW_FOLD) mass_r[2 * mt + 1] *= r;
        m_g8 = mx_g8;
      } else if (mx_g8 > m_g8) {
        const float mq = ceilf(mx_g8);
        const float d = mq - m_g8;
        const int k = min((int)fminf(d, 31.f), 31);
        l_g8 *= exp2f(fmaxf(-d, -126.f));
        if constexpr (ROW_FOLD) mass_r[2 * mt + 1] *= exp2f(fmaxf(-d, -126.f));
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) { o_i[nt][2] >>= k; o_i[nt][3] >>= k; }
        m_g8 = mq;
      } else if (lq_g8 > L_FLUSH) {
        l_g8 *= 0.5f;
        if constexpr (ROW_FOLD) mass_r[2 * mt + 1] *= 0.5f;
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) { o_i[nt][2] >>= 1; o_i[nt][3] >>= 1; }
        m_g8 += 1.f;
      } else if (NI8_PDOWN == 1 && mx_g8 <= m_g8 - 1.f && lq_g8 <= L_DOWN_EFF) {
        l_g8 += l_g8;
        if constexpr (ROW_FOLD) mass_r[2 * mt + 1] += mass_r[2 * mt + 1];
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) {
          o_i[nt][2] = shl1(o_i[nt][2]);
          o_i[nt][3] = shl1(o_i[nt][3]);
        }
        m_g8 -= 1.f;
      } else if (NI8_PDOWN == 2 && m_g8 - mx_g8 >= 2.f && lq_g8 <= L_DOWN && mx_g8 > -1e29f) {
        // The deficit less one bit, in one rewrite. The gate is exactly
        // pdown_deficit_bits > 0, so it is computed only for a tile that moves.
        // The shift is exact and 2^kd is an exact fp32 power of two.
        const int kd_g8 = pdown_deficit_bits<LOG2_2LDOWN>(m_g8, mx_g8, lq_g8);
        l_g8 *= __int_as_float((127 + kd_g8) << 23);
        if constexpr (ROW_FOLD) mass_r[2 * mt + 1] *= __int_as_float((127 + kd_g8) << 23);
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) {
          o_i[nt][2] = shlk(o_i[nt][2], kd_g8);
          o_i[nt][3] = shlk(o_i[nt][3], kd_g8);
        }
        m_g8 -= (float)kd_g8;
      }
    }
    if constexpr (TILE_MASS) {
      // Every visible score s in this tile satisfies s <= mx <= m after
      // the move. Hence sum(exp2(s - m)) <= TN * exp2(mx - m) <= TN.
      // Gains on old terms are nonnegative, so rescaling this bound as
      // above preserves it across lifts, flushes and down-moves. The
      // maximum is after masking and shared by all four lanes. This can
      // delay a down-move but never admits one past the integer bound.
      mass_r[2 * mt] += TN * exp2f(mx_g - m_g);
      mass_r[2 * mt + 1] += TN * exp2f(mx_g8 - m_g8);
    }
    }  // m-tiles
    // Running V-norm bound (when not score-folded; score-folded lifts before score_codec).
    if (!NI8_VFOLD && NI8_VREF && !(NI8_ABLATE & 4096)) update_vref(stage, key0);
#pragma unroll
    for (int nt = 0; nt < NT_S; ++nt) {
#if NI8_FRESH || NI8_VFOLD
      // The V scale is in the score (lvref): P is 255 p'; the row sum takes vref / vn.
      float2 vf = make_float2(255.f, 255.f);
      float2 iv;
      if constexpr (VFOLD_IV_EXP) {
        const float2 lv = *reinterpret_cast<const float2*>(vf_sm + stage * TN + nt * 8 + 2 * c);
        iv = make_float2(exp2f(lvref - lv.x), exp2f(lvref - lv.y));
      } else {
        iv = VFOLD_IV_SMEM
            ? *reinterpret_cast<const float2*>(iv_sm + stage * TN + nt * 8 + 2 * c)
            : __ldg(reinterpret_cast<const float2*>(
                p.pd_iv + ((long long)b * p.num_kv_heads + kvh) * p.pd_vpad + (key0 - p.kv_lo) + nt * 8 + 2 * c));
        iv.x *= vref;
        iv.y *= vref;
      }
#else
      float2 vf = *reinterpret_cast<const float2*>(vfs + nt * 8 + 2 * c);
      vf.x *= inv_vref;
      vf.y *= inv_vref;
#endif
      // The key's norm scales every m-tile's P.
#pragma unroll
      for (int mt = 0; mt < MT; ++mt) {
      const float (&sc)[NT_S][4] = sc_m[mt];
      uint32_t (&pa)[KSTEPS_PV8][4] = pa_m[mt];
      const float m_g = m_r[2 * mt], m_g8 = m_r[2 * mt + 1];
      float& l_g = l_r[2 * mt];
      float& l_g8 = l_r[2 * mt + 1];
      const float p0 = (NI8_ABLATE & 2) ? fmaxf(sc[nt][0] - m_g + 1.f, 0.f) : exp2f(sc[nt][0] - m_g);
      const float p1 = (NI8_ABLATE & 2) ? fmaxf(sc[nt][1] - m_g + 1.f, 0.f) : exp2f(sc[nt][1] - m_g);
      const float p2 = (NI8_ABLATE & 2) ? fmaxf(sc[nt][2] - m_g8 + 1.f, 0.f) : exp2f(sc[nt][2] - m_g8);
      const float p3 = (NI8_ABLATE & 2) ? fmaxf(sc[nt][3] - m_g8 + 1.f, 0.f) : exp2f(sc[nt][3] - m_g8);
      // u8 P = round(p * vf) via the 2^23 trick: the byte sits in bits 0-7.
#if NI8_FRESH
      // Dithered (pdither_offset): floor(p * vf + d). The offset is added before
      // MAGIC, whose own ulp is 1, and the sum is clamped at 0 first: a value
      // in (-1/2, 0) plus 2^23 lands in the binade below, whose low byte is
      // 0xFF. p * vf <= 255 keeps it under 255.5.
      const int kk = key0 + nt * 8 + 2 * c;
      const uint32_t pd_row_g = pd_row_r[2 * mt], pd_row_g8 = pd_row_r[2 * mt + 1];
      const uint32_t u0 = __float_as_uint(fmaxf(fmaf(p0, vf.x, pdither_offset(pd_row_g, kk)), 0.f) + MAGIC);
      const uint32_t u1 = __float_as_uint(fmaxf(fmaf(p1, vf.y, pdither_offset(pd_row_g, kk + 1)), 0.f) + MAGIC);
      const uint32_t u2 = __float_as_uint(fmaxf(fmaf(p2, vf.x, pdither_offset(pd_row_g8, kk)), 0.f) + MAGIC);
      const uint32_t u3 = __float_as_uint(fmaxf(fmaf(p3, vf.y, pdither_offset(pd_row_g8, kk + 1)), 0.f) + MAGIC);
#else
      const uint32_t u0 = __float_as_uint(fmaf(p0, vf.x, MAGIC));
      const uint32_t u1 = __float_as_uint(fmaf(p1, vf.y, MAGIC));
      const uint32_t u2 = __float_as_uint(fmaf(p2, vf.x, MAGIC));
      const uint32_t u3 = __float_as_uint(fmaf(p3, vf.y, MAGIC));
#endif
#if NI8_FRESH || NI8_VFOLD
      l_g = fmaf(p0, iv.x, fmaf(p1, iv.y, l_g));
      if constexpr (ROW_FOLD && !TILE_MASS) mass_r[2 * mt] += p0 + p1;
      l_g8 = fmaf(p2, iv.x, fmaf(p3, iv.y, l_g8));
      if constexpr (ROW_FOLD && !TILE_MASS) mass_r[2 * mt + 1] += p2 + p3;
#else
      l_g += p0 + p1;
      l_g8 += p2 + p3;
#endif
      // slots: n-tile nt covers slots 4c+{0,1} (nt even) or 4c+{2,3} (nt odd) of block nt/2 -> k-step nt/4
      const int ks8 = nt >> 2;
      const int half = ((nt >> 1) & 1) * 2;  // a-frag regs {0,1} for slots 0-15, {2,3} for 16-31
      if ((nt & 1) == 0) {
        pa[ks8][half] = __byte_perm(u0, u1, 0x0040);       // bytes: key 2c, key 2c+1 (slots 4c, 4c+1)
        pa[ks8][half + 1] = __byte_perm(u2, u3, 0x0040);
      } else {
        pa[ks8][half] = __byte_perm(pa[ks8][half], __byte_perm(u0, u1, 0x0040), 0x5410);  // + slots 4c+2, 4c+3
        pa[ks8][half + 1] = __byte_perm(pa[ks8][half + 1], __byte_perm(u2, u3, 0x0040), 0x5410);
      }
      }  // m-tiles
    }
  };
#endif
#if NI8_RING
  // The producer's ring rewrite lives in a second copy of the mainloop, run
  // only by a CTA whose walk reaches the window (a split's last tiles): every
  // other CTA runs a producer with no ring code in it, the ring-less build's.
  const bool ring_live = (long long)t_end * TN > (long long)seq_len - p.ring_w;
  auto mainloop = [&](auto ring_tag) {
    constexpr bool RING_ON = decltype(ring_tag)::value;
#endif
  for (int j = t_begin; j < n_tiles; ++j) {
    const int stage = RINGN ? j % STAGES : j & 1;
    const bool fresh = j >= n_codec;
    prof_mark(5);  // loop overhead / previous PV tail
    if (RINGN) {
      mbar_wait(full_bar + 8 * stage, (full_ph >> stage) & 1u);  // every thread's copies of tile j landed
      full_ph ^= 1u << stage;
    } else {
      cp_async_wait_all();  // fresh tiles: land the previous issue
      __syncthreads();  // stage j complete for everyone; stage j^1 released by everyone
    }
    prof_mark(0);  // barrier wait
    // Producer work for tile j+1 (and the loads for j+2, pages for j+3).
    // Two stages: odd warps produce BEFORE consuming tile j, even warps AFTER,
    // so at any moment half the warps feed the tensor pipe while the other
    // half decode on the ALU/smem pipes (lever 6 at the producer level); the
    // barrier above re-aligns them once per tile. The pre-decoded ring: every
    // warp refills at the END of tile j, once all warps are done with tile
    // j-1 (EMPTY), which gives a slow warp a whole tile of slack there and the
    // copy STAGES - 2 tiles to land before its FULL wait. (Refilling after
    // Q.K, or keeping the odd/even producer offset, measured slower.)
    auto produce_next = [&]() {
      if (RINGN) {
        if (j + STAGES - 1 < n_tiles) {
          const int s2 = (j + STAGES - 1) % STAGES;  // tile j-1's stage
          if (use_tma) {
            if (tid == 0) {
              mbar_wait(empty_bar + 8 * s2, ((empty_ph >> s2) & 1u) ^ 1u);
              prof_mark(7);  // EMPTY wait (the issue itself lands in slot 1)
              tma_issue(j + STAGES - 1, s2);
            }
          } else {
            mbar_wait(empty_bar + 8 * s2, ((empty_ph >> s2) & 1u) ^ 1u);
            prof_mark(7);  // EMPTY wait (the issue itself lands in slot 1)
            ring_issue(j + STAGES - 1);
          }
        }
      } else if (j + 1 < n_tiles) {
        if (NI8_PREDEC && j + 1 < n_codec) {
          predec_issue(j + 1, stage ^ 1);
        } else if (j + 1 < n_codec) {
          decode_store(stage ^ 1);           // tile j+1: bytes loaded one iteration ago
#if NI8_RING
          if constexpr (RING_ON) ring_store(j + 1, stage ^ 1);
#endif
          if (j + 2 < n_codec) load_raw();   // tile j+2: pages resolved one iteration ago
          if (j + 3 < n_codec) prefetch_pages(j + 3);
        } else if (!NI8_CODEC_ONLY) {
          fresh_issue(j + 1, stage ^ 1);
        }
      }
    };
    const bool produce_first = !RINGN && (NI8_PHASE ? ((warp >> (NWARPS >= 8 ? 2 : 1)) & 1) != 0 : (warp & 1) != 0);
    if (produce_first) { produce_next(); prof_mark(1); }
    // -- S = Q K^T ------------------------------------------------------------
    float sc_m[MT][NT_S][4];
    float (&sc)[NT_S][4] = sc_m[0];
    const uint32_t kbase = k_sm_u32 + stage * K_STAGE;
#if NI8_PREDEC
    if (!fresh) {
      int32_t s_acc[MT][NT_S][4];
      ni8_qk_codec_tile<NI8_VT, MT>(k_sm_u32, stage, lane, q_sm_u32, qa_m, s_acc);
      if (NI8_VFOLD && !NI8_FRESH && NI8_VREF && !(NI8_ABLATE & 4096)) update_vref(stage, tile_key0(j));
      score_codec(j, stage, s_acc, sc_m);
#else
    if (!fresh) {
      int32_t s_acc_m[MT][NT_S][4];
      int32_t (&s_acc)[NT_S][4] = s_acc_m[0];
      ni8_qk_codec_tile<false, MT>(k_sm_u32, stage, lane, q_sm_u32, qa_m, s_acc_m);
      if (NI8_VFOLD && NI8_VREF && !(NI8_ABLATE & 4096)) update_vref(stage, tile_key0(j));
      const float* kss = ks_sm + stage * TN;
      // int32 -> fp32: the accumulators are already biased (I2F_BIAS).
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        const float2 kpair = *reinterpret_cast<const float2*>(kss + nt * 8 + 2 * c);
        const float sx_g = qs_g * kpair.x, sy_g = qs_g * kpair.y;
        const float sx_g8 = qs_g8 * kpair.x, sy_g8 = qs_g8 * kpair.y;
#if NI8_FRESH || (NI8_VFOLD && !NI8_SOFTCAP)
        // + log2(vn / vref) per key (see lvref), in the addend the conversion already takes.
        const float2 lvp = *reinterpret_cast<const float2*>(vf_sm + stage * TN + nt * 8 + 2 * c);
        const float lvx = lvp.x - lvref, lvy = lvp.y - lvref;
        sc[nt][0] = fmaf(__int_as_float(s_acc[nt][0]), sx_g, fmaf(-I2F_MAGIC, sx_g, lvx));
        sc[nt][1] = fmaf(__int_as_float(s_acc[nt][1]), sy_g, fmaf(-I2F_MAGIC, sy_g, lvy));
        sc[nt][2] = fmaf(__int_as_float(s_acc[nt][2]), sx_g8, fmaf(-I2F_MAGIC, sx_g8, lvx));
        sc[nt][3] = fmaf(__int_as_float(s_acc[nt][3]), sy_g8, fmaf(-I2F_MAGIC, sy_g8, lvy));
#else
        sc[nt][0] = fmaf(__int_as_float(s_acc[nt][0]), sx_g, -I2F_MAGIC * sx_g);
        sc[nt][1] = fmaf(__int_as_float(s_acc[nt][1]), sy_g, -I2F_MAGIC * sy_g);
        sc[nt][2] = fmaf(__int_as_float(s_acc[nt][2]), sx_g8, -I2F_MAGIC * sx_g8);
        sc[nt][3] = fmaf(__int_as_float(s_acc[nt][3]), sy_g8, -I2F_MAGIC * sy_g8);
#endif
      }
      score_mod(std::integral_constant<int, NT_S>{}, sc, tile_key0(j), 0);
#if NI8_VFOLD && !NI8_FRESH && NI8_SOFTCAP
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        const float2 lvp = *reinterpret_cast<const float2*>(vf_sm + stage * TN + nt * 8 + 2 * c);
        const float lvx = lvp.x - lvref, lvy = lvp.y - lvref;
        sc[nt][0] += lvx;
        sc[nt][1] += lvy;
        sc[nt][2] += lvx;
        sc[nt][3] += lvy;
      }
#endif
#endif
    } else if (!NI8_CODEC_ONLY) {
      float s_f[MT][NT_SF][4];
#pragma unroll
      for (int mt = 0; mt < MT; ++mt)
#pragma unroll
        for (int i = 0; i < NT_SF; ++i) s_f[mt][i][0] = s_f[mt][i][1] = s_f[mt][i][2] = s_f[mt][i][3] = 0.f;
#pragma unroll
      for (int ks = 0; ks < KSTEPS_BF; ++ks) {
        uint32_t qb[MT][4];
#pragma unroll
        for (int mt = 0; mt < MT; ++mt) {
          qb[mt][0] = *reinterpret_cast<const uint32_t*>(qbf_r[2 * mt] + ks * 16);
          qb[mt][1] = *reinterpret_cast<const uint32_t*>(qbf_r[2 * mt + 1] + ks * 16);
          qb[mt][2] = *reinterpret_cast<const uint32_t*>(qbf_r[2 * mt] + ks * 16 + 8);
          qb[mt][3] = *reinterpret_cast<const uint32_t*>(qbf_r[2 * mt + 1] + ks * 16 + 8);
        }
#pragma unroll
        for (int np = 0; np < NT_SF / 2; ++np) {
          uint32_t bfrag[4];
          const int row = np * 16 + k_row_lane;
          ldsm_x4(bfrag, kbase + row * BF_ROW + (((2 * ks) ^ k_xor) << 4));
#pragma unroll
          for (int mt = 0; mt < MT; ++mt) {
            mma_bf16(s_f[mt][2 * np], qb[mt], bfrag[0], bfrag[1]);
            mma_bf16(s_f[mt][2 * np + 1], qb[mt], bfrag[2], bfrag[3]);
          }
        }
      }
#pragma unroll
      for (int mt = 0; mt < MT; ++mt) {
#pragma unroll
        for (int nt = 0; nt < NT_S; ++nt) {
          if (nt < NT_SF) {
            sc_m[mt][nt][0] = s_f[mt][nt][0] * p.scale_log2e;
            sc_m[mt][nt][1] = s_f[mt][nt][1] * p.scale_log2e;
            sc_m[mt][nt][2] = s_f[mt][nt][2] * p.scale_log2e;
            sc_m[mt][nt][3] = s_f[mt][nt][3] * p.scale_log2e;
          } else {
            sc_m[mt][nt][0] = sc_m[mt][nt][1] = sc_m[mt][nt][2] = sc_m[mt][nt][3] = -1e30f;  // beyond the fresh tile
          }
        }
        score_mod(std::integral_constant<int, NT_SF>{}, sc_m[mt], tile_key0(j), mt);
      }
    }

    prof_mark(2);  // QK issue (+ score conversion)
#if NI8_PREDEC
    float mx_r[2 * MT];
    mask_max(j, fresh, sc_m, mx_r);

#else
    const int key0 = tile_key0(j);
    const int key_end = fresh ? n_keys : n_codec_keys;  // exclusive, keys past it are masked
    if constexpr (SPARSE) {
      const uint32_t* const spk = spk_sm + (j & 3) * SPK_WORDS;
      const bool spk_on = SMEM_SPK && p.sp_mw == 1;
      const bool need_mask = !(NI8_ABLATE & 8192)
          && !(((spk_on ? spk[TN] : __ldg(p.sp_tfull + (sp_e0 / p.sp_cap) * p.sp_tfw + (j >> 5))) >> (j & 31)) & 1u);
      if (need_mask) {
        if (spk_on) {
          // One visibility word per key in smem (zero-padded past key_end by prefetch_pages).
          const uint32_t bit_g = 1u << (node_g - sp_tok0), bit_g8 = 1u << (node_g8 - sp_tok0);
#pragma unroll
          for (int nt = 0; nt < NT_S; ++nt) {
            const uint2 w = *reinterpret_cast<const uint2*>(spk + nt * 8 + 2 * c);
            if ((w.x & bit_g) == 0u) sc[nt][0] = -1e30f;
            if ((w.y & bit_g) == 0u) sc[nt][1] = -1e30f;
            if ((w.x & bit_g8) == 0u) sc[nt][2] = -1e30f;
            if ((w.y & bit_g8) == 0u) sc[nt][3] = -1e30f;
          }
        } else {
          auto sp_hidden = [&](int key, int node) {
            if (key >= key_end) return true;
            const int bit = node - sp_tok0;
            return ((__ldg(p.sp_kmask + (sp_e0 * p.sp_bs + key) * p.sp_mw + (bit >> 5)) >> (bit & 31)) & 1u) == 0u;
          };
#pragma unroll
          for (int nt = 0; nt < NT_S; ++nt) {
            const int key = key0 + nt * 8 + 2 * c;
            if (sp_hidden(key, node_g)) sc[nt][0] = -1e30f;
            if (sp_hidden(key + 1, node_g)) sc[nt][1] = -1e30f;
            if (sp_hidden(key, node_g8)) sc[nt][2] = -1e30f;
            if (sp_hidden(key + 1, node_g8)) sc[nt][3] = -1e30f;
          }
        }
      }
    } else {
      // -- mask: only tiles that touch the diagonal or the codec/fresh seam ---
      const int tn_cur = fresh ? TNF : TN;
      const bool anc_tile = has_anc && (key0 + tn_cur) > block_lo;
      const bool need_mask = ((key0 + tn_cur - 1) > lim_warp_min || key0 < lo_warp_max || (key0 + tn_cur) > key_end || anc_tile);
      if (need_mask) {
        auto hidden = [&](int key, int lim, int lo, int node) {
          if (key > lim || key < lo || key >= key_end) return true;
          if (anc_tile && key >= block_lo) {
            const int kidx = key - block_lo;
            return kidx >= p.ancestor_m || p.ancestor[(size_t)b * p.ancestor_seq_stride + node * p.ancestor_m + kidx] == 0;
          }
          return false;
        };
#pragma unroll
        for (int nt = 0; nt < NT_S; ++nt) {
          const int key = key0 + nt * 8 + 2 * c;
          if (hidden(key, lim_g, lo_g, node_g)) sc[nt][0] = -1e30f;
          if (hidden(key + 1, lim_g, lo_g, node_g)) sc[nt][1] = -1e30f;
          if (hidden(key, lim_g8, lo_g8, node_g8)) sc[nt][2] = -1e30f;
          if (hidden(key + 1, lim_g8, lo_g8, node_g8)) sc[nt][3] = -1e30f;
        }
      }
    }
    float mx_g = sc[0][0], mx_g8 = sc[0][2];
#pragma unroll
    for (int nt = 0; nt < NT_S; ++nt) {
      mx_g = fmaxf(mx_g, fmaxf(sc[nt][0], sc[nt][1]));
      mx_g8 = fmaxf(mx_g8, fmaxf(sc[nt][2], sc[nt][3]));
    }
    mx_g = fmaxf(mx_g, __shfl_xor_sync(0xffffffffu, mx_g, 1));
    mx_g = fmaxf(mx_g, __shfl_xor_sync(0xffffffffu, mx_g, 2));
    mx_g8 = fmaxf(mx_g8, __shfl_xor_sync(0xffffffffu, mx_g8, 1));
    mx_g8 = fmaxf(mx_g8, __shfl_xor_sync(0xffffffffu, mx_g8, 2));
    const float mx_r[2 * MT] = {mx_g, mx_g8};

#endif
#if NI8_PREDEC
    if (!fresh) {
      uint32_t pa[MT][KSTEPS_PV8][4];
      softmax_codec(j == t_begin, stage, tile_key0(j), sc_m, mx_r, pa);
      prof_mark(3);  // softmax
      ni8_pv_codec_tile<NI8_VT, MT>(v_sm_u32, stage, lane, pa, o_acc);
#else
    if (!fresh) {
      // -- codec phase: exact-max or integer-grid lift, exact rescale (lever 9 + 11) --
      {
      const float* vfs = vf_sm + stage * TN;
      // The flush guard below is a bound on the ROW sum, but each lane of a
      // quad holds only the quarter of it summed over its own keys (the quad
      // reduction is the epilogue's). Gated on the partial, a row could reach
      // four times the sum the bound is proved for, and the four lanes of one
      // row could flush on different tiles and quantise P at different scales
      // into one MMA. So the guard reads the quad sum. A row sum above L_FLUSH
      // needs some lane's partial above a quarter of it, so one warp vote
      // decides the common case and the two shuffles run only when one might
      // fire; the vote and the shuffles are warp-uniform, taken by every lane.
      float lq_g = 0.f, lq_g8 = 0.f;
      const float guard_g = ROW_FOLD ? mass_r[0] : l_g;
      const float guard_g8 = ROW_FOLD ? mass_r[1] : l_g8;
      if (NI8_PDOWN == 2 || __any_sync(0xffffffffu, fmaxf(guard_g, guard_g8) > 0.25f * (NI8_PDOWN ? L_DOWN_EFF : L_FLUSH))) {
        lq_g = guard_g + __shfl_xor_sync(0xffffffffu, guard_g, 1);
        lq_g += __shfl_xor_sync(0xffffffffu, lq_g, 2);
        lq_g8 = guard_g8 + __shfl_xor_sync(0xffffffffu, guard_g8, 1);
        lq_g8 += __shfl_xor_sync(0xffffffffu, lq_g8, 2);
      }
      const bool first = j == t_begin;
      if (SKIP_ZERO_LIFT && first) {
        m_g = fmaxf(m_g, mx_g);
        m_g8 = fmaxf(m_g8, mx_g8);
      } else {
        if (NI8_JBOUND == 2 && mx_g > m_g) {
          // EXACT row max, no integer grid. The ceil exists only to make the
          // rescale a shift; a Q31 multiply lifts that constraint at an event
          // that already touches every O register, so it needs no new reduction
          // and no per-tile state.
          const float r = exp2f(fmaxf(m_g - mx_g, -126.f));
          // The clamp is on the INTEGER. A lift small enough that exp2f returns
          // 1.0f puts the product at exactly 2^31, and no fp32 constant below
          // that exists nearer than 2^31 - 128: the literal 2147483647.f IS 2^31,
          // and (int)2^31 is INT_MIN, which would make rescale_q31 negate the
          // accumulator. min() on the converted value keeps it at INT32_MAX.
          const uint32_t num = min((uint32_t)fmaf(r, 2147483648.f, 0.5f), 0x7fffffffu);
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_i[nt][0] = rescale_q31(o_i[nt][0], num);
            o_i[nt][1] = rescale_q31(o_i[nt][1], num);
          }
          l_g *= r;
          if constexpr (ROW_FOLD) mass_r[0] *= r;
          m_g = mx_g;
        } else if (mx_g > m_g) {
          const float mq = ceilf(mx_g);
          // `l` takes the TRUE delta and only the SHIFT is clamped. They are not
          // the same number: a lift past 31 bits shifts the accumulator to zero,
          // which is RIGHT -- everything in it is negligible at the new scale --
          // but scaling `l` by the clamped count would leave the row sum 2^(d-31)
          // too large and the row silently wrong.
          const float d = mq - m_g;
          const int k = min((int)fminf(d, 31.f), 31);
          l_g *= exp2f(fmaxf(-d, -126.f));
          if constexpr (ROW_FOLD) mass_r[0] *= exp2f(fmaxf(-d, -126.f));
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) { o_i[nt][0] >>= k; o_i[nt][1] >>= k; }
          m_g = mq;
        } else if (lq_g > L_FLUSH) {
          l_g *= 0.5f;
          if constexpr (ROW_FOLD) mass_r[0] *= 0.5f;
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) { o_i[nt][0] >>= 1; o_i[nt][1] >>= 1; }
          m_g += 1.f;
        } else if (NI8_PDOWN == 1 && mx_g <= m_g - 1.f && lq_g <= L_DOWN_EFF) {
          // This tile reaches at most half the grid the row scale offers and the
          // accumulator has room to be doubled: quantise it one bit finer. The
          // left shift is exact, and the condition keeps p <= 1 for every key of
          // the tile at the new scale. The gate reads the QUAD sum for the same
          // reason the flush does: on a lane's partial the four lanes of a row
          // move on different tiles and feed P at mixed scales into one MMA.
          l_g += l_g;
          if constexpr (ROW_FOLD) mass_r[0] += mass_r[0];
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_i[nt][0] = shl1(o_i[nt][0]);
            o_i[nt][1] = shl1(o_i[nt][1]);
          }
          m_g -= 1.f;
        } else if (NI8_PDOWN == 2 && m_g - mx_g >= 2.f && lq_g <= L_DOWN && mx_g > -1e29f) {
          // The deficit less one bit, in one rewrite. The gate is exactly
          // pdown_deficit_bits > 0, so it is computed only for a tile that moves.
          // The shift is exact and 2^kd is an exact fp32 power of two.
          const int kd_g = pdown_deficit_bits<LOG2_2LDOWN>(m_g, mx_g, lq_g);
          l_g *= __int_as_float((127 + kd_g) << 23);
          if constexpr (ROW_FOLD) mass_r[0] *= __int_as_float((127 + kd_g) << 23);
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_i[nt][0] = shlk(o_i[nt][0], kd_g);
            o_i[nt][1] = shlk(o_i[nt][1], kd_g);
          }
          m_g -= (float)kd_g;
        }
        if (NI8_JBOUND == 2 && mx_g8 > m_g8) {
          const float r = exp2f(fmaxf(m_g8 - mx_g8, -126.f));
          const uint32_t num = min((uint32_t)fmaf(r, 2147483648.f, 0.5f), 0x7fffffffu);
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_i[nt][2] = rescale_q31(o_i[nt][2], num);
            o_i[nt][3] = rescale_q31(o_i[nt][3], num);
          }
          l_g8 *= r;
          if constexpr (ROW_FOLD) mass_r[1] *= r;
          m_g8 = mx_g8;
        } else if (mx_g8 > m_g8) {
          const float mq = ceilf(mx_g8);
          const float d = mq - m_g8;
          const int k = min((int)fminf(d, 31.f), 31);
          l_g8 *= exp2f(fmaxf(-d, -126.f));
          if constexpr (ROW_FOLD) mass_r[1] *= exp2f(fmaxf(-d, -126.f));
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) { o_i[nt][2] >>= k; o_i[nt][3] >>= k; }
          m_g8 = mq;
        } else if (lq_g8 > L_FLUSH) {
          l_g8 *= 0.5f;
          if constexpr (ROW_FOLD) mass_r[1] *= 0.5f;
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) { o_i[nt][2] >>= 1; o_i[nt][3] >>= 1; }
          m_g8 += 1.f;
        } else if (NI8_PDOWN == 1 && mx_g8 <= m_g8 - 1.f && lq_g8 <= L_DOWN_EFF) {
          l_g8 += l_g8;
          if constexpr (ROW_FOLD) mass_r[1] += mass_r[1];
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_i[nt][2] = shl1(o_i[nt][2]);
            o_i[nt][3] = shl1(o_i[nt][3]);
          }
          m_g8 -= 1.f;
        } else if (NI8_PDOWN == 2 && m_g8 - mx_g8 >= 2.f && lq_g8 <= L_DOWN && mx_g8 > -1e29f) {
          // The deficit less one bit, in one rewrite. The gate is exactly
          // pdown_deficit_bits > 0, so it is computed only for a tile that moves.
          // The shift is exact and 2^kd is an exact fp32 power of two.
          const int kd_g8 = pdown_deficit_bits<LOG2_2LDOWN>(m_g8, mx_g8, lq_g8);
          l_g8 *= __int_as_float((127 + kd_g8) << 23);
          if constexpr (ROW_FOLD) mass_r[1] *= __int_as_float((127 + kd_g8) << 23);
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_i[nt][2] = shlk(o_i[nt][2], kd_g8);
            o_i[nt][3] = shlk(o_i[nt][3], kd_g8);
          }
          m_g8 -= (float)kd_g8;
        }
      }
      // Running V-norm bound (when not score-folded; score-folded lifts before score conversion).
      if (!NI8_VFOLD && NI8_VREF && !(NI8_ABLATE & 4096)) update_vref(stage, key0);
      uint32_t pa_m[MT][KSTEPS_PV8][4];
      uint32_t (&pa)[KSTEPS_PV8][4] = pa_m[0];
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
#if NI8_FRESH || NI8_VFOLD
        // The V scale is in the score (lvref): P is 255 p'; the row sum takes vref / vn.
        float2 vf = make_float2(255.f, 255.f);
        float2 iv;
        if constexpr (VFOLD_IV_EXP) {
          const float2 lv = *reinterpret_cast<const float2*>(vf_sm + stage * TN + nt * 8 + 2 * c);
          iv = make_float2(exp2f(lvref - lv.x), exp2f(lvref - lv.y));
        } else {
          iv = VFOLD_IV_SMEM
              ? *reinterpret_cast<const float2*>(iv_sm + stage * TN + nt * 8 + 2 * c)
              : __ldg(reinterpret_cast<const float2*>(
                  p.pd_iv + ((long long)b * p.num_kv_heads + kvh) * p.pd_vpad + (key0 - p.kv_lo) + nt * 8 + 2 * c));
          iv.x *= vref;
          iv.y *= vref;
        }
#else
        float2 vf = *reinterpret_cast<const float2*>(vfs + nt * 8 + 2 * c);
        vf.x *= inv_vref;
        vf.y *= inv_vref;
#endif
        const float p0 = (NI8_ABLATE & 2) ? fmaxf(sc[nt][0] - m_g + 1.f, 0.f) : exp2f(sc[nt][0] - m_g);
        const float p1 = (NI8_ABLATE & 2) ? fmaxf(sc[nt][1] - m_g + 1.f, 0.f) : exp2f(sc[nt][1] - m_g);
        const float p2 = (NI8_ABLATE & 2) ? fmaxf(sc[nt][2] - m_g8 + 1.f, 0.f) : exp2f(sc[nt][2] - m_g8);
        const float p3 = (NI8_ABLATE & 2) ? fmaxf(sc[nt][3] - m_g8 + 1.f, 0.f) : exp2f(sc[nt][3] - m_g8);
        // u8 P = round(p * vf) via the 2^23 trick: the byte sits in bits 0-7.
#if NI8_FRESH
        // Dithered (pdither_offset): floor(p * vf + d). The offset is added before
        // MAGIC, whose own ulp is 1, and the sum is clamped at 0 first: a value
        // in (-1/2, 0) plus 2^23 lands in the binade below, whose low byte is
        // 0xFF. p * vf <= 255 keeps it under 255.5.
        const int kk = key0 + nt * 8 + 2 * c;
        const uint32_t u0 = __float_as_uint(fmaxf(fmaf(p0, vf.x, pdither_offset(pd_row_g, kk)), 0.f) + MAGIC);
        const uint32_t u1 = __float_as_uint(fmaxf(fmaf(p1, vf.y, pdither_offset(pd_row_g, kk + 1)), 0.f) + MAGIC);
        const uint32_t u2 = __float_as_uint(fmaxf(fmaf(p2, vf.x, pdither_offset(pd_row_g8, kk)), 0.f) + MAGIC);
        const uint32_t u3 = __float_as_uint(fmaxf(fmaf(p3, vf.y, pdither_offset(pd_row_g8, kk + 1)), 0.f) + MAGIC);
#else
        const uint32_t u0 = __float_as_uint(fmaf(p0, vf.x, MAGIC));
        const uint32_t u1 = __float_as_uint(fmaf(p1, vf.y, MAGIC));
        const uint32_t u2 = __float_as_uint(fmaf(p2, vf.x, MAGIC));
        const uint32_t u3 = __float_as_uint(fmaf(p3, vf.y, MAGIC));
#endif
#if NI8_FRESH || NI8_VFOLD
        l_g = fmaf(p0, iv.x, fmaf(p1, iv.y, l_g));
        if constexpr (ROW_FOLD) mass_r[0] += p0 + p1;
        l_g8 = fmaf(p2, iv.x, fmaf(p3, iv.y, l_g8));
        if constexpr (ROW_FOLD) mass_r[1] += p2 + p3;
#else
        l_g += p0 + p1;
        l_g8 += p2 + p3;
#endif
        // slots: n-tile nt covers slots 4c+{0,1} (nt even) or 4c+{2,3} (nt odd) of block nt/2 -> k-step nt/4
        const int ks8 = nt >> 2;
        const int half = ((nt >> 1) & 1) * 2;  // a-frag regs {0,1} for slots 0-15, {2,3} for 16-31
        if ((nt & 1) == 0) {
          pa[ks8][half] = __byte_perm(u0, u1, 0x0040);       // bytes: key 2c, key 2c+1 (slots 4c, 4c+1)
          pa[ks8][half + 1] = __byte_perm(u2, u3, 0x0040);
        } else {
          pa[ks8][half] = __byte_perm(pa[ks8][half], __byte_perm(u0, u1, 0x0040), 0x5410);  // + slots 4c+2, 4c+3
          pa[ks8][half + 1] = __byte_perm(pa[ks8][half + 1], __byte_perm(u2, u3, 0x0040), 0x5410);
        }
      }
      prof_mark(3);  // softmax
      ni8_pv_codec_tile<false, MT>(v_sm_u32, stage, lane, pa_m, o_acc);
      }  // softmax-chain ablation
#endif
    } else if (!NI8_CODEC_ONLY) {
      // -- fresh phase: fp32 O, bf16 P.V ----------------------------------------
      if (j == max(n_codec, t_begin)) o_to_float();  // seam: leave the int32 grid once
      uint32_t pa_f[MT][KSTEPS_PV][4];
#pragma unroll
      for (int mt = 0; mt < MT; ++mt) {
      int32_t (&o_i)[NT_O][4] = o_acc[mt];
      float (&sc)[NT_S][4] = sc_m[mt];
      uint32_t (&pa)[KSTEPS_PV][4] = pa_f[mt];
      float& m_g = m_r[2 * mt];
      float& m_g8 = m_r[2 * mt + 1];
      float& l_g = l_r[2 * mt];
      float& l_g8 = l_r[2 * mt + 1];
      const float mx_g = mx_r[2 * mt], mx_g8 = mx_r[2 * mt + 1];
      if (mx_g > m_g) {
        const float alpha = exp2f(m_g - mx_g);
        l_g *= alpha;
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) { O_F(nt, 0) *= alpha; O_F(nt, 1) *= alpha; }
        m_g = mx_g;
      }
      if (mx_g8 > m_g8) {
        const float alpha = exp2f(m_g8 - mx_g8);
        l_g8 *= alpha;
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) { O_F(nt, 2) *= alpha; O_F(nt, 3) *= alpha; }
        m_g8 = mx_g8;
      }
#pragma unroll
      for (int nt = 0; nt < NT_SF; ++nt) {
        const float p0 = exp2f(sc[nt][0] - m_g);
        const float p1 = exp2f(sc[nt][1] - m_g);
        const float p2 = exp2f(sc[nt][2] - m_g8);
        const float p3 = exp2f(sc[nt][3] - m_g8);
        l_g += p0 + p1;
        l_g8 += p2 + p3;
        const int kk = nt >> 1;
        const int hi = (nt & 1) * 2;
        pa[kk][hi] = pack_bf16x2(p0, p1);
        pa[kk][hi + 1] = pack_bf16x2(p2, p3);
      }
      }  // m-tiles
      const uint32_t vbase = v_sm_u32 + stage * V_STAGE;
#pragma unroll
      for (int kk = 0; kk < KSTEPS_PV; ++kk) {
        const int key = kk * 16 + v_key_lane;
#pragma unroll
        for (int ntp = 0; ntp < NT_O / 2; ++ntp) {
          uint32_t vfrag[4];
          ldsm_x4_trans(vfrag, vbase + key * BF_ROW + (((2 * ntp) ^ v_xor) << 4));
#pragma unroll
          for (int mt = 0; mt < MT; ++mt) {
            mma_bf16(*reinterpret_cast<float(*)[4]>(o_acc[mt][2 * ntp]), pa_f[mt][kk], vfrag[0], vfrag[1]);
            mma_bf16(*reinterpret_cast<float(*)[4]>(o_acc[mt][2 * ntp + 1]), pa_f[mt][kk], vfrag[2], vfrag[3]);
          }
        }
      }
    }
    prof_mark(4);  // PV issue
    if (RINGN) {
      mbar_arrive(empty_bar + 8 * stage);  // this thread's reads of stage j are done (release)
      empty_ph ^= 1u << stage;
    }
    if (!produce_first) { produce_next(); prof_mark(1); }
  }
#if NI8_RING
  };
  if (ring_live) mainloop(std::true_type{});
  else mainloop(std::false_type{});
#endif
  if (NI8_PROFILE && lane == 0 && p.prof != nullptr) {
    unsigned long long* dst = p.prof + ((size_t)item * NWARPS + warp) * 8;
#pragma unroll
    for (int i = 0; i < 8; ++i) dst[i] = prof_t[i];
    dst[6] = (unsigned long long)(n_tiles - t_begin);
  }
  if (n_tiles <= n_codec) o_to_float();  // this CTA saw no fresh tile: still on the int32 grid
#if NI8_FRESH
  o_unrotate();
#endif

  // ---- epilogue -----------------------------------------------------------
#pragma unroll
  for (int h = 0; h < 2 * MT; ++h) {
    l_r[h] += __shfl_xor_sync(0xffffffffu, l_r[h], 1);
    l_r[h] += __shfl_xor_sync(0xffffffffu, l_r[h], 2);
  }
  constexpr float LN2 = 0.6931471805599453f;
  constexpr float LOG2E_F = 1.4426950408889634f;
  if (p.sink != nullptr) {
    // gpt-oss style per-head sink: one extra logit in the denominator only.
#pragma unroll
    for (int h = 0; h < 2 * MT; ++h)
      l_r[h] += exp2f(p.sink[p.sink_tok ? qrow_r[h] : kvh * G + (min(row_r[h], rows_total - 1) % G)] * LOG2E_F - m_r[h]);
  }
  // One m-tile's rows at a time: m-tile 0 is all a one-m-tile build has.
#pragma unroll
  for (int mt = 0; mt < MT; ++mt) {
  int32_t (&o_i)[NT_O][4] = o_acc[mt];
  const float l_g = l_r[2 * mt], l_g8 = l_r[2 * mt + 1];
  const float m_g = m_r[2 * mt], m_g8 = m_r[2 * mt + 1];
  const int row_g = row_r[2 * mt], row_g8 = row_r[2 * mt + 1];
  const size_t qrow_g = qrow_r[2 * mt], qrow_g8 = qrow_r[2 * mt + 1];
  const float inv_g = l_g > 0.f ? 1.f / l_g : 0.f;
  const float inv_g8 = l_g8 > 0.f ? 1.f / l_g8 : 0.f;
  const bool valid_g = row_g < rows_total;
  const bool valid_g8 = row_g8 < rows_total;
  if (p.carry) {
    // Merge into what the previous pieces left: both halves are normalised
    // with their own LSE, so the weights are their shares of the merged
    // denominator. An empty side (-inf) takes weight 0 and is never read,
    // which is what makes an unwritten O row irrelevant.
    const bool last = last_piece;
    const float cur_g = l_g > 0.f ? (m_g + log2f(l_g)) * LN2 : -INFINITY;
    const float cur_g8 = l_g8 > 0.f ? (m_g8 + log2f(l_g8)) * LN2 : -INFINITY;
    const float prv_g = valid_g ? p.lse_accum[qrow_g] : -INFINITY;
    const float prv_g8 = valid_g8 ? p.lse_accum[qrow_g8] : -INFINITY;
    __syncwarp();  // every lane of the quad has read the row's LSE before c == 0 rewrites it
    auto weights = [](float cur, float prv, float& wc, float& wp, float& lse) {
      const float mx = fmaxf(cur, prv);
      wc = cur == -INFINITY ? 0.f : expf(cur - mx);
      wp = prv == -INFINITY ? 0.f : expf(prv - mx);
      const float s = wc + wp;
      lse = s > 0.f ? mx + logf(s) : -INFINITY;
      const float inv = s > 0.f ? 1.f / s : 0.f;
      wc *= inv;
      wp *= inv;
    };
    float wc_g, wp_g, lse_g, wc_g8, wp_g8, lse_g8;
    weights(cur_g, prv_g, wc_g, wp_g, lse_g);
    weights(cur_g8, prv_g8, wc_g8, wp_g8, lse_g8);
    const float sc_g = inv_g * wc_g, sc_g8 = inv_g8 * wc_g8;
    __nv_bfloat16* ob = out_row(qrow_g);
    __nv_bfloat16* ob8 = out_row(qrow_g8);
    auto prev = [](const __nv_bfloat16* o, int col) {
      return __half22float2(*reinterpret_cast<const __half2*>(o + col));
    };
    // fp16 saturates rather than overflowing to inf: a normalised O row is a
    // convex combination of V rows, far inside its range.
    auto pack = [last](float lo, float hi) {
      if (last) return pack_bf16x2(lo, hi);
      const __half2 h = __floats2half2_rn(fminf(fmaxf(lo, -65504.f), 65504.f),
                                          fminf(fmaxf(hi, -65504.f), 65504.f));
      return *reinterpret_cast<const uint32_t*>(&h);
    };
#pragma unroll
    for (int nt = 0; nt < NT_O; ++nt) {
      const int col = nt * 8 + 2 * c;
      float2 a = make_float2(O_F(nt, 0) * sc_g, O_F(nt, 1) * sc_g);
      float2 a8 = make_float2(O_F(nt, 2) * sc_g8, O_F(nt, 3) * sc_g8);
      if (valid_g && wp_g > 0.f) {
        const float2 o = prev(ob, col);
        a.x += o.x * wp_g;
        a.y += o.y * wp_g;
      }
      if (valid_g8 && wp_g8 > 0.f) {
        const float2 o = prev(ob8, col);
        a8.x += o.x * wp_g8;
        a8.y += o.y * wp_g8;
      }
      if (valid_g) *reinterpret_cast<uint32_t*>(ob + col) = pack(a.x, a.y);
      if (valid_g8) *reinterpret_cast<uint32_t*>(ob8 + col) = pack(a8.x, a8.y);
    }
    if (c == 0 && !last) {
      if (valid_g) p.lse_accum[qrow_g] = lse_g;
      if (valid_g8) p.lse_accum[qrow_g8] = lse_g8;
    }
  } else if (p.num_splits > 1) {
    // Split partial: normalised fp32 O and this split's natural-log LSE
    // (-inf when the slice held no key), the combine kernel's contract.
    float* og = p.o_accum + ((size_t)split * (size_t)p.q_rows_total + qrow_g) * D;
    float* og8 = p.o_accum + ((size_t)split * (size_t)p.q_rows_total + qrow_g8) * D;
#pragma unroll
    for (int nt = 0; nt < NT_O; ++nt) {
      const int col = nt * 8 + 2 * c;
      if (valid_g) *reinterpret_cast<float2*>(og + col) = make_float2(O_F(nt, 0) * inv_g, O_F(nt, 1) * inv_g);
      if (valid_g8) *reinterpret_cast<float2*>(og8 + col) = make_float2(O_F(nt, 2) * inv_g8, O_F(nt, 3) * inv_g8);
    }
    if (c == 0) {
      float* lse = p.lse_accum + (size_t)split * (size_t)p.q_rows_total;
      if (valid_g) lse[qrow_g] = l_g > 0.f ? (m_g + log2f(l_g)) * LN2 : -INFINITY;
      if (valid_g8) lse[qrow_g8] = l_g8 > 0.f ? (m_g8 + log2f(l_g8)) * LN2 : -INFINITY;
    }
  } else {
  __nv_bfloat16* og = out_row(qrow_g);
  __nv_bfloat16* og8 = out_row(qrow_g8);
#pragma unroll
  for (int nt = 0; nt < NT_O; ++nt) {
    const int col = nt * 8 + 2 * c;
    if (valid_g)
      *reinterpret_cast<uint32_t*>(og + col) = pack_bf16x2(O_F(nt, 0) * inv_g, O_F(nt, 1) * inv_g);
    if (valid_g8)
      *reinterpret_cast<uint32_t*>(og8 + col) = pack_bf16x2(O_F(nt, 2) * inv_g8, O_F(nt, 3) * inv_g8);
  }
  if (p.lse != nullptr && c == 0) {
    if (valid_g) p.lse[qrow_g] = (m_g + log2f(l_g)) * LN2;
    if (valid_g8) p.lse[qrow_g8] = (m_g8 + log2f(l_g8)) * LN2;
  }
  }
  }  // m-tiles
#undef O_F
  }  // work items
  tkv_pdl_launch_dependents();
}


#if NI8_PAIR
// ---------------------------------------------------------------------------
// Pair mainloop: two A tiles per warp per B fragment (see the NI8_PAIR note).
// ---------------------------------------------------------------------------
static_assert(!NI8_PAIR || (TN == 32 && D == 256 && TM == 128 && NI8_CODEC_ONLY), "pair prototype shape");
static_assert(!NI8_PAIR || !(NI8_SOFTCAP || NI8_ALIBI || NI8_RELBIAS), "the pair prototype applies no score modifier");

__device__ __forceinline__ void pair_bar(int id) {
  asm volatile("bar.sync %0, 64;\n" ::"r"(id));
}

__global__ void __launch_bounds__(NTHREADS, 1) ni8_prefill_pair_kernel(const Ni8Params p) {
  extern __shared__ __align__(128) uint8_t smem[];
  uint8_t* const k_sm = smem;
  uint8_t* const v_sm = smem + STAGES * K_STAGE;
  float* const ks_sm = reinterpret_cast<float*>(smem + STAGES * (K_STAGE + V_STAGE));
  float* const vf_sm = ks_sm + STAGES * TN;
  uint8_t* const klut_sm = smem + STAGES * (K_STAGE + V_STAGE + KS_STAGE + VF_STAGE);
  uint8_t* const vlut_sm = klut_sm + SMEM_LUT_K;
  uint8_t* const q_sm = smem + SMEM_MAIN;
  float* const xmax = reinterpret_cast<float*>(q_sm + SMEM_QPAIR);          // [par][pair][half][32]
  uint32_t* const xp = reinterpret_cast<uint32_t*>(q_sm + SMEM_QPAIR + SMEM_XMAX);  // [par][pair][half][mt][lane][2]
  float* const xl = reinterpret_cast<float*>(q_sm + SMEM_QPAIR + SMEM_XMAX + SMEM_XP);  // [pair][half][32]
  uint8_t* const ring_sm = q_sm + SMEM_QPAIR + SMEM_XMAX + SMEM_XP + SMEM_XL;

  const int b = blockIdx.z;
  const int kvh = blockIdx.y;
  const int mb = p.num_m_blocks - 1 - blockIdx.x;
  const int G = p.gqa;
  const int q0 = p.cu_q[b];
  const int s_q = p.cu_q[b + 1] - q0;
  const int seq_len = p.cu_k[b + 1] - p.cu_k[b];
  const int rows_total = s_q * G;
  const int r0 = mb * TM;
  if (r0 >= rows_total || seq_len <= 0) return;
  const int codec_end = seq_len;
  const int q_pos0 = seq_len - s_q;

  const int tid = threadIdx.x;
  const int warp = tid / 32;
  const int lane = tid % 32;
  const int g = lane >> 2;
  const int c = lane & 3;
  const int pair = warp >> 1;
  const int half = warp & 1;
  const int rp = r0 + pair * 32;  // the pair's 32 rows

  // Same decode kinds as the main kernel: a prmt side stages no LUT and
  // keeps its 1-D tables in registers.
  if constexpr (!PRMT_K) {
    for (int i = tid; i < ENT_K * LUT_COPIES; i += NTHREADS) {
      if (PAIR_K) reinterpret_cast<uint16_t*>(klut_sm)[i] = reinterpret_cast<const uint16_t*>(p.k_lut)[i / LUT_COPIES];
      else klut_sm[i] = p.k_lut[i / LUT_COPIES];
    }
  }
  if constexpr (!PRMT_V) {
    for (int i = tid; i < ENT_V * LUT_COPIES; i += NTHREADS) {
      if (PAIR_V) reinterpret_cast<uint16_t*>(vlut_sm)[i] = reinterpret_cast<const uint16_t*>(p.v_lut)[i / LUT_COPIES];
      else vlut_sm[i] = p.v_lut[i / LUT_COPIES];
    }
  }
  uint32_t ktab[8], vtab[8];
#pragma unroll
  for (int i = 0; i < 8; ++i) {
    ktab[i] = PRMT_K ? __ldg(p.k_tab + i) : 0u;
    vtab[i] = PRMT_V ? __ldg(p.v_tab + i) : 0u;
  }
  const int lut_copy = LUT_COPIES == 32 ? lane : (lane & LUT_LANE_MASK);
  const uint8_t* const klut_lane = klut_sm + lut_copy * LUT_ELEM_K;
  const uint8_t* const vlut_lane = vlut_sm + lut_copy * LUT_ELEM_V;
  const float vmax_ref = fmaxf(p.vmax[b * p.num_kv_heads + kvh], 1e-30f);
  const float vf_unit = 255.f / vmax_ref;
  const float o_unit = vmax_ref * p.v_unit * (1.f / 255.f);

  auto row_token = [&](int r) { return min(r, rows_total - 1) / G; };
  auto q_row_index = [&](int r) {
    const int rr = min(r, rows_total - 1);
    return (size_t)(q0 + rr / G) * p.num_q_heads + kvh * G + (rr % G);
  };
  // Four rows per thread: m-tile mt (0/1) x half-row h (g, g+8).
  auto row_of = [&](int mt, int h) { return rp + 16 * mt + 8 * h + g; };
  float qs[2][2];
  int lim[2][2];
#pragma unroll
  for (int mt = 0; mt < 2; ++mt) {
#pragma unroll
    for (int h = 0; h < 2; ++h) {
      qs[mt][h] = p.q_scale[q_row_index(row_of(mt, h))];
      lim[mt][h] = q_pos0 + row_token(row_of(mt, h));
    }
  }
  // m-tile 0's Q fragments live in registers; m-tile 1's rows go to smem
  // (written by the half-0 warp of the pair) and are read per k-step.
  uint32_t qa0[KSTEPS_S8][4];
  uint32_t qa1r[NI8_PAIR_QREG ? KSTEPS_S8 : 1][4];
  {
    const int8_t* qg = p.q_i8 + q_row_index(row_of(0, 0)) * D;
    const int8_t* qg8 = p.q_i8 + q_row_index(row_of(0, 1)) * D;
#pragma unroll
    for (int ks = 0; ks < KSTEPS_S8; ++ks) {
      qa0[ks][0] = *reinterpret_cast<const uint32_t*>(qg + ks * 32 + c * 4);
      qa0[ks][1] = *reinterpret_cast<const uint32_t*>(qg8 + ks * 32 + c * 4);
      qa0[ks][2] = *reinterpret_cast<const uint32_t*>(qg + ks * 32 + 16 + c * 4);
      qa0[ks][3] = *reinterpret_cast<const uint32_t*>(qg8 + ks * 32 + 16 + c * 4);
    }
    if (NI8_PAIR_QREG) {
      const int8_t* q1 = p.q_i8 + q_row_index(row_of(1, 0)) * D;
      const int8_t* q18 = p.q_i8 + q_row_index(row_of(1, 1)) * D;
#pragma unroll
      for (int ks = 0; ks < (NI8_PAIR_QREG ? KSTEPS_S8 : 1); ++ks) {
        qa1r[ks][0] = *reinterpret_cast<const uint32_t*>(q1 + ks * 32 + c * 4);
        qa1r[ks][1] = *reinterpret_cast<const uint32_t*>(q18 + ks * 32 + c * 4);
        qa1r[ks][2] = *reinterpret_cast<const uint32_t*>(q1 + ks * 32 + 16 + c * 4);
        qa1r[ks][3] = *reinterpret_cast<const uint32_t*>(q18 + ks * 32 + 16 + c * 4);
      }
    }
  }
  uint8_t* const qpair = q_sm + pair * 16 * K8_ROW;
  if (!NI8_PAIR_QREG && half == 0) {
    const int qr = lane >> 1;  // row of m-tile 1
    const size_t src = q_row_index(rp + 16 + qr);
    const int8_t* srow = p.q_i8 + src * D + (lane & 1) * 128;
#pragma unroll
    for (int i = 0; i < 8; ++i) {
      const int ch = (lane & 1) * 8 + i;
      *reinterpret_cast<uint4*>(qpair + qr * K8_ROW + ((ch ^ (qr & 7)) << 4)) =
          *reinterpret_cast<const uint4*>(srow + i * 16);
    }
  }
  const int lim_warp_min = q_pos0 + row_token(rp);
  const int rmax = min(r0 + TM, rows_total) - 1;
  const int n_keys = q_pos0 + row_token(rmax) + 1;
  const int n_codec_keys = min(codec_end, n_keys);
  const int n_tiles = (n_codec_keys + TN - 1) / TN;
  const int n_codec = n_tiles;

  // ---- producer (all warps; same geometry as the main kernel) ------------
  const int p_part = tid % GROUPS;
  const int p_key0 = tid / GROUPS;
  const int* bt = p.block_table + (size_t)b * p.bt_row_stride;
  const uint8_t* const kv = p.kv;
  uint32_t raw_k[PASSES][BWK], raw_v[PASSES][BWV];
  uint32_t raw_kn[PASSES], raw_vn[PASSES];
  const uint8_t* pg_k[PASSES];
  int pg_n[PASSES];  // norm offset from the code row (page-tail slots)
  auto slot_base = [&](int kg, int& nrel) {
    const int page = __ldg(bt + kg / p.page_size);
    const int e = kg % p.page_size;
    nrel = -e * p.norm_pull;
    return kv + (long long)page * p.page_stride + e * p.code_stride;
  };
  auto prefetch_pages = [&](int j) {
#pragma unroll
    for (int ps = 0; ps < PASSES; ++ps) {
      const int key = min(ps * KEYS_PER_PASS + p_key0, TN - 1);
      pg_k[ps] = slot_base(min(j * TN + key, n_codec_keys - 1), pg_n[ps]);
    }
  };
  auto load_words = [](const uint8_t* src, uint32_t* w, auto bw_tag) {
    constexpr int BW = decltype(bw_tag)::value;
    if constexpr (BW == 4) {
      const uint4 r = __ldg(reinterpret_cast<const uint4*>(src));
      w[0] = r.x; w[1] = r.y; w[2] = r.z; w[3] = r.w;
    } else {
#pragma unroll
      for (int i = 0; i < BW; ++i) w[i] = __ldg(reinterpret_cast<const uint32_t*>(src) + i);
    }
  };
  auto load_raw = [&]() {
#pragma unroll
    for (int ps = 0; ps < PASSES; ++ps) {
      load_words(pg_k[ps] + p.k_packed_off + kvh * PACKED_ROW_K + p_part * 4 * BWK, raw_k[ps],
                 std::integral_constant<int, BWK>{});
      load_words(pg_k[ps] + p.v_packed_off + kvh * PACKED_ROW_V + p_part * 4 * BWV, raw_v[ps],
                 std::integral_constant<int, BWV>{});
      raw_kn[ps] = __ldg(reinterpret_cast<const uint16_t*>(pg_k[ps] + p.k_norm_off + pg_n[ps] + kvh * 2));
      raw_vn[ps] = __ldg(reinterpret_cast<const uint16_t*>(pg_k[ps] + p.v_norm_off + pg_n[ps] + kvh * 2));
    }
  };
  // Ring variant: cp.async this thread's code words (and, for part 0, the
  // norm pairs) of tile t into slot t % PRING; the same thread decodes
  // them, so cp.async.wait_group by that thread is all the sync needed.
  static_assert(!PRING || (BWK == 4 && BWV == 4 && PASSES == 1), "pair ring: 16-byte code groups, one pass");
  auto issue_raw = [&](int t) {
    uint8_t* slot = ring_sm + (t % (PRING ? PRING : 1)) * PRING_STAGE;
    const int key = p_key0;
    cp_async_16(smem_u32(slot + key * PACKED_ROW_K + p_part * 16),
                pg_k[0] + p.k_packed_off + kvh * PACKED_ROW_K + p_part * 16);
    cp_async_16(smem_u32(slot + TN * PACKED_ROW_K + key * PACKED_ROW_V + p_part * 16),
                pg_k[0] + p.v_packed_off + kvh * PACKED_ROW_V + p_part * 16);
    if (p_part == 0) {
      const int pr = (kvh & ~1) * 2;
      asm volatile("cp.async.ca.shared.global [%0], [%1], 4;\n" ::"r"(smem_u32(slot + PRING_CODES + key * 8)),
                   "l"(pg_k[0] + p.k_norm_off + pg_n[0] + pr));
      asm volatile("cp.async.ca.shared.global [%0], [%1], 4;\n" ::"r"(smem_u32(slot + PRING_CODES + key * 8 + 4)),
                   "l"(pg_k[0] + p.v_norm_off + pg_n[0] + pr));
    }
    cp_async_commit();
  };
  auto ring_fetch = [&](int t) {
    const uint8_t* slot = ring_sm + (t % (PRING ? PRING : 1)) * PRING_STAGE;
    const int key = p_key0;
    const uint4 rk = *reinterpret_cast<const uint4*>(slot + key * PACKED_ROW_K + p_part * 16);
    const uint4 rv = *reinterpret_cast<const uint4*>(slot + TN * PACKED_ROW_K + key * PACKED_ROW_V + p_part * 16);
    raw_k[0][0] = rk.x; raw_k[0][1] = rk.y; raw_k[0][2] = rk.z; raw_k[0][3] = rk.w;
    raw_v[0][0] = rv.x; raw_v[0][1] = rv.y; raw_v[0][2] = rv.z; raw_v[0][3] = rv.w;
    const uint32_t kp = *reinterpret_cast<const uint32_t*>(slot + PRING_CODES + key * 8);
    const uint32_t vp = *reinterpret_cast<const uint32_t*>(slot + PRING_CODES + key * 8 + 4);
    raw_kn[0] = (kvh & 1) ? (kp >> 16) : (kp & 0xFFFFu);
    raw_vn[0] = (kvh & 1) ? (vp >> 16) : (vp & 0xFFFFu);
  };
  auto decode_group = [&](const uint32_t* w, const uint8_t* lut_lane, const uint32_t* tab, uint8_t* row,
                          int sw, auto bw_tag, auto pair_tag, auto dec_tag) {
    constexpr int BW = decltype(bw_tag)::value;
    constexpr int DEC = decltype(dec_tag)::value;
    uint32_t o[8];
    if constexpr (DEC != 0) decode32_prmt<(BW <= 4 ? BW : 4), DEC == 2>(w, tab, o);
    else decode32<BW, decltype(pair_tag)::value, LUT_COPIES>(w, lut_lane, o);
    const int ch0 = (2 * p_part) ^ sw;
    const int ch1 = (2 * p_part + 1) ^ sw;
    *reinterpret_cast<uint4*>(row + ch0 * 16) = make_uint4(o[0], o[1], o[2], o[3]);
    *reinterpret_cast<uint4*>(row + ch1 * 16) = make_uint4(o[4], o[5], o[6], o[7]);
  };
  auto decode_store = [&](int stage) {
    uint8_t* kst = k_sm + stage * K_STAGE;
    uint8_t* vst = v_sm + stage * V_STAGE;
    float* kss = ks_sm + stage * TN;
    float* vfs = vf_sm + stage * TN;
#pragma unroll
    for (int ps = 0; ps < PASSES; ++ps) {
      const int key = ps * KEYS_PER_PASS + p_key0;
      if (key >= TN) break;
      const int sw = key & 7;
      decode_group(raw_k[ps], klut_lane, ktab, kst + key * K8_ROW, sw, std::integral_constant<int, BWK>{},
                   std::integral_constant<bool, PAIR_K>{}, std::integral_constant<int, DEC_K>{});
      decode_group(raw_v[ps], vlut_lane, vtab, vst + key * K8_ROW, sw, std::integral_constant<int, BWV>{},
                   std::integral_constant<bool, PAIR_V>{}, std::integral_constant<int, DEC_V>{});
      if (p_part == 0) {
        kss[key] = bf16_bits_to_float(raw_kn[ps]) * p.k_unit;
        vfs[key] = bf16_bits_to_float(raw_vn[ps]) * vf_unit;
      }
    }
  };

  // ---- consumer geometry ----------------------------------------------------
  const int lm = lane >> 3;
  const int lr = lane & 7;
  const int k_row_lane = half * 16 + (lm >> 1) * 8 + lr;  // own key half's two n-tiles
  const int k_xor = (lm & 1) ^ lr;
  const int q_row_lane = (lm & 1) * 8 + lr;                // A-frag matrices {rows lo k-lo, rows hi k-lo, rows lo k-hi, rows hi k-hi}
  const int q_xor = (lm >> 1) ^ lr;
  const int v8_key_lane = lm * 8 + lr;
  const uint32_t k_sm_u32 = smem_u32(k_sm);
  const uint32_t v_sm_u32 = smem_u32(v_sm);
  const uint32_t qpair_u32 = smem_u32(qpair);
  const int bar_id = 1 + pair;

  int32_t o_i[2][NT_O / 2][4];  // [mt][own 16 n-tiles]
#pragma unroll
  for (int mt = 0; mt < 2; ++mt)
#pragma unroll
    for (int i = 0; i < NT_O / 2; ++i) o_i[mt][i][0] = o_i[mt][i][1] = o_i[mt][i][2] = o_i[mt][i][3] = 0;
  float m_r[2][2], l_r[2][2];
#pragma unroll
  for (int mt = 0; mt < 2; ++mt) { m_r[mt][0] = m_r[mt][1] = -1e30f; l_r[mt][0] = l_r[mt][1] = 0.f; }
  constexpr float L_FLUSH = 49152.f;  // the same bound as the main kernel's; its comment derives it
  constexpr float MAGIC = 8388608.f;
  constexpr int I2F_BIAS = 0x4B400000;
  constexpr float I2F_MAGIC = 12582912.f;

  __syncthreads();  // LUTs and the pair Q tile visible
  if (n_tiles > 0) {
    if (PRING) {
#pragma unroll
      for (int r = 0; r < (PRING ? PRING : 1); ++r) {
        if (r < n_codec) {
          prefetch_pages(r);
          issue_raw(r);
        }
      }
      if (PRING < n_codec) prefetch_pages(PRING);
      asm volatile("cp.async.wait_group %0;\n" ::"n"(PRING ? PRING - 1 : 0));
      ring_fetch(0);
      decode_store(0);
    } else {
      prefetch_pages(0);
      load_raw();
      if (1 < n_codec) prefetch_pages(1);
      decode_store(0);
      if (1 < n_codec) load_raw();
      if (2 < n_codec) prefetch_pages(2);
    }
  }

  for (int j = 0; j < n_tiles; ++j) {
    const int stage = j & 1;
    __syncthreads();
    auto produce_next = [&]() {
      if (j + 1 < n_codec) {
        if (PRING) {
          if (j + PRING - 1 < n_codec) asm volatile("cp.async.wait_group %0;\n" ::"n"(PRING ? PRING - 2 : 0));
          else cp_async_wait_all();
          ring_fetch(j + 1);
          decode_store(stage ^ 1);
          if (j + PRING < n_codec) {
            issue_raw(j + PRING);
            if (j + PRING + 1 < n_codec) prefetch_pages(j + PRING + 1);
          }
        } else {
          decode_store(stage ^ 1);
          if (j + 2 < n_codec) load_raw();
          if (j + 3 < n_codec) prefetch_pages(j + 3);
        }
      }
    };
    const bool produce_first = NI8_PHASE ? ((warp >> 2) & 1) != 0 : (warp & 1) != 0;
    if (produce_first) produce_next();

    // -- S = Q K^T for both m-tiles over the own 16 keys ---------------------
    int32_t s_acc[2][2][4];
#pragma unroll
    for (int mt = 0; mt < 2; ++mt)
#pragma unroll
      for (int nt = 0; nt < 2; ++nt) s_acc[mt][nt][0] = s_acc[mt][nt][1] = s_acc[mt][nt][2] = s_acc[mt][nt][3] = 0;
    const uint32_t kbase = k_sm_u32 + stage * K_STAGE;
#pragma unroll
    for (int ks = 0; ks < KSTEPS_S8; ++ks) {
      uint32_t bfrag[4], qa1[4];
      ldsm_x4(bfrag, kbase + k_row_lane * K8_ROW + (((2 * ks) ^ k_xor) << 4));
      if (NI8_PAIR_QREG) {
#pragma unroll
        for (int i = 0; i < 4; ++i) qa1[i] = qa1r[NI8_PAIR_QREG ? ks : 0][i];
      } else {
        ldsm_x4(qa1, qpair_u32 + q_row_lane * K8_ROW + (((2 * ks) ^ q_xor) << 4));
      }
      mma_s8(s_acc[0][0], qa0[ks], bfrag[0], bfrag[1]);
      mma_s8(s_acc[0][1], qa0[ks], bfrag[2], bfrag[3]);
      mma_s8(s_acc[1][0], qa1, bfrag[0], bfrag[1]);
      mma_s8(s_acc[1][1], qa1, bfrag[2], bfrag[3]);
    }
    const float* kss = ks_sm + stage * TN + half * 16;
    const float* vfs = vf_sm + stage * TN + half * 16;
    float sc[2][2][4];
#pragma unroll
    for (int nt = 0; nt < 2; ++nt) {
      const float2 kp = *reinterpret_cast<const float2*>(kss + nt * 8 + 2 * c);
#pragma unroll
      for (int mt = 0; mt < 2; ++mt) {
        const float sx = qs[mt][0] * kp.x, sy = qs[mt][0] * kp.y, sx8 = qs[mt][1] * kp.x, sy8 = qs[mt][1] * kp.y;
        sc[mt][nt][0] = fmaf(__int_as_float(s_acc[mt][nt][0] + I2F_BIAS), sx, -I2F_MAGIC * sx);
        sc[mt][nt][1] = fmaf(__int_as_float(s_acc[mt][nt][1] + I2F_BIAS), sy, -I2F_MAGIC * sy);
        sc[mt][nt][2] = fmaf(__int_as_float(s_acc[mt][nt][2] + I2F_BIAS), sx8, -I2F_MAGIC * sx8);
        sc[mt][nt][3] = fmaf(__int_as_float(s_acc[mt][nt][3] + I2F_BIAS), sy8, -I2F_MAGIC * sy8);
      }
    }
    const int key0 = j * TN + half * 16;
    if ((key0 + 15) > lim_warp_min || (key0 + 16) > n_codec_keys) {
#pragma unroll
      for (int nt = 0; nt < 2; ++nt) {
        const int key = key0 + nt * 8 + 2 * c;
#pragma unroll
        for (int mt = 0; mt < 2; ++mt) {
          if (key > lim[mt][0] || key >= n_codec_keys) sc[mt][nt][0] = -1e30f;
          if (key + 1 > lim[mt][0] || key + 1 >= n_codec_keys) sc[mt][nt][1] = -1e30f;
          if (key > lim[mt][1] || key >= n_codec_keys) sc[mt][nt][2] = -1e30f;
          if (key + 1 > lim[mt][1] || key + 1 >= n_codec_keys) sc[mt][nt][3] = -1e30f;
        }
      }
    }
    // -- row max: own half, then agreed with the partner through smem ----------
    float mx[2][2];
#pragma unroll
    for (int mt = 0; mt < 2; ++mt) {
      mx[mt][0] = fmaxf(fmaxf(sc[mt][0][0], sc[mt][0][1]), fmaxf(sc[mt][1][0], sc[mt][1][1]));
      mx[mt][1] = fmaxf(fmaxf(sc[mt][0][2], sc[mt][0][3]), fmaxf(sc[mt][1][2], sc[mt][1][3]));
#pragma unroll
      for (int h = 0; h < 2; ++h) {
        mx[mt][h] = fmaxf(mx[mt][h], __shfl_xor_sync(0xffffffffu, mx[mt][h], 1));
        mx[mt][h] = fmaxf(mx[mt][h], __shfl_xor_sync(0xffffffffu, mx[mt][h], 2));
      }
    }
    float* xm_own = xmax + ((stage * NPAIRS + pair) * 2 + half) * 32;
    float* xm_oth = xmax + ((stage * NPAIRS + pair) * 2 + (half ^ 1)) * 32;
    if (c == 0) {
#pragma unroll
      for (int mt = 0; mt < 2; ++mt) { xm_own[mt * 16 + g] = mx[mt][0]; xm_own[mt * 16 + 8 + g] = mx[mt][1]; }
    }
    pair_bar(bar_id);
#pragma unroll
    for (int mt = 0; mt < 2; ++mt) {
      mx[mt][0] = fmaxf(mx[mt][0], xm_oth[mt * 16 + g]);
      mx[mt][1] = fmaxf(mx[mt][1], xm_oth[mt * 16 + 8 + g]);
    }
    // -- integer-grid max update, exact shifts on the own O columns -------------
#pragma unroll
    for (int mt = 0; mt < 2; ++mt) {
#pragma unroll
      for (int h = 0; h < 2; ++h) {
        if (mx[mt][h] > m_r[mt][h]) {
          const float mq = ceilf(mx[mt][h]);
          const int k = min((int)fminf(mq - m_r[mt][h], 31.f), 31);
          l_r[mt][h] *= exp2f(-(float)k);
#pragma unroll
          for (int nt = 0; nt < NT_O / 2; ++nt) { o_i[mt][nt][2 * h] >>= k; o_i[mt][nt][2 * h + 1] >>= k; }
          m_r[mt][h] = mq;
        } else if (l_r[mt][h] > L_FLUSH) {
          l_r[mt][h] *= 0.5f;
#pragma unroll
          for (int nt = 0; nt < NT_O / 2; ++nt) { o_i[mt][nt][2 * h] >>= 1; o_i[mt][nt][2 * h + 1] >>= 1; }
          m_r[mt][h] += 1.f;
        }
      }
    }
    // -- P for the own 16 keys, exchanged with the partner -----------------------
    uint32_t pa[2][4];
    uint32_t* xp_own = xp + (((stage * NPAIRS + pair) * 2 + half) * 2) * 64;
    uint32_t* xp_oth = xp + (((stage * NPAIRS + pair) * 2 + (half ^ 1)) * 2) * 64;
#pragma unroll
    for (int mt = 0; mt < 2; ++mt) {
      const float2 vf0 = *reinterpret_cast<const float2*>(vfs + 2 * c);
      const float2 vf1 = *reinterpret_cast<const float2*>(vfs + 8 + 2 * c);
      const float p00 = exp2f(sc[mt][0][0] - m_r[mt][0]), p01 = exp2f(sc[mt][0][1] - m_r[mt][0]);
      const float p02 = exp2f(sc[mt][0][2] - m_r[mt][1]), p03 = exp2f(sc[mt][0][3] - m_r[mt][1]);
      const float p10 = exp2f(sc[mt][1][0] - m_r[mt][0]), p11 = exp2f(sc[mt][1][1] - m_r[mt][0]);
      const float p12 = exp2f(sc[mt][1][2] - m_r[mt][1]), p13 = exp2f(sc[mt][1][3] - m_r[mt][1]);
      l_r[mt][0] += p00 + p01 + p10 + p11;
      l_r[mt][1] += p02 + p03 + p12 + p13;
      const uint32_t u00 = __float_as_uint(fmaf(p00, vf0.x, MAGIC)), u01 = __float_as_uint(fmaf(p01, vf0.y, MAGIC));
      const uint32_t u02 = __float_as_uint(fmaf(p02, vf0.x, MAGIC)), u03 = __float_as_uint(fmaf(p03, vf0.y, MAGIC));
      const uint32_t u10 = __float_as_uint(fmaf(p10, vf1.x, MAGIC)), u11 = __float_as_uint(fmaf(p11, vf1.y, MAGIC));
      const uint32_t u12 = __float_as_uint(fmaf(p12, vf1.x, MAGIC)), u13 = __float_as_uint(fmaf(p13, vf1.y, MAGIC));
      // own half = slots 16*half .. +15: a-frag regs {2*half, 2*half+1}
      const uint32_t own0 = __byte_perm(__byte_perm(u00, u01, 0x0040), __byte_perm(u10, u11, 0x0040), 0x5410);
      const uint32_t own1 = __byte_perm(__byte_perm(u02, u03, 0x0040), __byte_perm(u12, u13, 0x0040), 0x5410);
      xp_own[(mt * 32 + lane) * 2] = own0;
      xp_own[(mt * 32 + lane) * 2 + 1] = own1;
      pa[mt][2 * half] = own0;
      pa[mt][2 * half + 1] = own1;
    }
    pair_bar(bar_id);
#pragma unroll
    for (int mt = 0; mt < 2; ++mt) {
      pa[mt][2 * (half ^ 1)] = xp_oth[(mt * 32 + lane) * 2];
      pa[mt][2 * (half ^ 1) + 1] = xp_oth[(mt * 32 + lane) * 2 + 1];
    }
    // -- O_i32 += P V over all 32 keys, own 128 columns --------------------------
    const uint32_t v8base = v_sm_u32 + stage * V_STAGE + v8_key_lane * K8_ROW;
    const int kx = v8_key_lane & 7;
#pragma unroll
    for (int ch = 0; ch < NT_O / 4; ++ch) {  // 8 chunks of 16 dims = own 128 columns
      uint32_t r[4];
      ldsm_x4_trans(r, v8base + (((half * 8 + ch) ^ kx) << 4));
      const uint32_t bE0 = __byte_perm(r[0], r[1], 0x6420);
      const uint32_t bO0 = __byte_perm(r[0], r[1], 0x7531);
      const uint32_t bE1 = __byte_perm(r[2], r[3], 0x6420);
      const uint32_t bO1 = __byte_perm(r[2], r[3], 0x7531);
#pragma unroll
      for (int mt = 0; mt < 2; ++mt) {
        mma_u8s8(o_i[mt][2 * ch], pa[mt], bE0, bE1);
        mma_u8s8(o_i[mt][2 * ch + 1], pa[mt], bO0, bO1);
      }
    }
    if (!produce_first) produce_next();
  }

  // ---- epilogue: row sums across the pair, codec column order -> natural ----
#pragma unroll
  for (int mt = 0; mt < 2; ++mt)
#pragma unroll
    for (int h = 0; h < 2; ++h) {
      l_r[mt][h] += __shfl_xor_sync(0xffffffffu, l_r[mt][h], 1);
      l_r[mt][h] += __shfl_xor_sync(0xffffffffu, l_r[mt][h], 2);
    }
  float* xl_own = xl + (pair * 2 + half) * 32;
  float* xl_oth = xl + (pair * 2 + (half ^ 1)) * 32;
  if (c == 0) {
#pragma unroll
    for (int mt = 0; mt < 2; ++mt) { xl_own[mt * 16 + g] = l_r[mt][0]; xl_own[mt * 16 + 8 + g] = l_r[mt][1]; }
  }
  pair_bar(bar_id);
  const int src_lo = (lane & ~3) | (c >> 1);
  const int src_hi = (lane & ~3) | (2 + (c >> 1));
  const bool odd = (c & 1) != 0;
  constexpr float LN2 = 0.6931471805599453f;
#pragma unroll
  for (int mt = 0; mt < 2; ++mt) {
    const float lt0 = l_r[mt][0] + xl_oth[mt * 16 + g];
    const float lt1 = l_r[mt][1] + xl_oth[mt * 16 + 8 + g];
    const float inv0 = lt0 > 0.f ? 1.f / lt0 : 0.f;
    const float inv1 = lt1 > 0.f ? 1.f / lt1 : 0.f;
    const bool valid0 = row_of(mt, 0) < rows_total;
    const bool valid1 = row_of(mt, 1) < rows_total;
    const size_t qr0 = q_row_index(row_of(mt, 0)), qr1 = q_row_index(row_of(mt, 1));
    __nv_bfloat16* og = p.out + qr0 * D + half * 128;
    __nv_bfloat16* og8 = p.out + qr1 * D + half * 128;
#pragma unroll
    for (int ch = 0; ch < NT_O / 4; ++ch) {
      float e[4], o[4];
#pragma unroll
      for (int i = 0; i < 4; ++i) {
        e[i] = (float)o_i[mt][2 * ch][i] * o_unit;
        o[i] = (float)o_i[mt][2 * ch + 1][i] * o_unit;
      }
      float a[4], bb[4];
#pragma unroll
      for (int i = 0; i < 4; i += 2) {
        const float e0l = __shfl_sync(0xffffffffu, e[i], src_lo), e1l = __shfl_sync(0xffffffffu, e[i + 1], src_lo);
        const float o0l = __shfl_sync(0xffffffffu, o[i], src_lo), o1l = __shfl_sync(0xffffffffu, o[i + 1], src_lo);
        const float e0h = __shfl_sync(0xffffffffu, e[i], src_hi), e1h = __shfl_sync(0xffffffffu, e[i + 1], src_hi);
        const float o0h = __shfl_sync(0xffffffffu, o[i], src_hi), o1h = __shfl_sync(0xffffffffu, o[i + 1], src_hi);
        a[i] = odd ? e1l : e0l;
        a[i + 1] = odd ? o1l : o0l;
        bb[i] = odd ? e1h : e0h;
        bb[i + 1] = odd ? o1h : o0h;
      }
      const int colA = ch * 16 + 2 * c;
      const int colB = ch * 16 + 8 + 2 * c;
      if (valid0) {
        *reinterpret_cast<uint32_t*>(og + colA) = pack_bf16x2(a[0] * inv0, a[1] * inv0);
        *reinterpret_cast<uint32_t*>(og + colB) = pack_bf16x2(bb[0] * inv0, bb[1] * inv0);
      }
      if (valid1) {
        *reinterpret_cast<uint32_t*>(og8 + colA) = pack_bf16x2(a[2] * inv1, a[3] * inv1);
        *reinterpret_cast<uint32_t*>(og8 + colB) = pack_bf16x2(bb[2] * inv1, bb[3] * inv1);
      }
    }
    if (p.lse != nullptr && c == 0 && half == 0) {
      if (valid0) p.lse[qr0] = (m_r[mt][0] + log2f(lt0)) * LN2;
      if (valid1) p.lse[qr1] = (m_r[mt][1] + log2f(lt1)) * LN2;
    }
  }
}
#endif  // NI8_PAIR

}  // namespace

// The kernels and constants the launch pipeline reads, by role.
#include "_turbo_attn_int8_kernels.cuh"

#ifndef TQ_DEVICE_ONLY
void tkv_ni8_inproc(Ni8Meta* m, Ni8Kernels* k) {
  *m = ni8_meta_value();
  *k = ni8_kernel_table();
}
#endif  // TQ_DEVICE_ONLY
