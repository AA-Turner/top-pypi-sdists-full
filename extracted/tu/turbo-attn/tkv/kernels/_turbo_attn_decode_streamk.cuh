// SPDX-License-Identifier: Apache-2.0
// The stream-K decode body (docs/decode-unified-body.md): a persistent grid
// whose CTAs each stream an equal share of the step's 16-token sub-tiles
// across (sequence, head group) units, with the mma fragments built straight
// from the landed code bytes (_turbo_attn_mma_walk.cuh) and a fused combine:
// a unit split over several CTAs merges in an arrival-ordered tree of fan-in
// TQ_SK_FANIN, the last arriver of each node merging it, so no merge kernel
// runs and no CTA ever waits for another.
//
// This build: the shared latent (MlaDecodeLoader), V = K, 4-bit codes, a bf16
// RoPE tail; head_dim D = kSlice * kDW. Q enters as one 16-bit term, P as one
// fp16 term (docs/decode-unified-body.md, "Measured basis").
//
// Work. Unit u = (sequence b, head group h) owns sub-tiles [lo / 16,
// ceil(hi / 16)) of its scan range; units are laid end to end (b-major) into
// W sub-tiles, and CTA i takes [i W / P, (i + 1) W / P). Where a CTA's range
// cuts a unit, its piece is a partial (o, m, d) in slot 2 i (its first piece)
// or 2 i + 1 (its last); a unit inside one CTA is finished by it.
//
// A sub-tile of a page is 16 whole slots, contiguous and 16-byte aligned, so
// a ring stage is one copy of 16 x kSlot bytes; a 16-byte pad every kSlot / 16
// chunks skews rows across SMEM banks.
//
// CTA: kG token groups, each kDW slice warps x kHG head groups; a group walks
// its sub-tiles of a piece (every kG-th) with one barrier per sub-tile: the
// slices' partial scores meet in a double-buffered exchange, and the same
// barrier lands the next ring stage. The groups merge in SMEM per piece.
#pragma once

#include "_turbo_attn_mma_walk.cuh"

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

#ifndef TQ_DECODE_STREAMK
#define TQ_DECODE_STREAMK 0
#endif
#ifndef TQ_SK_GROUPS
#define TQ_SK_GROUPS 2
#endif
#ifndef TQ_SK_STAGES
#define TQ_SK_STAGES 3
#endif
// Resident CTAs per SM the register budget is held to.
#ifndef TQ_SK_MINB
#define TQ_SK_MINB 2
#endif
// Head dims per warp: a narrower slice holds fewer K fragment, Q and O
// registers per warp (more warps walk a sub-tile, more exchange per score).
// Development override of the exchange form (-1: by kSmemCap; 0 per-slice; 1 adds).
#ifndef TQ_SK_XATOMIC
#define TQ_SK_XATOMIC -1
#endif
#ifndef TQ_SK_SLICE
#define TQ_SK_SLICE 128
#endif
// Warp sets a slice's n-tiles split over: each set decodes the slice's K/V
// from the landed stage and runs its own n-tiles, so a warp holds fewer O
// and Q registers and more warps hide the latency.
#ifndef TQ_SK_NSETS
#define TQ_SK_NSETS 1
#endif
#ifndef TQ_SK_MIN_TILES
#define TQ_SK_MIN_TILES 0
#endif
#ifndef TQ_SK_FANIN
#define TQ_SK_FANIN 8
#endif

namespace tq_sk {
constexpr int kSlice = TQ_SK_SLICE;  // head dims a warp walks
// SMEM a CTA may take: the build arch's per-block opt-in (TKV_SMEM_OPTIN, _smem_budget.py).
constexpr int kSmemCap = TKV_SMEM_OPTIN;
constexpr int kXStride = 20;  // exchange row (floats): conflict-free
constexpr int kLevels = 8;    // tree levels a counter block holds
}  // namespace tq_sk

template <typename Loader>
__host__ __device__ constexpr bool tq_decode_streamk_on()
{
#if TQ_VEC_SIZE_R > 0
    if constexpr (TQ_DECODE_STREAMK == 0) {
        return false;
    } else if constexpr (std::is_same_v<Loader, MlaDecodeLoader>) {
        return TQ_BLOCK_M * BDY <= 32 && K_BIT_WIDTH == 4 && HEAD_DIM_V % tq_sk::kSlice == 0
            && HEAD_DIM_V <= 512 && TAIL_DIM % 2 == 0 && (TAIL_DIM + 31) / 32 <= HEAD_DIM_V / tq_sk::kSlice
            && BDY >= 1 && BDY <= 16 && !EMIT_AGING_SCORES && !TQ_FUSE_Q_ROT;
    } else {
        return false;
    }
#else
    return false;
#endif
}

// The CTA's shape, SMEM map and slot geometry.
struct TqSkShape {
    static constexpr int kD = HEAD_DIM_V;
    static constexpr int kDW = kD / tq_sk::kSlice;
    static constexpr int kCodeBytes = kD * K_BIT_WIDTH / 8;
    static constexpr int kSliceBytes = tq_sk::kSlice * K_BIT_WIDTH / 8;
    static constexpr int kNormOff = kCodeBytes;
    static constexpr int kRopeOff = kCodeBytes + 2;
    static constexpr int kTail = TAIL_DIM;
    static constexpr int kTailSl = (kTail + 31) / 32;
    static constexpr int kSlot = kCodeBytes + 2 + 2 * kTail;
    // Columns: the (row, head) pairs of a KV head's block, row-major,
    // eight to an n-tile (the mma's N); the last tile pads with zero heads.
    static constexpr int kRows = TQ_BLOCK_M;
    static constexpr int kCols = kRows * BDY;
    static constexpr int kHG = (kCols + 7) / 8;  // n-tiles
    static constexpr int kHP = 8 * kHG;           // columns with the pad
    // A warp per slice and n-tile set: it decodes its slice's fragments once
    // a sub-tile and runs its set's n-tiles against them.
    static constexpr int kNS = kHG % TQ_SK_NSETS == 0 ? TQ_SK_NSETS : 1;
    static constexpr int kHGL = kHG / kNS;  // n-tiles a warp runs
    static constexpr int kGroupWarps = kDW * kNS;
    // Token groups: as asked, as far as 32 warps hold them.
    static constexpr int kG = TQ_SK_GROUPS * kGroupWarps <= 32 ? TQ_SK_GROUPS : 32 / kGroupWarps;
    static constexpr int kStages = TQ_SK_STAGES;
    // Fewest sub-tiles a CTA takes (each group a few, its ring in flight).
    static constexpr int kMinTiles = TQ_SK_MIN_TILES > 0 ? TQ_SK_MIN_TILES : 2 * kG;
    static constexpr int kWarps = kG * kGroupWarps;
    static constexpr int kThreads = 32 * kWarps;
    // A stage: 16 slots; chunk c of them lands at chunk c + c / kPRC.
    static constexpr int kPRC = kSlot / 16;
    static constexpr int kPeriod = 16 * kPRC;
    static constexpr int kChunks = 16 * kSlot / 16;
    static constexpr int kStageBytes = 16 * (kChunks + (kChunks - 1) / kPRC + 1);
    static constexpr int kRowPitch = kSlot + 16;
    static constexpr int kTabBytes = 256 * 4;
    static constexpr int kRingBytes = kG * kStages * kStageBytes;
    // Exchange of the slices' partial scores: a buffer per slice,
    // [group][buffer of 2][n-tile][slice][column][token], summed by the
    // reader. Every score is rewritten before it is read, so it shares the
    // pieces' O merge region (rows of kD + 4 floats) with the ring. Where
    // that outgrows kSmemCap the slices add into one [group][buffer of 3]
    // [n-tile][column][token] past the region instead (the third buffer is
    // zeroed while the other two are in use, so it outlives a merge): less
    // SMEM, but the adds contend.
    static constexpr int kOBytes = kHP * (kD + 4) * 4;
    static constexpr int kXSliceBytes = kG * 2 * kHG * kDW * 8 * tq_sk::kXStride * 4;
    static constexpr int kSliceRegion =
        kRingBytes + kXSliceBytes > kOBytes ? kRingBytes + kXSliceBytes : kOBytes;
    static constexpr bool kXAtomic = TQ_SK_XATOMIC >= 0
        ? TQ_SK_XATOMIC != 0 : kTabBytes + kSliceRegion > tq_sk::kSmemCap;
    static constexpr int kXBufs = kXAtomic ? 3 : 2;
    static constexpr int kXSlices = kXAtomic ? 1 : kDW;
    static constexpr int kXBuf = kHG * kXSlices * 8 * tq_sk::kXStride;
    static constexpr int kXFloats = kG * kXBufs * kXBuf;
    static constexpr int kRingRegion = kXAtomic
        ? (kRingBytes > kOBytes ? kRingBytes : kOBytes) : kSliceRegion;
    // The exchange's offset from the ring region.
    static constexpr int kXOff = kXAtomic ? kRingRegion : kRingBytes;
    static constexpr int kSmem = kTabBytes + kRingRegion + (kXAtomic ? kXFloats * 4 : 0);
    // Checked only where the body is built: every decode build includes this header.
    static constexpr bool kOn = tq_decode_streamk_on<MlaDecodeLoader>();
    static_assert(!kOn || kSlot % 2 == 0, "slots are 2-byte aligned");
    static_assert(!kOn || (kSlot - kPeriod) * 15 + kRopeOff <= kPeriod,
                  "a row's codes and norm never cross a pad");
    static_assert(!kOn || kSlot - kPeriod < 16, "a row crosses at most one pad");
    static_assert(!kOn || (kWarps <= 32 && kG + 1 <= 16), "threads and named barriers");
};

namespace tq_sk {

// The CTA whose range holds sub-tile x.
__device__ __forceinline__ int cta_of(int64_t x, int64_t W, int P)
{
    return (int)(((x + 1) * P - 1) / W);
}
__device__ __forceinline__ int64_t cta_start(int i, int64_t W, int P)
{
    return (int64_t)i * W / P;
}

__device__ __forceinline__ void group_bar(int id, int threads)
{
    asm volatile("bar.sync %0, %1;" :: "r"(id), "r"(threads) : "memory");
}

// (2^e, 2^-e) with x * 2^-e in [0.5, 1) (x > 0 finite).
__device__ __forceinline__ void pow2_bracket(float x, float& up, float& down)
{
    int e = ((__float_as_int(x) >> 23) & 0xff) - 126;
    e = min(126, max(-125, e));
    up = __int_as_float((127 + e) << 23);
    down = __int_as_float((127 - e) << 23);
}

__device__ __forceinline__ float bf16_bits_to_float(uint32_t b)
{
    return __uint_as_float(b << 16);
}

}  // namespace tq_sk

// One sequence's scan range: tokens [lo, hi).
struct TqSkSeq {
    int p_start, lo, hi, n;  // n: sub-tiles, 0 for an empty range
};

__device__ __forceinline__ TqSkSeq tq_sk_seq(const int32_t* __restrict__ page_indptr,
                                             const int32_t* __restrict__ lpl, int b,
                                             int page_size, int sliding_window)
{
    TqSkSeq s;
    s.p_start = page_indptr[b];
    const int np = page_indptr[b + 1] - s.p_start;
    s.hi = np > 0 ? (np - 1) * page_size + lpl[b] : 0;
    // Row r of a block of kRows ends at hi - kRows + 1 + r; row 0's window
    // reaches lowest.
    s.lo = sliding_window > 0 ? max(0, s.hi - (TQ_BLOCK_M - 1) - sliding_window) : 0;
    s.n = s.hi > s.lo ? (s.hi + 15) / 16 - s.lo / 16 : 0;
    return s;
}

template <typename Loader, typename RangePolicy>
__global__ void __launch_bounds__(TqSkShape::kThreads, TQ_SK_MINB)
tq_decode_streamk_kernel(
    const TqIoDtype* __restrict__ q, const uint8_t* __restrict__ cache,
    typename Loader::LoaderTensors lt,
    const int32_t* __restrict__ page_indices, const int32_t* __restrict__ page_indptr,
    const int32_t* __restrict__ last_page_len,
    float* __restrict__ partial_o, float* __restrict__ partial_lse,
    const int64_t page_stride, const int num_seqs, const int num_kv_heads, const int page_size,
    const int q_stride_n, const int q_stride_h, const int sliding_window, TqFinal fin,
    const int q_stride_r, const int o_stride_r, const int lse_stride_r)
{
    if constexpr (!tq_decode_streamk_on<Loader>()) {
        return;
    } else {
    using namespace tq_mma;
    using Sh = TqSkShape;
    constexpr int D = Sh::kD, kDW = Sh::kDW, kHG = Sh::kHG, kHP = Sh::kHP, kG = Sh::kG;
    constexpr int kStages = Sh::kStages, kGroupThreads = Sh::kGroupWarps * 32;
    constexpr int kThreads = Sh::kThreads, kNJ = tq_sk::kSlice / 16;
    constexpr int F = TQ_SK_FANIN;
    constexpr int kOStride = D + 4;  // SMEM O row: conflict-free store_o
    static_assert(kHP * kOStride * 4 <= Sh::kRingRegion, "the piece O must fit its region");

    extern __shared__ __align__(128) uint8_t smem_raw[];
    uint8_t* smem = smem_raw;
    uint32_t* tab2 = reinterpret_cast<uint32_t*>(smem);
    uint8_t* rings = smem + Sh::kTabBytes;
    float* xbuf = reinterpret_cast<float*>(rings + Sh::kXOff);
    __shared__ float s_m[kG][kHP], s_d[kG][kHP];
    __shared__ float s_M[kHP], s_D[kHP];
    __shared__ float s_w[TQ_SK_FANIN][kHP];  // a tree node's member weights
    __shared__ int s_x[TQ_SK_FANIN];         // and slots
    __shared__ float s_tsc;
    __shared__ int s_flag;
    __shared__ long long s_wsum[32];
    __shared__ long long s_start[2];  // the sequence holding a0, its units' first sub-tile

    const int tid = threadIdx.x + threadIdx.y * blockDim.x;
    const int lane = tid & 31, w = tid >> 5;
    const int g = lane >> 2, qd = lane & 3;
    const int grp = w / Sh::kGroupWarps;
    const int wi = w % Sh::kGroupWarps;
    const int sl = wi % kDW, ns = wi / kDW;
    constexpr int kHGL = Sh::kHGL;
    const int tg = tid - grp * kGroupThreads;
    const int cta = blockIdx.x;

    // ── table: the pair table at a power-of-two scale putting its largest
    // entry in [2^14, 2^15); the score and P.V undo it (qu_a / qu_b, upt).
    if (w == 0) {
        float mx = lane < 16 ? fabsf(lt.k_centroids[lane]) : 0.0f;
        #pragma unroll
        for (int o = 16; o > 0; o >>= 1) mx = fmaxf(mx, __shfl_xor_sync(kFull, mx, o));
        float up = 1.0f, down = 1.0f;
        if (mx > 0.0f) tq_sk::pow2_bracket(mx, up, down);
        if (lane == 0) s_tsc = down * 16384.0f;
    }
    __syncthreads();
    const float tsc = s_tsc;
    pair_table_store(tab2, lt.k_centroids, tsc, tid, kThreads);

    // ── the step's work: W sub-tiles over (sequence, head group) units.
    long long mine = 0;
    for (int b = tid; b < num_seqs; b += kThreads)
        mine += tq_sk_seq(page_indptr, last_page_len, b, page_size, sliding_window).n;
    #pragma unroll
    for (int o = 16; o > 0; o >>= 1) mine += __shfl_xor_sync(kFull, mine, o);
    if (lane == 0) s_wsum[w] = mine;
    __syncthreads();
    long long tot = 0;
    for (int i = 0; i < Sh::kWarps; ++i) tot += s_wsum[i];
    const int64_t W = tot * num_kv_heads;
    // Pre-wait complete (centroid pair table + step work count W are independent
    // of the preceding kernel); wait for predecessor and release dependents now.
    tq_pdl_enter();
    // A context-parallel rank can own no KV tokens for a live sequence.
    // No work unit will visit that sequence. Its attention value is zero,
    // and its log-normalizer is the sink alone (or -inf without a sink).
    for (int b = cta; b < num_seqs; b += gridDim.x) {
        if (tq_sk_seq(page_indptr, last_page_len, b, page_size, sliding_window).n != 0)
            continue;
        const int heads = num_kv_heads * BDY;
        for (int col = 0; col < Sh::kRows * heads; ++col) {
            const int r = col / heads, h = col % heads;
            const int64_t off = (int64_t)b * fin.o_stride_n + (int64_t)r * o_stride_r
                              + (int64_t)h * fin.o_stride_h;
            for (int d = tid; d < D; d += kThreads) {
                if (fin.o_float) reinterpret_cast<float*>(fin.o)[off + d] = 0.0f;
                else fin.o[off + d] = tq_float2elem<TqIoDtype>(0.0f);
            }
            if (tid == 0 && fin.lse != nullptr)
                fin.lse[(int64_t)b * fin.lse_stride_n + (int64_t)r * lse_stride_r + h] =
                    fin.sink.ptr == nullptr ? -INFINITY :
                    fin.sink.ptr[(b * Sh::kRows + r) * fin.sink.row_stride + h];
        }
    }
    if (W == 0) return;
    // CTAs that share the work: the grid, but no fewer than kMinTiles
    // sub-tiles each, so a short step does not pay a partial and a merge
    // level per sub-tile. From the live W, so a captured graph follows it.
    const int P = (int)min((int64_t)gridDim.x, (W + Sh::kMinTiles - 1) / Sh::kMinTiles);
    if (cta >= P) return;
    const int64_t a0 = tq_sk::cta_start(cta, W, P), a1 = tq_sk::cta_start(cta + 1, W, P);
    if (a1 <= a0) return;

    // The sequence holding sub-tile a0: warp 0 scans 32 sequences a round.
    if (w == 0) {
        int64_t run = 0;
        int found = -1;
        int64_t base = 0;
        for (int b0 = 0; b0 < num_seqs && found < 0; b0 += 32) {
            const int b = b0 + lane;
            const int64_t n = b < num_seqs
                ? (int64_t)tq_sk_seq(page_indptr, last_page_len, b, page_size, sliding_window).n
                      * num_kv_heads
                : 0;
            int64_t inc = n;
            #pragma unroll
            for (int o = 1; o < 32; o <<= 1) {
                const int64_t y = __shfl_up_sync(kFull, inc, o);
                if (lane >= o) inc += y;
            }
            const bool hit = n > 0 && run + inc > a0;
            const unsigned m = __ballot_sync(kFull, hit);
            if (m) {
                const int l = __ffs(m) - 1;
                found = b0 + l;
                base = run + __shfl_sync(kFull, inc - n, l);
            }
            run += __shfl_sync(kFull, inc, 31);
        }
        if (lane == 0) {
            s_start[0] = found;
            s_start[1] = base;
        }
    }
    __syncthreads();
    int b = (int)s_start[0];
    int64_t ubase = s_start[1];  // first sub-tile of sequence b's units

    TqSkSeq sq = tq_sk_seq(page_indptr, last_page_len, b, page_size, sliding_window);
    int kvh = (int)((a0 - ubase) / sq.n);
    int64_t pos = a0;
    const float qscale = lt.q_scale;
    uint8_t* myring = rings + grp * kStages * Sh::kStageBytes;
    float* xg = xbuf + grp * Sh::kXBufs * Sh::kXBuf;
    const int rb0 = g * Sh::kRowPitch, rb1 = (g + 8) * Sh::kRowPitch;

    while (pos < a1) {
        const int64_t p_u = ubase + (int64_t)kvh * sq.n;  // the unit's first sub-tile
        const int s0 = (int)(pos - p_u);
        const int s1 = (int)min((int64_t)sq.n, a1 - p_u);
        const int sbase = sq.lo / 16;  // sub-tile 0's index in the sequence
        const int head0 = kvh * BDY;

        // ── Q of this warp's slice for every n-tile, one 16-bit term each.
        // Lane column c = 8 n + g is row c / BDY, head c % BDY.
        uint32_t qf[kHGL][2 * kNJ];
        uint32_t qt[kHGL][4];
        float qu_a[kHGL], qu_b[kHGL], qt_a[kHGL], qt_b[kHGL];
        #pragma unroll
        for (int nl = 0; nl < kHGL; ++nl) {
            const int n = ns * kHGL + nl;
            const int c = n * 8 + g;
            const bool real = c < Sh::kCols;
            const TqIoDtype* qrow = q + (int64_t)b * q_stride_n + (int64_t)(c / BDY) * q_stride_r
                                  + (int64_t)(head0 + c % BDY) * q_stride_h;
            const float qu = build_q_frags_from<tq_sk::kSlice, 1, __half>(
                [&](int cc) -> float2 {
                    if (!real) return make_float2(0.f, 0.f);
                    const int d = sl * tq_sk::kSlice + 8 * cc + 2 * qd;
                    return make_float2(tq_elem2float(qrow[d]), tq_elem2float(qrow[d + 1]));
                },
                [&](int i, uint32_t word) { qf[nl][i] = word; });
            // The pair table holds entries times tsc (a power of two).
            qu_a[nl] = __shfl_sync(kFull, qu, 8 * qd) / tsc;
            qu_b[nl] = __shfl_sync(kFull, qu, 8 * qd + 4) / tsc;
            qt[nl][0] = qt[nl][1] = qt[nl][2] = qt[nl][3] = 0u;
            qt_a[nl] = qt_b[nl] = 0.0f;
            if (sl < Sh::kTailSl) {
                const float tu = build_q_frags_from<32, 1, __nv_bfloat16>(
                    [&](int cc) -> float2 {
                        const int d = sl * 32 + 8 * cc + 2 * qd;
                        if (!real || d >= Sh::kTail) return make_float2(0.f, 0.f);
                        return make_float2(tq_elem2float(qrow[D + d]), tq_elem2float(qrow[D + d + 1]));
                    },
                    [&](int i, uint32_t word) { qt[nl][i] = word; });
                qt_a[nl] = __shfl_sync(kFull, tu, 8 * qd);
                qt_b[nl] = __shfl_sync(kFull, tu, 8 * qd + 4);
            }
        }
        // Each n-tile's lane column g: its row's window [lo, hi) (a padding
        // column takes the last row's).
        int c_lo[kHGL], c_hi[kHGL];
#if TQ_WINDOW_SPAN
        // The unit still walks [lo, hi): the span only lowers row bounds.
        const TqWindowSpan wspan = tq_window_span(lt.window_span, b, sq.hi);
#endif
        #pragma unroll
        for (int nl = 0; nl < kHGL; ++nl) {
            const int n = ns * kHGL + nl;
            const int r = min((n * 8 + g) / BDY, Sh::kRows - 1);
#if TQ_WINDOW_SPAN
            c_hi[nl] = tq_span_causal(wspan, r);
#else
            c_hi[nl] = sq.hi - (Sh::kRows - 1) + r;
#endif
            c_lo[nl] = sliding_window > 0 ? max(0, c_hi[nl] - sliding_window) : 0;
        }

        // ── this group's sub-tiles of the piece: s0 + grp + kG i.
        const int first = s0 + grp;
        const int nmine = first < s1 ? (s1 - first + kG - 1) / kG : 0;
        auto issue = [&](int i) {
            if (i < nmine) {
                const int t0 = (sbase + first + kG * i) * 16;
                const int pidx = page_indices[sq.p_start + t0 / page_size];
                const uint8_t* src = cache + (int64_t)pidx * page_stride
                                   + (int64_t)(t0 % page_size) * Sh::kSlot;
                uint8_t* dst = myring + (i % kStages) * Sh::kStageBytes;
                for (int c = tg; c < Sh::kChunks; c += kGroupThreads)
                    cp_async16(dst + 16 * (c + c / Sh::kPRC), src + 16 * c);
            }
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

        if constexpr (Sh::kXAtomic)
            for (int e = tg; e < Sh::kXBuf; e += kGroupThreads) xg[e] = 0.0f;
        #pragma unroll
        for (int i = 0; i < kStages; ++i) issue(i);
        cp_async_wait<kStages - 1>();
        tq_sk::group_bar(1 + grp, kGroupThreads);
        for (int i = 0; i < nmine; ++i) {
            const uint8_t* st = myring + (i % kStages) * Sh::kStageBytes;
            const int t0 = (sbase + first + kG * i) * 16;
            // K fragments of this slice, straight from the codes, once.
            uint32_t kf[kNJ][4];
            direct_k_frags4<kNJ>(st + rb0 + sl * Sh::kSliceBytes, st + rb1 + sl * Sh::kSliceBytes,
                                 tab2, kf);
            // The tail's bf16 dims, two per word; a dim past the tail is zero
            // (its bytes are the next field's or row's).
            auto tail_word = [&](int r, int rb, int d) -> uint32_t {
                if (d >= Sh::kTail) return 0u;
                const int off = Sh::kRopeOff + 2 * d;
                const int cross = Sh::kPeriod - r * (Sh::kSlot - Sh::kPeriod);
                const uint16_t* p0 = reinterpret_cast<const uint16_t*>(
                    st + rb + off + (off >= cross ? 16 : 0));
                const int off1 = off + 2;
                const uint16_t* p1 = reinterpret_cast<const uint16_t*>(
                    st + rb + off1 + (off1 >= cross ? 16 : 0));
                return (uint32_t)*p0 | ((uint32_t)*p1 << 16);
            };
            uint32_t tw[2][4];
            if (sl < Sh::kTailSl) {
                #pragma unroll
                for (int h = 0; h < 2; ++h) {
                    const int d = sl * 32 + 16 * h + 2 * qd;
                    tw[h][0] = tail_word(g, rb0, d);
                    tw[h][1] = tail_word(g + 8, rb1, d);
                    tw[h][2] = tail_word(g, rb0, d + 8);
                    tw[h][3] = tail_word(g + 8, rb1, d + 8);
                }
            }
            // K's norms (tokens g, g + 8) scale the latent dot; V's (this
            // lane's P tokens 2qd, +1, +8, +9) are read before the barrier
            // frees the stage.
            const float nk0 = tq_sk::bf16_bits_to_float(*reinterpret_cast<const uint16_t*>(st + rb0 + Sh::kNormOff));
            const float nk1 = tq_sk::bf16_bits_to_float(*reinterpret_cast<const uint16_t*>(st + rb1 + Sh::kNormOff));
            float nv[4];
            #pragma unroll
            for (int x = 0; x < 4; ++x) {
                const int r = 2 * qd + (x & 1) + 8 * (x >> 1);
                nv[x] = tq_sk::bf16_bits_to_float(
                    *reinterpret_cast<const uint16_t*>(st + r * Sh::kRowPitch + Sh::kNormOff));
            }
            float* xb = xg + (Sh::kXAtomic ? i % 3 : i & 1) * Sh::kXBuf;
            #pragma unroll
            for (int nl = 0; nl < kHGL; ++nl) {
                const int n = ns * kHGL + nl;
                float lat[4];
                score_frags<kNJ>(kf, qf[nl], lat);
                float tl[4] = {0.f, 0.f, 0.f, 0.f};
                if (sl < Sh::kTailSl) {
                    float ta[4] = {0.f, 0.f, 0.f, 0.f};
                    #pragma unroll
                    for (int h = 0; h < 2; ++h)
                        mma_16816_bf16(ta, tw[h][0], tw[h][1], tw[h][2], tw[h][3], qt[nl][2 * h],
                                       qt[nl][2 * h + 1]);
                    #pragma unroll
                    for (int x = 0; x < 4; ++x) tl[x] = ta[x] * ((x & 1) ? qt_b[nl] : qt_a[nl]);
                }
                float* xs = xb + (n * Sh::kXSlices + (Sh::kXAtomic ? 0 : sl)) * 8 * tq_sk::kXStride;
                #pragma unroll
                for (int x = 0; x < 4; ++x) {
                    const float qu = (x & 1) ? qu_b[nl] : qu_a[nl];
                    const float nk = (x >> 1) ? nk1 : nk0;
                    float* at = xs + (2 * qd + (x & 1)) * tq_sk::kXStride + g + 8 * (x >> 1);
                    const float val = fmaf(lat[x] * qu, nk, tl[x]);
                    if constexpr (Sh::kXAtomic) atomicAdd(at, val);
                    else *at = val;
                }
            }
            // The buffer sub-tile i + 1 adds into: its last reads (sub-tile
            // i - 2) were before the previous barrier.
            if constexpr (Sh::kXAtomic) {
                float* xz = xg + ((i + 1) % 3) * Sh::kXBuf;
                for (int e = tg; e < Sh::kXBuf; e += kGroupThreads) xz[e] = 0.0f;
            }
            // Stage i + 1 landed (this thread's copies), then the barrier:
            // the exchange is whole, stage i + 1 is visible, stage i is free.
            cp_async_wait<kStages - 2>();
            tq_sk::group_bar(1 + grp, kGroupThreads);
            issue(i + kStages);

            // V's norm bracket over the unit's live tokens (every column's
            // window lies inside the unit's), so it is one per lane quad.
            float fmx = 0.0f;
            #pragma unroll
            for (int x = 0; x < 4; ++x) {
                const int t = t0 + 2 * qd + (x & 1) + 8 * (x >> 1);
                if (t >= sq.lo && t < sq.hi) fmx = fmaxf(fmx, nv[x]);
            }
            fmx = fmaxf(fmx, __shfl_xor_sync(kFull, fmx, 1));
            fmx = fmaxf(fmx, __shfl_xor_sync(kFull, fmx, 2));
            float up = 1.0f, down = 1.0f;
            if (fmx > 0.0f) tq_sk::pow2_bracket(fmx, up, down);
            const float upt = up / tsc;
            // ── per n-tile: scores of column g, tokens 2qd + (x & 1) + 8 (x >> 1);
            // the softmax; P's fragments.
            uint32_t ph0[kHGL], ph1[kHGL];
            float sc_a[kHGL], sc_b[kHGL];
            #pragma unroll
            for (int nl = 0; nl < kHGL; ++nl) {
                const int n = ns * kHGL + nl;
                float s[4] = {0.f, 0.f, 0.f, 0.f};
                #pragma unroll
                for (int k = 0; k < Sh::kXSlices; ++k) {
                    const float* rs = xb + ((n * Sh::kXSlices + k) * 8 + g) * tq_sk::kXStride;
                    const float2 v0 = *reinterpret_cast<const float2*>(rs + 2 * qd);
                    const float2 v1 = *reinterpret_cast<const float2*>(rs + 2 * qd + 8);
                    s[0] += v0.x; s[1] += v0.y; s[2] += v1.x; s[3] += v1.y;
                }
                bool live[4];
                float mt = -1e30f;
                #pragma unroll
                for (int x = 0; x < 4; ++x) {
                    const int t = t0 + 2 * qd + (x & 1) + 8 * (x >> 1);
                    live[x] = t >= c_lo[nl] && t < c_hi[nl];
                    s[x] *= qscale;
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
                    pw[x] = live[x] ? p[x] * nv[x] * (down * kPScale) : 0.0f;
                }
                d_run[nl] = fmaf(d_run[nl], sc, (p[0] + p[1]) + (p[2] + p[3]));
                ph0[nl] = h2_bits(__floats2half2_rn(pw[0], pw[1]));
                ph1[nl] = h2_bits(__floats2half2_rn(pw[2], pw[3]));
                sc_a[nl] = __shfl_sync(kFull, sc, 8 * qd);
                sc_b[nl] = __shfl_sync(kFull, sc, 8 * qd + 4);
            }
            // ── O^T += V^T P^T, V^T the transposed K fragments, once per chunk.
            #pragma unroll
            for (int j = 0; j < kNJ; ++j) {
                uint32_t va[4];
                v_frags_from_k(kf[j], va);
                #pragma unroll
                for (int nl = 0; nl < kHGL; ++nl) {
                    float acc[4] = {0.f, 0.f, 0.f, 0.f};
                    mma_16816(acc, va[0], va[1], va[2], va[3], ph0[nl], ph1[nl]);
                    o[nl][j][0] = fmaf(o[nl][j][0], sc_a[nl], acc[0] * upt);
                    o[nl][j][1] = fmaf(o[nl][j][1], sc_b[nl], acc[1] * upt);
                    o[nl][j][2] = fmaf(o[nl][j][2], sc_a[nl], acc[2] * upt);
                    o[nl][j][3] = fmaf(o[nl][j][3], sc_b[nl], acc[3] * upt);
                }
            }
        }
        cp_async_wait<0>();

        // ── the groups' states merge into the piece's (o, m, d) in SMEM.
        __syncthreads();
        #pragma unroll
        for (int nl = 0; nl < kHGL; ++nl) {
            const int n = ns * kHGL + nl;
            const float dq = quad_sum(d_run[nl]);
            if (sl == 0 && qd == 0) {
                s_m[grp][n * 8 + g] = m_run[nl];
                s_d[grp][n * 8 + g] = dq;
            }
        }
        __syncthreads();
        if (tid < kHP) {
            float M = -1e30f;
            #pragma unroll
            for (int k = 0; k < kG; ++k) M = fmaxf(M, s_m[k][tid]);
            float Dn = 0.0f;
            #pragma unroll
            for (int k = 0; k < kG; ++k) Dn += s_d[k][tid] * __expf(s_m[k][tid] - M);
            s_M[tid] = M;
            s_D[tid] = Dn;
        }
        __syncthreads();
        float* obuf = reinterpret_cast<float*>(rings);
        #pragma unroll 1
        for (int k = 0; k < kG; ++k) {
            if (grp == k) {
                #pragma unroll
                for (int nl = 0; nl < kHGL; ++nl) {
                    const int n = ns * kHGL + nl;
                    const int ha = n * 8 + 2 * qd;
                    const float ua = __expf(s_m[grp][ha] - s_M[ha]) * kPUnscale;
                    const float ub = __expf(s_m[grp][ha + 1] - s_M[ha + 1]) * kPUnscale;
                    float* oa = obuf + ha * kOStride + sl * tq_sk::kSlice;
                    float* ob = oa + kOStride;
                    #pragma unroll
                    for (int j = 0; j < kNJ; ++j) {
                        const int d0 = 16 * j + g, d1 = d0 + 8;
                        if (k == 0) {
                            oa[d0] = o[nl][j][0] * ua; ob[d0] = o[nl][j][1] * ub;
                            oa[d1] = o[nl][j][2] * ua; ob[d1] = o[nl][j][3] * ub;
                        } else {
                            oa[d0] += o[nl][j][0] * ua; ob[d0] += o[nl][j][1] * ub;
                            oa[d1] += o[nl][j][2] * ua; ob[d1] += o[nl][j][3] * ub;
                        }
                    }
                }
            }
            __syncthreads();
        }

        // ── finish: alone, the output; else a partial and the merge tree.
        const int i0 = tq_sk::cta_of(p_u, W, P);
        const int i1 = tq_sk::cta_of(p_u + sq.n - 1, W, P);
        const int c_u = i1 - i0 + 1;
        auto slot_of = [&](int x) {
            return 2 * x + ((x == i0 && tq_sk::cta_start(x, W, P) < p_u) ? 1 : 0);
        };
        // Column c is row c / BDY, head c % BDY.
        auto write_out = [&](int c, int d, float v, float Dn) {
            const int qh = head0 + c % BDY;
            float y = Dn > 0.0f ? v / Dn : 0.0f;
            if (fin.out_gate != nullptr) {
                const float g = tq_elem2float(
                    fin.out_gate[(int64_t)(b * Sh::kRows + c / BDY) * fin.out_gate_stride
                                 + qh * LOGICAL_HEAD_DIM + d]);
                y /= (1.0f + __expf(-g));
            }
            const int64_t at = (int64_t)b * fin.o_stride_n + (int64_t)(c / BDY) * o_stride_r
                             + (int64_t)qh * fin.o_stride_h + d;
            if (fin.o_float)
                reinterpret_cast<float*>(fin.o)[at] = __bfloat162float(__float2bfloat16_rn(y));
            else
                fin.o[at] = tq_float2elem<TqIoDtype>(y);
        };
        // Four dims a thread: a merge's loads of all members are in flight at
        // once, so a tree level costs one load latency, not one per member.
        constexpr int D4 = D / 4;
        auto finish_heads = [&](auto&& load4) {
            // s_M / s_D hold the final state; fold the sink and write.
            __syncthreads();
            if (tid < Sh::kCols) {
                float Dn = s_D[tid];
                tq_apply_attn_sink(Dn, s_M[tid], fin.sink, b * Sh::kRows + tid / BDY, head0 + tid % BDY);
                s_D[tid] = Dn;
                if (fin.lse != nullptr)
                    fin.lse[(int64_t)b * fin.lse_stride_n + (int64_t)(tid / BDY) * lse_stride_r
                            + head0 + tid % BDY] =
                        Dn > 0.0f ? s_M[tid] + __logf(Dn) : -INFINITY;
            }
            __syncthreads();
            for (int e = tid; e < Sh::kCols * D4; e += kThreads) {
                const int h = e / D4, d = 4 * (e % D4);
                const float4 v = load4(h, d);
                const float Dn = s_D[h];
                write_out(h, d + 0, v.x, Dn);
                write_out(h, d + 1, v.y, Dn);
                write_out(h, d + 2, v.z, Dn);
                write_out(h, d + 3, v.w, Dn);
            }
        };
        auto obuf4 = [&](int h, int d) {
            return *reinterpret_cast<const float4*>(obuf + h * kOStride + d);
        };
        if (c_u == 1) {
            finish_heads(obuf4);
        } else {
            int my = slot_of(cta);
            {
                float4* po = reinterpret_cast<float4*>(partial_o + (int64_t)my * kHP * D);
                for (int e = tid; e < Sh::kCols * D4; e += kThreads)
                    __stcg(po + e, obuf4(e / D4, 4 * (e % D4)));
                if (tid < Sh::kCols) {
                    __stcg(partial_lse + ((int64_t)my * kHP + tid) * 2 + 0, s_M[tid]);
                    __stcg(partial_lse + ((int64_t)my * kHP + tid) * 2 + 1, s_D[tid]);
                }
            }
            // The tree: node n at level l - 1 (n = this CTA's contributor
            // index / F^(l-1)); a group of F nodes merges in its last
            // arriver, into the slot of its first contributor.
            int n = cta - i0, N = c_u, span = 1;
            #pragma unroll 1
            for (int lvl = 1; N > 1; ++lvl) {
                const int grpn = n / F, m0 = grpn * F, cnt = min(F, N - m0);
                const int first_cta = i0 + m0 * span;
                int* counter = fin.plan_counter + slot_of(first_cta) * tq_sk::kLevels + lvl;
                __threadfence();
                __syncthreads();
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
                // The members' (m, d), their weights and the merged (M, D).
                if (tid < Sh::kCols) {
                    float mk[F], dk[F];
                    float M = -1e30f;
                    #pragma unroll
                    for (int k = 0; k < F; ++k) {
                        mk[k] = -1e30f;
                        dk[k] = 0.0f;
                        if (k < cnt) {
                            const float2 md = __ldcg(reinterpret_cast<const float2*>(
                                partial_lse + ((int64_t)s_x[k] * kHP + tid) * 2));
                            mk[k] = md.x;
                            dk[k] = md.y;
                            M = fmaxf(M, md.x);
                        }
                    }
                    float Dn = 0.0f;
                    #pragma unroll
                    for (int k = 0; k < F; ++k) {
                        const float wk = k < cnt ? __expf(mk[k] - M) : 0.0f;
                        s_w[k][tid] = wk;
                        Dn += dk[k] * wk;
                    }
                    s_M[tid] = M;
                    s_D[tid] = Dn;
                }
                __syncthreads();
                auto merged4 = [&](int h, int d) {
                    float4 v[F];
                    #pragma unroll
                    for (int k = 0; k < F; ++k)
                        v[k] = k < cnt ? __ldcg(reinterpret_cast<const float4*>(
                                             partial_o + (int64_t)s_x[k] * kHP * D + h * D + d))
                                       : make_float4(0.f, 0.f, 0.f, 0.f);
                    float4 acc = make_float4(0.f, 0.f, 0.f, 0.f);
                    #pragma unroll
                    for (int k = 0; k < F; ++k) {
                        const float w = s_w[k][h];
                        acc.x = fmaf(v[k].x, w, acc.x);
                        acc.y = fmaf(v[k].y, w, acc.y);
                        acc.z = fmaf(v[k].z, w, acc.z);
                        acc.w = fmaf(v[k].w, w, acc.w);
                    }
                    return acc;
                };
                if (Nn == 1) {
                    finish_heads(merged4);
                    break;
                }
                // Each thread reads its elements of every member before it
                // writes them into the group's slot (member 0's); the (m, d)
                // words go after a barrier.
                const int dst = slot_of(first_cta);
                float4* pd = reinterpret_cast<float4*>(partial_o + (int64_t)dst * kHP * D);
                for (int e = tid; e < Sh::kCols * D4; e += kThreads)
                    __stcg(pd + e, merged4(e / D4, 4 * (e % D4)));
                __syncthreads();
                if (tid < Sh::kCols) {
                    __stcg(partial_lse + ((int64_t)dst * kHP + tid) * 2 + 0, s_M[tid]);
                    __stcg(partial_lse + ((int64_t)dst * kHP + tid) * 2 + 1, s_D[tid]);
                }
                n = grpn;
                N = Nn;
                span *= F;
            }
        }
        __syncthreads();

        // ── next piece: the next head group, else the next non-empty sequence.
        pos = p_u + s1;
        if (pos >= a1) break;
        if (++kvh >= num_kv_heads) {
            kvh = 0;
            ubase += (int64_t)sq.n * num_kv_heads;
            do {
                ++b;
                sq = tq_sk_seq(page_indptr, last_page_len, b, page_size, sliding_window);
            } while (sq.n == 0);
        }
    }
    }
}
