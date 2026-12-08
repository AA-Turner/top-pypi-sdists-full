// SPDX-License-Identifier: Apache-2.0
// Tensor-core body of the split-K decode over ONE shared latent
// (Loader::v_aliases_k: MlaDecodeLoader, BypassLatentMqaDecodeLoader), for
// the single-token kernel and the MTP verify kernel alike.
//
// Included by _turbo_attn_decode.cu after the kernel-wide constants; each
// kernel hands its split to tq_decode_latent_mma_split once the codec table
// is published.
//
// Shape. Every query row of the CTA (a head, or under MTP a (draft row,
// head) pair) scores against the same latent row, so the latent is the M
// side of the mma (16 tokens) and the query columns its N (8 per group,
// zero-padded): S^T = K Q^T, then O^T += V^T P^T with V the tile's first
// HEAD_DIM_V columns. A column's arithmetic depends only on its own Q and
// the tokens it takes, never on the other columns of its CTA or on how many
// 16-token sub-tiles a staged tile holds (each sub-tile is its own softmax
// step), which is what keeps an MTP row bit-equal to the single-token
// decode at that row's causal length. A latent is wide (512 + a 64-dim score
// tail), so no warp can hold O for all its heads: the head group's O^T is
// cut into kP dim slices, one per warp, and the Q.K^T chunks of the group
// are cut the same way; each warp's partial scores meet in SMEM, where
// every warp of the group sums them in the same order, so the group's
// warps carry bit-identical softmax states and never merge them. The tile
// is staged once per CTA: raw slot bytes are copied with cp.async into a
// kStages-deep ring (the bytes in flight are what set the DRAM rate), each
// warp dequantising the rows it copied.
//
// Precision. The tile holds the same bf16 values the SIMT body stages, and
// Q is its bf16 input, so both mma operands are exact and every product is
// exact in fp32. The tensor core sums a chunk's products wide but TRUNCATES
// the result to fp32, which biases every chunk toward zero; on a large
// score (a peaked softmax, where the LSE is that score) the bias adds up
// over the chunks and would leave the dot below the SIMT body's accuracy.
// So each 16-dim chunk is run twice: once from zero, then from minus its
// own result, which returns the truncated remainder (TQ_MMA_LATENT_QK_RESID).
// A warp's chunks sum into two interleaved partials joined by TwoSum, the
// warps' partials by TwoSum, and the remainders and errors are added back once;
// the softmax scale multiplies the finished dot in one rounding (the SIMT
// body rounds it into every Q element). P is fp32 and is carried EXACTLY
// as bf16 hi + mid + lo; each sub-tile's P.V starts from zero and folds into
// the fp32 running O with an RN fma, so truncation never compounds across
// sub-tiles. tests/kernels/test_decode_mma_latent_numerics.py holds the
// end-to-end error against fp64 to the SIMT body's.
#pragma once

#include "_turbo_attn_mma_core.cuh"

#ifndef TQ_MMA_LATENT_DPARTS
#define TQ_MMA_LATENT_DPARTS 4
#endif
#ifndef TQ_MMA_LATENT_QK_K8
#define TQ_MMA_LATENT_QK_K8 0
#endif
#ifndef TQ_MMA_LATENT_STAGES
#define TQ_MMA_LATENT_STAGES 2
#endif
#ifndef TQ_MMA_LATENT_QK_RESID
#define TQ_MMA_LATENT_QK_RESID 1
#endif


// Whether the split-K kernels run the tensor-core body for `Loader`: a
// shared latent (V aliases K) staged as bf16, a bf16 Q (exact as an mma
// operand), and none of the per-head side outputs.
template <typename Loader>
__host__ __device__ constexpr bool tq_decode_latent_mma_on()
{
    if constexpr (TQ_DECODE_MMA == 0 || !Loader::v_aliases_k) {
        return false;
    } else {
        return std::is_same_v<typename Loader::SmemDtype, __nv_bfloat16>
            && std::is_same_v<TqIoDtype, __nv_bfloat16>
            && Loader::folds_q_scale && !EMIT_AGING_SCORES
            && (HEAD_DIM_V % 32) == 0
            // The wide body takes a latent it can run exactly.
            && !tq_decode_mma_wide_on<Loader>();
    }
}

// One query column's walk-invariant state, parked in SMEM: held in registers
// across the walk it is what pushes the body past the 128 registers two
// resident CTAs allow.
struct TqLatentCol {
    const unsigned short* q;  // the column's Q row (bf16 bits)
    int lo, hi;               // tokens [lo, hi) the column takes
    int lim;                  // Q dims past this read as zero
    int pad;
};

// Dim slices per column group: the most, up to `cap`, that cut the V width
// into whole 16-dim blocks. A width whose block count the cap does not divide
// (a bypass tail's 96-wide V is 6 blocks) takes fewer slices instead of
// refusing the shape.
__host__ __device__ constexpr int tq_latent_dparts(int blocks, int cap)
{
    int p = cap < blocks ? cap : blocks;
    while (p > 1 && blocks % p != 0) --p;
    return p;
}

// Geometry of the latent body for `kRows` query rows per head (1, or the
// MTP rows a CTA carries). The tile axis (TILE_TOKENS) picks one or two
// 16-token sub-tiles per staged tile.
template <int kRows>
struct TqLatentMma {
    static constexpr int kDv = HEAD_DIM_V;
    static constexpr int kDr = HEAD_DIM_R;          // score-only tail, 0 for latent MQA
    static constexpr int kDqk = kDv + kDr;
    static constexpr int kRow = kDqk + 8;           // bf16 per tile row: 16 B rows odd in banks
    static constexpr int kCols = kRows * BDY;       // query columns: (row, head)
    static constexpr int kNG = (kCols + 7) / 8;     // column groups (N = 8 each)
    static constexpr int kP = tq_latent_dparts(kDv / 16, TQ_MMA_LATENT_DPARTS);
    static constexpr int kW = kNG * kP;             // warps per CTA
    static constexpr int kJ = TILE_TOKENS >= 32 ? 2 : 1;
    static constexpr int kT = 16 * kJ;              // tokens per staged tile
    static constexpr int kStages = TQ_MMA_LATENT_STAGES;
    static constexpr int kChunks = kDqk / 16;       // 16-dim chunks of Q.K^T
    static constexpr int kCP = (kChunks + kP - 1) / kP;  // chunks per warp, at most
    static constexpr int kSlice = kDv / kP;         // O^T dims per warp
    static constexpr int kSPS = 36;                 // floats per partial-score column row
    // The codec's scalar table (1 << K_BIT_WIDTH floats) and pad.
    static constexpr int kCodecBytes = 16 * ((4 * (1 << K_BIT_WIDTH) + 15) / 16);
    static constexpr int kTileBytes = kT * kRow * 2;
    static constexpr int kSPartBytes = kNG * kP * kJ * 8 * kSPS * 4;
    static constexpr int kColBytes = kNG * 8 * 24;  // TqLatentCol per column
    static_assert(kDv % (16 * kP) == 0, "the dim slices must be whole 16-dim blocks");
    static_assert(kNG <= 4, "at most 32 query columns per CTA");
    static_assert(kW * 32 <= 1024, "CTA too wide");

    // SMEM pitch of one raw slot row: the slot rounded out to 16 bytes on
    // both sides.
    __host__ __device__ static int raw_pitch(int64_t token_stride)
    {
        return (int)(16 * ((token_stride + 30) / 16));
    }
    __host__ __device__ static int ring_bytes(int64_t token_stride)
    {
        return kStages * kT * raw_pitch(token_stride) + 16 * ((kStages * kT + 15) / 16)
             + kColBytes;
    }
    // Dynamic SMEM: codec table, then the walk's buffers, which the end of
    // the walk reuses to transpose O for the partial store.
    __host__ __device__ static int smem_bytes(int64_t token_stride)
    {
        const int walk = kTileBytes + kSPartBytes + ring_bytes(token_stride);
        const int merge = kNG * 8 * kDv * 4;
        return kCodecBytes + (walk > merge ? walk : merge);
    }
    // Resident CTAs the register budget is sized for (<= 128 registers).
    __host__ __device__ static constexpr int min_blocks()
    {
        return kW >= 16 ? 1 : 16 / kW;
    }
};

// One split of the latent decode. Query column c = r * BDY + h is draft row
// row_off + r (causal bound causal_lo + r, block-absolute) of head
// head0 + h; the single-token kernel passes kRows = 1 and causal_lo =
// seq_len. Outputs land at o_off + r * o_stride_row + h * o_stride_head
// (lane-strided rows, the layout the split reduces read) and likewise for
// the LSE.
template <typename Loader, typename RangePolicy, int kRows>
__device__ __forceinline__ void tq_decode_latent_mma_split(
    const TqIoDtype* __restrict__ q, int q_off, int q_stride_row, int q_stride_h,
    const uint8_t* __restrict__ cache, const typename Loader::LoaderTensors& lt,
    const int32_t* __restrict__ page_indices, int p_start, int page_size,
    int64_t page_stride, int64_t token_stride,
    int split_start, int split_end, bool is_null,
    int causal_lo, int sliding_window,
#if TQ_WINDOW_SPAN
    // Every row's bound clamps to [causal_floor, causal_ceil] (tq_window_span).
    int causal_floor, int causal_ceil,
#endif
    uint8_t* smem_raw, const float* codec_smem,
    float* __restrict__ partial_o, int o_off, int o_stride_row, int o_stride_head,
    float* __restrict__ partial_lse, int lse_off, int lse_stride_row, int lse_stride_head)
{
    using namespace tq_mma;
    using M = TqLatentMma<kRows>;
    using T = __nv_bfloat16;
    const int lane = threadIdx.x;
    const int w = threadIdx.y;
    const int g = lane >> 2, qd = lane & 3;
    const int cg = w / M::kP, part = w % M::kP;
    // This lane's column (Q B fragments, softmax state).
    const int col = cg * 8 + g;
    const int c_row = col / BDY, c_head = col % BDY;
    const bool c_valid = col < M::kCols;

    if (is_null) {
        for (int c = w * 32 + lane; c < M::kCols; c += M::kW * 32) {
            const int off = lse_off + (c / BDY) * lse_stride_row + (c % BDY) * lse_stride_head;
            partial_lse[off + 0] = -1e30f;
            partial_lse[off + 1] = 0.0f;
        }
        return;
    }


    // ── Q: this warp's chunk slice as B fragments of the lane's column,
    // dims 16c + 2qd (+1) and 16c + 8 + 2qd (+1); zero past the column's
    // row (and for padding columns). Re-read from L1 per tile rather than
    // held: live across the walk they are what pushes the body past the
    // 128 registers two resident CTAs allow.
    const int ch_lo = (part * M::kChunks) / M::kP;
    const int ch_n = ((part + 1) * M::kChunks) / M::kP - ch_lo;
    // Word (i, h) of this lane's slice from its column's row, `q0` and
    // `lim0` already offset to the slice's first dim, so every offset below
    // is a constant.
    auto q_word = [&](const unsigned short* q0, int lim0, int i, int h) -> uint32_t {
        const int d = 16 * i + 8 * h;
        uint32_t lo = 0u, hi = 0u;
        // Volatile: a load the compiler hoists out of the walk is a register
        // held across it again.
        if (d < lim0) asm volatile("ld.global.nc.u16 %0, [%1];" : "=r"(lo) : "l"(q0 + d));
        if (d + 1 < lim0)
            asm volatile("ld.global.nc.u16 %0, [%1];" : "=r"(hi) : "l"(q0 + d + 1));
        return lo | (hi << 16);
    };
    float q_scale_arr[1] = {1.0f};
    Loader::template apply_q_scale<1>(q_scale_arr, lt);
    const float q_scale = q_scale_arr[0];

    uint8_t* base = smem_raw + M::kCodecBytes;
    T* tile = reinterpret_cast<T*>(base);
    float* s_part = reinterpret_cast<float*>(base + M::kTileBytes);
    uint8_t* ring = base + M::kTileBytes + M::kSPartBytes;
    const int pitch = M::raw_pitch(token_stride);
    uint8_t* s_off = ring + M::kStages * M::kT * pitch;
    TqLatentCol* s_col = reinterpret_cast<TqLatentCol*>(
        s_off + 16 * ((M::kStages * M::kT + 15) / 16));
    // This column's tokens: [split_start, split_end) under its causal bound
    // and window; published by the walk's first barrier.
    if (part == 0 && qd == 0) {
        TqLatentCol cs;
        cs.q = reinterpret_cast<const unsigned short*>(q) + q_off + c_row * q_stride_row
             + c_head * q_stride_h;
#if TQ_WINDOW_SPAN
        cs.hi = min(split_end, min(max(causal_lo + c_row, causal_floor), causal_ceil));
#else
        cs.hi = min(split_end, causal_lo + c_row);
#endif
        cs.lo = sliding_window > 0 ? max(split_start, causal_lo + c_row - sliding_window)
                                   : split_start;
        cs.lim = c_valid ? M::kDv + (M::kDr > 0 ? TAIL_DIM : 0) : 0;
        cs.pad = 0;
        s_col[col] = cs;
    }

    // Staged rows: the split's tokens any column takes. The last column's
    // causal bound is the largest; the first's window start the smallest.
    const int walk_lo = sliding_window > 0
        ? max(split_start, causal_lo - sliding_window) : split_start;
#if TQ_WINDOW_SPAN
    const int walk_hi =
        min(split_end, min(max(causal_lo + kRows - 1, causal_floor), causal_ceil));
#else
    const int walk_hi = min(split_end, causal_lo + kRows - 1);
#endif
    // Sub-tiles sit at absolute multiples of 16, whatever the split.
    const int loop_start = (walk_lo / M::kT) * M::kT;

    auto rows_live = [&](int t0) -> unsigned {
        unsigned m = 0u;
        #pragma unroll
        for (int r = 0; r < M::kT; ++r) {
            const int t = t0 + r;
            if (t >= walk_lo && t < walk_hi) m |= 1u << r;
        }
        return m;
    };
    // This lane's column's tokens of sub-tile t0: bit r = token t0 + r.
    auto col_live = [&](int t0) -> unsigned {
        const int c_lo = s_col[col].lo, c_hi = s_col[col].hi;
        unsigned m = 0u;
        #pragma unroll
        for (int r = 0; r < 16; ++r) {
            const int t = t0 + r;
            if (t >= c_lo && t < c_hi) m |= 1u << r;
        }
        return m;
    };

    // Copy the raw slots of the tile at t0 into ring stage `st`: rows
    // w, w + kW, ... (the rows this warp later dequantises), one 16-byte
    // chunk per lane, rounded out from the slot's own alignment and clipped
    // at the slab's end.
    auto issue = [&](int t0, int st) {
        #pragma unroll 1
        for (int r = w; r < M::kT; r += M::kW) {
            const int t = t0 + r;
            if (t < walk_lo || t >= walk_hi) continue;
            int pidx, entry;
            tq_compute_page_entry(t, p_start, page_size, page_indices, pidx, entry);
            const uint8_t* src = cache + tq_slot_offset(pidx, page_stride, entry, token_stride);
            const int delta = (int)(reinterpret_cast<uintptr_t>(src) & 15u);
            const uint8_t* a16 = src - delta;
            const int nch = (int)((delta + token_stride + 15) >> 4);
            uint8_t* dst = ring + (st * M::kT + r) * pitch;
            for (int k = lane; k < nch; k += 32) {
                const uint8_t* sp = a16 + 16 * k;
                const int64_t rem = lt.cache_bytes - (sp - cache);
                const int nb = rem >= 16 ? 16 : (rem > 0 ? (int)rem : 0);
                cp_async16_zfill(dst + 16 * k, nb > 0 ? sp : a16, nb);
            }
            if (lane == 0) s_off[st * M::kT + r] = (uint8_t)delta;
        }
    };

    float o[M::kSlice / 16][4];
    #pragma unroll
    for (int mb = 0; mb < M::kSlice / 16; ++mb) o[mb][0] = o[mb][1] = o[mb][2] = o[mb][3] = 0.0f;
    float m_run = -1e30f, d_run = 0.0f;

    // ldmatrix lane rows of K (x4): tokens (lane & 7) + 8 * bit 3, dims
    // + 8 * bit 4, from this warp's first chunk.
    const T* kp0 =
        tile + ((lane & 7) + ((lane >> 3) & 1) * 8) * M::kRow + (lane >> 4) * 8 + 16 * ch_lo;
    float* my_part = s_part + (cg * M::kP + part) * M::kJ * 8 * M::kSPS;

    #pragma unroll
    for (int i = 0; i < M::kStages - 1; ++i) {
        const int t0 = loop_start + i * M::kT;
        if (t0 < walk_hi) issue(t0, i);
        cp_async_commit();
    }
    int n = 0;
    #pragma unroll 1
    for (int t0 = loop_start; t0 < walk_hi; t0 += M::kT, ++n) {
        const int ahead = t0 + (M::kStages - 1) * M::kT;
        if (ahead < walk_hi) issue(ahead, (n + M::kStages - 1) % M::kStages);
        cp_async_commit();
        cp_async_wait<M::kStages - 1>();
        __syncwarp();
        const unsigned live = rows_live(t0);
        const int st = n % M::kStages;
        // Every warp is past the previous tile's P.V: its rows may go.
        __syncthreads();
        #pragma unroll 1
        for (int r = w; r < M::kT; r += M::kW) {
            T* row = tile + r * M::kRow;
            if ((live >> r) & 1u) {
                const uint8_t* slot = ring + (st * M::kT + r) * pitch + s_off[st * M::kT + r];
                if constexpr (M::kDr > 0) {
                    Loader::template stage_row_natural<K_BIT_WIDTH, VEC_SIZE, VEC_R, TAIL_DIM>(
                        row, lane, slot, codec_smem, lt);
                } else {
                    Loader::template stage_row_natural<VEC_SIZE>(row, lane, slot, codec_smem, lt);
                }
            } else {
                // Finite zeros: P is 0 there and the mma still multiplies them.
                for (int d = lane * 8; d < M::kDqk; d += 256)
                    *reinterpret_cast<uint4*>(row + d) = make_uint4(0u, 0u, 0u, 0u);
            }
        }
        __syncthreads();

        // ── Partial S^T of this warp's chunks, per sub-tile: each 16-dim
        // chunk an mma from zero, summed by TwoSum.
        #pragma unroll
        for (int j = 0; j < M::kJ; ++j) {
            if (((live >> (16 * j)) & 0xffffu) == 0u) continue;
            // Chunk partials into two interleaved fp32 sums joined by
            // TwoSum: few registers live across the chunk loop, and the
            // join carries the largest partials error-free.
            float acc[2][4] = {{0.0f, 0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, 0.0f, 0.0f}};
            float rs[4] = {0.0f, 0.0f, 0.0f, 0.0f};
            const T* kp = kp0 + 16 * j * M::kRow;
            uint32_t qf[M::kCP][2];
            {
                const int off = 16 * ch_lo + 2 * qd;
                const unsigned short* q0 = s_col[col].q + off;
                // Chunks past this warp's slice read as zero too.
                const int lim0 = min(s_col[col].lim - off, 16 * ch_n);
                #pragma unroll
                for (int i = 0; i < M::kCP; ++i) {
                    qf[i][0] = q_word(q0, lim0, i, 0);
                    qf[i][1] = q_word(q0, lim0, i, 1);
                }
            }
            #pragma unroll
            for (int i = 0; i < M::kCP; ++i) {
                if (i >= ch_n) break;
                uint32_t r[4];
                ldsm_x4(r, kp + 16 * i);
                const uint32_t qf0 = qf[i][0], qf1 = qf[i][1];
                float c[4] = {0.0f, 0.0f, 0.0f, 0.0f};
                if constexpr (TQ_MMA_LATENT_QK_K8) {
                    float c1[4] = {0.0f, 0.0f, 0.0f, 0.0f};
                    mma_t<T>(c, r[0], r[1], r[0], r[1], qf0, 0u);
                    mma_t<T>(c1, r[2], r[3], r[2], r[3], qf1, 0u);
                    #pragma unroll
                    for (int e4 = 0; e4 < 4; ++e4) c[e4] = __fadd_rn(c[e4], c1[e4]);
                } else {
                    mma_t<T>(c, r[0], r[1], r[2], r[3], qf0, qf1);
                }
                if constexpr (TQ_MMA_LATENT_QK_RESID) {
                    // The chunk again from minus its own result: the tensor
                    // core sums products and C wide before it truncates, so
                    // this returns what the first truncation dropped.
                    float d4[4];
                    #pragma unroll
                    for (int e4 = 0; e4 < 4; ++e4) d4[e4] = -c[e4];
                    if constexpr (TQ_MMA_LATENT_QK_K8) {
                        mma_t<T>(d4, r[0], r[1], r[0], r[1], qf0, 0u);
                        mma_t<T>(d4, r[2], r[3], r[2], r[3], qf1, 0u);
                    } else {
                        mma_t<T>(d4, r[0], r[1], r[2], r[3], qf0, qf1);
                    }
                    #pragma unroll
                    for (int e4 = 0; e4 < 4; ++e4) rs[e4] = __fadd_rn(rs[e4], d4[e4]);
                }
                #pragma unroll
                for (int e4 = 0; e4 < 4; ++e4) acc[i & 1][e4] = __fadd_rn(acc[i & 1][e4], c[e4]);
            }
            float hi[4], er[4];
            #pragma unroll
            for (int e4 = 0; e4 < 4; ++e4) {
                hi[e4] = two_sum(acc[0][e4], acc[1][e4], er[e4]);
                er[e4] = __fadd_rn(er[e4], rs[e4]);
            }
            // C layout (token g + 8 (i >> 1), column 2qd + (i & 1)) into
            // the [column][token] rows the softmax reads back transposed.
            float* dst = my_part + j * 8 * M::kSPS;
            #pragma unroll
            for (int e4 = 0; e4 < 4; ++e4) {
                *reinterpret_cast<float2*>(dst + (2 * qd + (e4 & 1)) * M::kSPS
                                           + 2 * (g + 8 * (e4 >> 1)))
                    = make_float2(hi[e4], er[e4]);
            }
        }
        __syncthreads();

        // ── Per sub-tile: column g's scores at tokens 2qd, 2qd + 1,
        // 2qd + 8, 2qd + 9 from the group's partials in part order (every
        // warp of the group computes the same floats), one online-softmax
        // step, and O^T += V^T P^T over this warp's dim slice.
        #pragma unroll
        for (int j = 0; j < M::kJ; ++j) {
            if (((live >> (16 * j)) & 0xffffu) == 0u) continue;
            const unsigned lj = col_live(t0 + 16 * j);
            float s[4], tot[4], err[4];
            #pragma unroll
            for (int pp = 0; pp < M::kP; ++pp) {
                const float* src = s_part + ((cg * M::kP + pp) * M::kJ + j) * 8 * M::kSPS
                                 + g * M::kSPS + 4 * qd;
                const float4 a = *reinterpret_cast<const float4*>(src);
                const float4 b = *reinterpret_cast<const float4*>(src + 16);
                const float h4[4] = {a.x, a.z, b.x, b.z};
                const float e4v[4] = {a.y, a.w, b.y, b.w};
                #pragma unroll
                for (int e4 = 0; e4 < 4; ++e4) {
                    if (pp == 0) {
                        tot[e4] = h4[e4];
                        err[e4] = e4v[e4];
                    } else {
                        float e;
                        tot[e4] = two_sum(tot[e4], h4[e4], e);
                        err[e4] = __fadd_rn(err[e4], __fadd_rn(e, e4v[e4]));
                    }
                }
            }
            #pragma unroll
            // One rounding of (tot + err) * scale: the softmax scale rides the
            // finished dot, where the SIMT body rounds it into every Q element.
            for (int e4 = 0; e4 < 4; ++e4) s[e4] = fmaf(tot[e4], q_scale, err[e4] * q_scale);
            const PFragT<T> pf = softmax_tile<T>(s, lj, m_run, d_run);
            // O^T += V^T P^T over this warp's dim slice. hi from zero; mid and
            // lo (below hi by 2^-8 and 2^-16) share one accumulator, so the
            // pass holds two fragments instead of accumulate_pv's three.
            const T* vp = tile + 16 * j * M::kRow + part * M::kSlice
                        + ((lane & 7) + (lane >> 4) * 8) * M::kRow + ((lane >> 3) & 1) * 8;
            #pragma unroll
            for (int mb = 0; mb < M::kSlice / 16; ++mb) {
                uint32_t r[4];
                ldsm_x4_trans(r, vp + mb * 16);
                float a[4] = {0.0f, 0.0f, 0.0f, 0.0f}, b[4] = {0.0f, 0.0f, 0.0f, 0.0f};
                mma_t<T>(a, r[0], r[1], r[2], r[3], pf.h0, pf.h1);
                mma_t<T>(b, r[0], r[1], r[2], r[3], pf.l0, pf.l1);
                mma_t<T>(b, r[0], r[1], r[2], r[3], pf.m0, pf.m1);
                o[mb][0] = fmaf(o[mb][0], pf.sc_a, a[0] + b[0]);
                o[mb][1] = fmaf(o[mb][1], pf.sc_b, a[1] + b[1]);
                o[mb][2] = fmaf(o[mb][2], pf.sc_a, a[2] + b[2]);
                o[mb][3] = fmaf(o[mb][3], pf.sc_b, a[3] + b[3]);
            }
        }
    }
    cp_async_wait<0>();

    // ── Partials: O through SMEM into the lane-strided rows the split
    // reduces read (position i * 32 + lane holds dim lane * VEC_SIZE + i).
    d_run = quad_sum(d_run);
    __syncthreads();
    float* s_o = reinterpret_cast<float*>(base);
    #pragma unroll
    for (int mb = 0; mb < M::kSlice / 16; ++mb) {
        #pragma unroll
        for (int e4 = 0; e4 < 4; ++e4) {
            const int c = cg * 8 + 2 * qd + (e4 & 1);
            const int dim = part * M::kSlice + 16 * mb + g + 8 * (e4 >> 1);
            s_o[c * M::kDv + (dim % VEC_SIZE) * 32 + dim / VEC_SIZE] = o[mb][e4] * kPUnscale;
        }
    }
    __syncthreads();
    const int tid = w * 32 + lane;
    for (int idx = 4 * tid; idx < M::kCols * M::kDv; idx += 4 * M::kW * 32) {
        const int c = idx / M::kDv, pos = idx % M::kDv;
        *reinterpret_cast<float4*>(partial_o + o_off + (c / BDY) * o_stride_row
                                   + (c % BDY) * o_stride_head + pos) =
            *reinterpret_cast<const float4*>(s_o + idx);
    }
    if (part == 0 && qd == 0 && c_valid) {
        const int off = lse_off + c_row * lse_stride_row + c_head * lse_stride_head;
        partial_lse[off + 0] = m_run;
        partial_lse[off + 1] = d_run;
    }
}
