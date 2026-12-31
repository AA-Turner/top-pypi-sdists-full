// SPDX-License-Identifier: Apache-2.0
// Tensor-core attention core: Q.K^T and P.V of 8 query heads against a
// 16-token 16-bit SMEM tile with mma.sync.m16n8k16 (fp16 or bf16 in, fp32
// accumulate), and the online-softmax glue between them. One WARP runs every
// call; no call synchronises more than its own warp. The element type T
// (__half, the default, or __nv_bfloat16) is the tile's: a bf16 K/V cannot
// enter an fp16 mma exactly (fp16's exponent range is narrower), so a bf16
// tile runs the bf16 mma with the same splits at bf16's 8 bits per term.
//
// Fragment layout (lane = 4 g + qd, g in 0..7, qd in 0..3):
//   scores   s[i]      head g, token 2qd + (i & 1) + 8 (i >> 1)
//   softmax  m, d      head g (m equal on the quad's 4 lanes; d is this
//                      lane's share, quad_sum() it before use)
//   output   o[mb][i]  dim 16 mb + g + 8 (i >> 1), head 2qd + (i & 1),
//                      scaled by kPScale until o_scale() takes it out
//
// Tiles: K and V are 16 rows of D T at a row stride of `stride` elements
// (D + kRowPad keeps ldmatrix conflict-free), 16-byte aligned rows. A row
// the caller masks must hold finite values (zero it): P is 0 there and the
// mma still multiplies it.
//
// Q: build_q_frags() scales each head's row by a power of two that puts its
// largest element in [2^14, 2^15), undone exactly by the returned unscale.
// QTerms = 1 for a Q that arrives as a 16-bit float untouched (exact in that
// fp16, and in bf16 when it is bf16); QTerms = 3 carries an fp32 Q as
// hi + mid + lo, exact in both types (3 x 11 and 3 x 8 bits hold fp32's 24).
// The fragments live in SMEM, one word per (term, chunk, lane), read per
// call instead of pinning registers across a walk.
//
// Precision (vs fp64, measured in tests/kernels/test_decode_mma_numerics.py):
// every 8-dim chunk of Q.K^T is its own mma from zero, so the tensor core's
// truncating accumulate stays relative to a chunk's partial; chunks sum as a
// tree whose adds above the first level are error-free (TwoSum) with the
// errors added back once. An fp32 Q's hi term takes exactly that path; its
// mid and lo terms never share an mma with hi, because the accumulate
// truncates relative to the largest product in it and would drop the bits
// they carry. They run in one chained accumulator of their own, whose
// truncation is relative to their ~2^-11 (bf16: 2^-8) smaller sum.
// P (fp32) is split into fp16 hi + lo carrying 22 bits, both in ONE mma (k
// holds 8 tokens twice: A repeats them, B stacks hi over lo); a bf16 P
// carries hi + mid in that mma and lo in a third, packed two token halves
// per mma, 24 bits. A tile's P.V starts from zero and folds into O with an
// RN fma, so truncation never compounds across tiles.
#pragma once

#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <type_traits>
#include <cstdint>

#include "_turbo_attn_score_mod.cuh"

// TQ_MMA_FAST (TKV_MMA_PRECISION=fast): Q.K^T accumulates each pair of
// 8-dim chunks, and every chunk after it, in the tensor core (two chains);
// P.V is the exact arithmetic's (P as fp16 hi + lo, fp32 accumulate), with
// the tile's P scaled per head by a power of two (softmax_tile,
// accumulate_pv). A build without it runs the exact arithmetic above.
// Only Q.K^T is shortened. Neither P as one fp16 term nor an fp16-accumulate
// P.V is: each leaves an output error of order 2^-12 sum_t p_t |v_t|, which
// on an output that cancels across tiles (or under a peaked softmax, where
// one weight's rounding moves the whole row) exceeds the int8 prefill
// route's own error wherever that route is precise, e.g. head_dim 64 --
// beyond the fast gate (tests/kernels/_mma_gate.py) -- while the extra P.V
// mma is hidden behind the decode's loads.
#ifndef TQ_MMA_FAST
#define TQ_MMA_FAST 0
#endif

namespace tq_mma {

constexpr int kSub = 16;      // tokens per tile: the M of S^T = K Q^T
constexpr int kHeads = 8;     // query heads per call: the N of both mmas
constexpr int kRowPad = 8;    // fp16 pad per tile row: ldmatrix rows 16 B apart in banks
constexpr int kSStride = 20;  // score-transpose row stride (floats): conflict-free
constexpr int kScratchFloats = kHeads * kSStride;  // per-warp scratch of scores()
constexpr float kPScale = 32768.0f;
constexpr float kPUnscale = 1.0f / 32768.0f;
constexpr unsigned kFull = 0xffffffffu;

// ── Primitives ───────────────────────────────────────────────────────────

__device__ __forceinline__ void mma_16816(float (&d)[4], uint32_t a0, uint32_t a1,
                                          uint32_t a2, uint32_t a3, uint32_t b0, uint32_t b1)
{
    asm("mma.sync.aligned.m16n8k16.row.col.f32.f16.f16.f32 "
        "{%0,%1,%2,%3}, {%4,%5,%6,%7}, {%8,%9}, {%0,%1,%2,%3};\n"
        : "+f"(d[0]), "+f"(d[1]), "+f"(d[2]), "+f"(d[3])
        : "r"(a0), "r"(a1), "r"(a2), "r"(a3), "r"(b0), "r"(b1));
}

__device__ __forceinline__ void mma_16816_bf16(float (&d)[4], uint32_t a0, uint32_t a1,
                                               uint32_t a2, uint32_t a3, uint32_t b0, uint32_t b1)
{
    asm("mma.sync.aligned.m16n8k16.row.col.f32.bf16.bf16.f32 "
        "{%0,%1,%2,%3}, {%4,%5,%6,%7}, {%8,%9}, {%0,%1,%2,%3};\n"
        : "+f"(d[0]), "+f"(d[1]), "+f"(d[2]), "+f"(d[3])
        : "r"(a0), "r"(a1), "r"(a2), "r"(a3), "r"(b0), "r"(b1));
}

// s8 x s8 summed exactly in int32: A (16 x 32) row-major, B (32 x 8) col-major.
__device__ __forceinline__ void mma_16832_s8(int32_t (&d)[4], uint32_t a0, uint32_t a1,
                                             uint32_t a2, uint32_t a3, uint32_t b0, uint32_t b1)
{
    asm("mma.sync.aligned.m16n8k32.row.col.s32.s8.s8.s32 "
        "{%0,%1,%2,%3}, {%4,%5,%6,%7}, {%8,%9}, {%0,%1,%2,%3};\n"
        : "+r"(d[0]), "+r"(d[1]), "+r"(d[2]), "+r"(d[3])
        : "r"(a0), "r"(a1), "r"(a2), "r"(a3), "r"(b0), "r"(b1));
}

// The mma of element type T.
template <typename T>
__device__ __forceinline__ void mma_t(float (&d)[4], uint32_t a0, uint32_t a1, uint32_t a2,
                                      uint32_t a3, uint32_t b0, uint32_t b1)
{
    static_assert(std::is_same_v<T, __half> || std::is_same_v<T, __nv_bfloat16>,
                  "the tensor-core core takes fp16 or bf16 tiles");
    if constexpr (std::is_same_v<T, __half>)
        mma_16816(d, a0, a1, a2, a3, b0, b1);
    else
        mma_16816_bf16(d, a0, a1, a2, a3, b0, b1);
}

// m16n8k8: one 8-dim chunk, exactly the m16n8k16 of that chunk with a zero
// second half (bitwise, on the tensor cores it runs on), at half the issue.
template <typename T>
__device__ __forceinline__ void mma_1688_t(float (&d)[4], uint32_t a0, uint32_t a1, uint32_t b0)
{
    static_assert(std::is_same_v<T, __half> || std::is_same_v<T, __nv_bfloat16>,
                  "the tensor-core core takes fp16 or bf16 tiles");
    if constexpr (std::is_same_v<T, __half>)
        asm("mma.sync.aligned.m16n8k8.row.col.f32.f16.f16.f32 "
            "{%0,%1,%2,%3}, {%4,%5}, {%6}, {%0,%1,%2,%3};\n"
            : "+f"(d[0]), "+f"(d[1]), "+f"(d[2]), "+f"(d[3])
            : "r"(a0), "r"(a1), "r"(b0));
    else
        asm("mma.sync.aligned.m16n8k8.row.col.f32.bf16.bf16.f32 "
            "{%0,%1,%2,%3}, {%4,%5}, {%6}, {%0,%1,%2,%3};\n"
            : "+f"(d[0]), "+f"(d[1]), "+f"(d[2]), "+f"(d[3])
            : "r"(a0), "r"(a1), "r"(b0));
}

__device__ __forceinline__ void ldsm_x4(uint32_t (&r)[4], const __half* p)
{
    const uint32_t a = (uint32_t)__cvta_generic_to_shared(p);
    asm volatile("ldmatrix.sync.aligned.m8n8.x4.shared.b16 {%0,%1,%2,%3}, [%4];\n"
                 : "=r"(r[0]), "=r"(r[1]), "=r"(r[2]), "=r"(r[3]) : "r"(a) : "memory");
}

__device__ __forceinline__ void ldsm_x4_trans(uint32_t (&r)[4], const __half* p)
{
    const uint32_t a = (uint32_t)__cvta_generic_to_shared(p);
    asm volatile("ldmatrix.sync.aligned.m8n8.x4.trans.shared.b16 {%0,%1,%2,%3}, [%4];\n"
                 : "=r"(r[0]), "=r"(r[1]), "=r"(r[2]), "=r"(r[3]) : "r"(a) : "memory");
}

// ldmatrix moves 16-bit words whatever they encode.
__device__ __forceinline__ void ldsm_x4(uint32_t (&r)[4], const __nv_bfloat16* p)
{
    ldsm_x4(r, reinterpret_cast<const __half*>(p));
}

__device__ __forceinline__ void ldsm_x4_trans(uint32_t (&r)[4], const __nv_bfloat16* p)
{
    ldsm_x4_trans(r, reinterpret_cast<const __half*>(p));
}

__device__ __forceinline__ uint32_t h2_bits(__half2 h)
{
    return *reinterpret_cast<uint32_t*>(&h);
}

// (x0, x1) rounded to T and packed, x0 in the low half, with their values
// back as floats.
template <typename T>
__device__ __forceinline__ uint32_t pack2(float x0, float x1, float2& back)
{
    if constexpr (std::is_same_v<T, __half>) {
        const __half2 h = __floats2half2_rn(x0, x1);
        back = __half22float2(h);
        return h2_bits(h);
    } else {
        const __nv_bfloat162 h = __floats2bfloat162_rn(x0, x1);
        back = __bfloat1622float2(h);
        return *reinterpret_cast<const uint32_t*>(&h);
    }
}

// (x0, x1) as T pairs hi + mid + lo. Each residual is exact in fp32 (the
// term before it is x rounded to T's significand), so the three terms carry
// fp32's 24 bits: 33 in fp16, 24 in bf16.
template <typename T>
__device__ __forceinline__ void split3(float x0, float x1, uint32_t& hi, uint32_t& mid,
                                       uint32_t& lo)
{
    float2 b;
    hi = pack2<T>(x0, x1, b);
    const float r0 = x0 - b.x, r1 = x1 - b.y;
    mid = pack2<T>(r0, r1, b);
    lo = pack2<T>(r0 - b.x, r1 - b.y, b);
}

// (x0, x1) as fp16 hi and lo pairs, x0 in the low half. x - float(hi) is
// exact (hi is x rounded to 11 bits), so lo is the residual rounded once.
__device__ __forceinline__ void split_hi_lo(float x0, float x1, uint32_t& hi, uint32_t& lo)
{
    const __half2 h = __floats2half2_rn(x0, x1);
    const float2 hf = __half22float2(h);
    hi = h2_bits(h);
    lo = h2_bits(__floats2half2_rn(x0 - hf.x, x1 - hf.y));
}

// Three fp16 pairs hi + mid + lo carrying 33 significand bits.
__device__ __forceinline__ void split_hi_mid_lo(float x0, float x1, uint32_t& hi,
                                                uint32_t& mid, uint32_t& lo)
{
    const __half2 h = __floats2half2_rn(x0, x1);
    const float2 hf = __half22float2(h);
    const float r0 = x0 - hf.x, r1 = x1 - hf.y;
    const __half2 m = __floats2half2_rn(r0, r1);
    const float2 mf = __half22float2(m);
    hi = h2_bits(h);
    mid = h2_bits(m);
    lo = h2_bits(__floats2half2_rn(r0 - mf.x, r1 - mf.y));
}

// Error-free sum: a + b == s + e exactly (Knuth's TwoSum).
__device__ __forceinline__ float two_sum(float a, float b, float& e)
{
    const float s = __fadd_rn(a, b);
    const float bb = __fsub_rn(s, a);
    e = __fadd_rn(__fsub_rn(a, __fsub_rn(s, bb)), __fsub_rn(b, bb));
    return s;
}

__device__ __forceinline__ float quad_sum(float x)
{
    x += __shfl_xor_sync(kFull, x, 1);
    x += __shfl_xor_sync(kFull, x, 2);
    return x;
}

// ── Q ────────────────────────────────────────────────────────────────────

// This lane's Q fragments from head g's fp32 row `q_row_g` (D values; this
// lane reads dims 8c + 2qd, +1 of every chunk c) into `s_qf`
// ([QTerms][D / 8][32] words) when `write`, and the unscale that undoes the
// row's power-of-two scale. Every lane of the quad must call it (it
// reduces the row max over the quad).
//
// build_q_frags_to hands each fragment word to `sink(i, word)` instead, i =
// term * (D / 8) + chunk (this lane's own words: a caller may keep them in
// registers); build_q_frags is it with the SMEM sink.
//
// build_q_frags_from takes this lane's values from `qx(c)` (a float2 of dims
// 8c + 2qd, +1 of head g) instead of an fp32 row, so a caller can read Q
// straight from global memory without staging rows in SMEM.
template <int D, int QTerms, typename T = __half, typename QX, typename Sink>
__device__ __forceinline__ float build_q_frags_from(QX&& qx_of, Sink&& sink)
{
    static_assert(QTerms == 1 || QTerms == 3, "Q is one exact fp16 term or three");
    constexpr int kChunks = D / 8;
    float2 qx[kChunks];
    float amax = 0.0f;
    #pragma unroll
    for (int c = 0; c < kChunks; ++c) {
        qx[c] = qx_of(c);
        amax = fmaxf(amax, fmaxf(fabsf(qx[c].x), fabsf(qx[c].y)));
    }
    amax = fmaxf(amax, __shfl_xor_sync(kFull, amax, 1));
    amax = fmaxf(amax, __shfl_xor_sync(kFull, amax, 2));
    // amax = f * 2^ex with f in [0.5, 1), read off the exponent bits.
    int e = 0;
    if (amax > 0.0f) {
        const int ex = ((__float_as_int(amax) >> 23) & 0xff) - 126;
        e = min(126, max(-126, 15 - ex));
    }
    const float q_scale = __int_as_float((127 + e) << 23);
    #pragma unroll
    for (int c = 0; c < kChunks; ++c) {
        const float x0 = qx[c].x * q_scale, x1 = qx[c].y * q_scale;
        if constexpr (QTerms == 1) {
            float2 b;
            sink(c, pack2<T>(x0, x1, b));
        } else {
            uint32_t h, m, l;
            split3<T>(x0, x1, h, m, l);
            sink(0 * kChunks + c, h);
            sink(1 * kChunks + c, m);
            sink(2 * kChunks + c, l);
        }
    }
    return __int_as_float((127 - e) << 23);
}

template <int D, int QTerms, typename T = __half, typename Sink>
__device__ __forceinline__ float build_q_frags_to(const float* q_row_g, Sink&& sink)
{
    const int qd = threadIdx.x & 3;
    return build_q_frags_from<D, QTerms, T>(
        [&](int c) { return *reinterpret_cast<const float2*>(q_row_g + 8 * c + 2 * qd); },
        static_cast<Sink&&>(sink));
}

template <int D, int QTerms, typename T = __half>
__device__ __forceinline__ float build_q_frags(const float* q_row_g, uint32_t* s_qf, bool write)
{
    const int lane = threadIdx.x & 31;
    return build_q_frags_to<D, QTerms, T>(q_row_g, [&](int i, uint32_t word) {
        if (write) s_qf[i * 32 + lane] = word;
    });
}

// ── Q.K^T ────────────────────────────────────────────────────────────────

// The chunk tree of the 16-token K tile's Q.K^T, before the transpose and
// the unscale: sum[i] + err[i] is the score of token g + 8 (i >> 1), head
// 2qd + (i & 1) (the mma's S^T layout), still scaled by the Q row's power of
// two. err carries the tree's TwoSum errors and the QTerms == 3 mid + lo
// terms, added once by whoever finishes the sum, so a caller that splits the
// head dim over several trees can carry the error-free adds across them.
//
// score_tree_q reads this lane's fragment words through `qf(i)`, i as
// build_q_frags_to hands them out; score_tree reads them from SMEM.
//
// score_tree_a takes K's A fragments from `af(j, a)` instead of a tile:
// a[x][0] and a[x][1] are chunk 4j + x of tokens g and g + 8 (dims
// 8c + 2qd, +1, x0 in the low half), the words ldmatrix hands out.
// Rolled runs the fast tree's chunk groups as a loop: the same mmas in the
// same order, in a body one group long, for code run too seldom to stay in
// the instruction cache, whose first run is fetched from L2 or DRAM line by
// line.
//
// low(j, res) runs after group j's mmas and may add products of lower order
// than K's hi term times Q's (a K carried in several terms) to res, the
// accumulator of the mid + lo terms.
struct NoLowTerms {
    __device__ __forceinline__ void operator()(int, float (&)[4]) const {}
};
template <int D, int QTerms, typename T = __half, bool Rolled = false, typename AF, typename QF,
          typename Low = NoLowTerms>
__device__ __forceinline__ void score_tree_a(AF&& af, QF&& qf, float (&sum)[4], float (&err)[4],
                                             Low&& low = Low{})
{
    constexpr int kChunks = D / 8;
    static_assert(D % 32 == 0, "the chunk tree takes groups of four chunks");
    static_assert(!Rolled || std::is_same_v<std::decay_t<Low>, NoLowTerms>,
                  "a rolled tree builds group j + 1's fragments before low(j) reads group j's");
    // An fp32 Q's mid + lo terms, both chunks of a pair per mma.
    float res[4] = {0.0f, 0.0f, 0.0f, 0.0f};
    if constexpr (TQ_MMA_FAST) {
        // Two accumulators, alternate chunk pairs: two dependency chains
        // of mmas instead of one.
        float acc2[2][4] = {{0.0f, 0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, 0.0f, 0.0f}};
        auto group = [&](int j, const uint32_t (&a)[4][2]) {
            #pragma unroll
            for (int h = 0; h < 2; ++h) {
                const uint32_t r[4] = {a[2 * h][0], a[2 * h][1], a[2 * h + 1][0], a[2 * h + 1][1]};
                const int c = 4 * j + 2 * h;
                mma_t<T>(acc2[h], r[0], r[1], r[2], r[3], qf(c), qf(c + 1));
                if constexpr (QTerms == 3) {
                    mma_t<T>(res, r[0], r[1], r[2], r[3], qf(kChunks + c),
                             qf(kChunks + c + 1));
                    mma_t<T>(res, r[0], r[1], r[2], r[3], qf(2 * kChunks + c),
                             qf(2 * kChunks + c + 1));
                }
            }
            low(j, res);
        };
        if constexpr (Rolled) {
            // Group j + 1's fragments are built before group j's mmas issue,
            // so the build runs under them as it does unrolled. The last
            // pass rebuilds its own group, a copy nothing reads.
            uint32_t a[4][2];
            af(0, a);
            #pragma unroll 1
            for (int j = 0; j < kChunks / 4; ++j) {
                uint32_t an[4][2];
                af(j + 1 < kChunks / 4 ? j + 1 : j, an);
                group(j, a);
                #pragma unroll
                for (int x = 0; x < 4; ++x) {
                    a[x][0] = an[x][0];
                    a[x][1] = an[x][1];
                }
            }
        } else {
            #pragma unroll
            for (int j = 0; j < kChunks / 4; ++j) {
                uint32_t a[4][2];
                af(j, a);
                group(j, a);
            }
        }
        #pragma unroll
        for (int i = 0; i < 4; ++i) {
            sum[i] = __fadd_rn(acc2[0][i], acc2[1][i]);
            err[i] = res[i];
        }
        return;
    }
    float grp[kChunks / 4][4];
    float e_acc[4] = {0.0f, 0.0f, 0.0f, 0.0f};
    #pragma unroll
    for (int j = 0; j < kChunks / 4; ++j) {
        float c4[4][4];
        uint32_t a[4][2];
        af(j, a);
        #pragma unroll
        for (int h = 0; h < 2; ++h) {
            const uint32_t r[4] = {a[2 * h][0], a[2 * h][1], a[2 * h + 1][0], a[2 * h + 1][1]};
            const int c = 4 * j + 2 * h;
            #pragma unroll
            for (int i = 0; i < 4; ++i) c4[2 * h][i] = c4[2 * h + 1][i] = 0.0f;
            mma_1688_t<T>(c4[2 * h], r[0], r[1], qf(c));
            mma_1688_t<T>(c4[2 * h + 1], r[2], r[3], qf(c + 1));
            if constexpr (QTerms == 3) {
                mma_t<T>(res, r[0], r[1], r[2], r[3], qf(kChunks + c),
                         qf(kChunks + c + 1));
                mma_t<T>(res, r[0], r[1], r[2], r[3], qf(2 * kChunks + c),
                         qf(2 * kChunks + c + 1));
            }
        }
        low(j, res);
        #pragma unroll
        for (int i = 0; i < 4; ++i) {
            float e;
            grp[j][i] = two_sum(__fadd_rn(c4[0][i], c4[1][i]), __fadd_rn(c4[2][i], c4[3][i]), e);
            e_acc[i] = __fadd_rn(e_acc[i], e);
        }
    }
    #pragma unroll
    for (int span = 1; span < kChunks / 4; span *= 2) {
        #pragma unroll
        for (int j = 0; j + span < kChunks / 4; j += 2 * span) {
            #pragma unroll
            for (int i = 0; i < 4; ++i) {
                float e;
                grp[j][i] = two_sum(grp[j][i], grp[j + span][i], e);
                e_acc[i] = __fadd_rn(e_acc[i], e);
            }
        }
    }
    #pragma unroll
    for (int i = 0; i < 4; ++i) {
        sum[i] = grp[0][i];
        err[i] = __fadd_rn(e_acc[i], res[i]);
    }
}

template <int D, int QTerms, typename T = __half, typename QF>
__device__ __forceinline__ void score_tree_q(const T* k_tile, int stride, QF&& qf,
                                             float (&sum)[4], float (&err)[4])
{
    const int lane = threadIdx.x & 31;
    // ldmatrix x4 lane rows: tokens (lane & 7) + 8 * bit 3, dims + 8 * bit 4.
    const T* kp = k_tile + ((lane & 7) + ((lane >> 3) & 1) * 8) * stride + (lane >> 4) * 8;
    score_tree_a<D, QTerms, T>(
        [&](int j, uint32_t (&a)[4][2]) {
            #pragma unroll
            for (int h = 0; h < 2; ++h) {
                uint32_t r[4];
                ldsm_x4(r, kp + (2 * j + h) * 16);
                a[2 * h][0] = r[0];
                a[2 * h][1] = r[1];
                a[2 * h + 1][0] = r[2];
                a[2 * h + 1][1] = r[3];
            }
        },
        static_cast<QF&&>(qf), sum, err);
}

template <int D, int QTerms, typename T = __half>
__device__ __forceinline__ void score_tree(const T* k_tile, int stride, const uint32_t* s_qf,
                                           float (&sum)[4], float (&err)[4])
{
    const int lane = threadIdx.x & 31;
    score_tree_q<D, QTerms, T>(k_tile, stride, [&](int i) { return s_qf[i * 32 + lane]; },
                               sum, err);
}

// Finish score_tree's output: add the error back once, transpose through
// SMEM so each lane holds head g (the B fragment of P^T), and undo Q's
// scale. s[i]: head g, token 2qd + (i & 1) + 8 (i >> 1). `scratch` is
// kScratchFloats of this warp's SMEM (16-byte aligned).
__device__ __forceinline__ void scores_finish(const float (&sum)[4], const float (&err)[4],
                                              float* scratch, float q_unscale, float (&s)[4])
{
    const int lane = threadIdx.x & 31, g = lane >> 2, qd = lane & 3;
    #pragma unroll
    for (int i = 0; i < 4; ++i) {
        const float x = __fadd_rn(sum[i], err[i]);
        scratch[(2 * qd + (i & 1)) * kSStride + g + (i >> 1) * 8] = x;
    }
    __syncwarp();
    const float2 sa = *reinterpret_cast<const float2*>(scratch + g * kSStride + 2 * qd);
    const float2 sb = *reinterpret_cast<const float2*>(scratch + g * kSStride + 2 * qd + 8);
    __syncwarp();
    s[0] = sa.x * q_unscale;
    s[1] = sa.y * q_unscale;
    s[2] = sb.x * q_unscale;
    s[3] = sb.y * q_unscale;
}

// The score modifiers (_turbo_attn_score_mod.cuh) on this lane's four scores
// of the 16-token tile starting at absolute token `t0`: s[i] is head `head`
// (the lane's g of its group), token 2qd + (i & 1) + 8 (i >> 1). `real` is
// false for a padding head of the last group, whose slope and bias factors are
// not read.
__device__ __forceinline__ void score_mod4(float (&s)[4], const TqScoreMod& sm, int head,
                                           bool real, int t0)
{
#if TQ_SCORE_MOD
    const int qd = threadIdx.x & 3;
    const float slope = real ? tq_alibi_slope(sm, head) : 0.0f;
    #pragma unroll
    for (int i = 0; i < 4; ++i) {
        const int dpos = t0 + 2 * qd + (i & 1) + 8 * (i >> 1) - sm.q_pos;
        s[i] = tq_score_mod(s[i], slope, dpos);
        if (real) s[i] = tq_rel_bias_add(s[i], sm, head, dpos);
    }
#else
    (void)s; (void)sm; (void)head; (void)real; (void)t0;
#endif
}

// Scores of the 16-token K tile for the 8 heads, in this lane's layout
// (s[i]: head g, token 2qd + (i & 1) + 8 (i >> 1)), unscaled. `scratch` is
// kScratchFloats of this warp's SMEM (16-byte aligned).
template <int D, int QTerms, typename T = __half>
__device__ __forceinline__ void scores(const T* k_tile, int stride, const uint32_t* s_qf,
                                       float* scratch, float q_unscale, float (&s)[4])
{
    float sum[4], err[4];
    score_tree<D, QTerms, T>(k_tile, stride, s_qf, sum, err);
    scores_finish(sum, err, scratch, q_unscale, s);
}

// ── Online softmax ───────────────────────────────────────────────────────

// P^T's B fragments of a scored tile and the O rescale of heads 2qd, 2qd+1:
// tokens 2qd, +1 (0) and 2qd + 8, +9 (1) as hi, lo (fp16) or hi, mid, lo
// (bf16).
template <typename T>
struct PFragT {
    uint32_t h0, l0, h1, l1;
    float sc_a, sc_b;
    // TQ_MMA_FAST: what the tile's P.V (of the scaled P) is multiplied by
    // (see softmax_tile), heads 2qd and 2qd + 1.
    float us_a, us_b;
};
template <>
struct PFragT<__nv_bfloat16> {
    uint32_t h0, m0, l0, h1, m1, l1;
    float sc_a, sc_b;
};
using PFrag = PFragT<__half>;

// Core online softmax update for head g over a 16-token tile: computes the
// tile max over tokens set in `live`, updates (m_run, d_run), writes the
// unscaled weights exp(s - m_new) (0 off `live`) into `p`, and returns head
// g's rescale factor sc = exp(m_old - m_new).
__device__ __forceinline__ float softmax_update(const float (&s)[4], unsigned live,
                                                float& m_run, float& d_run, float (&p)[4],
                                                bool emit_lse = false,
                                                float* chunk_lse_out = nullptr)
{
    const int qd = threadIdx.x & 3;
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
    #pragma unroll
    for (int i = 0; i < 4; ++i) p[i] = in[i] ? __expf(s[i] - m_new) : 0.0f;
    const float p_sum = (p[0] + p[1]) + (p[2] + p[3]);
    // One rounding, spelled out: left to ptxas, the contraction differs
    // between instantiations that must agree bit for bit.
    d_run = __fmaf_rn(d_run, sc, p_sum);
    if (emit_lse) {
        float ps = p_sum;
        ps += __shfl_xor_sync(kFull, ps, 1);
        ps += __shfl_xor_sync(kFull, ps, 2);
        if (qd == 0 && chunk_lse_out != nullptr)
            *chunk_lse_out = (ps > 0.0f) ? (m_new + __logf(ps)) : -1e10f;
    }
    return sc;
}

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
                                                float& m_run, float& d_run, const float (&pw)[4],
                                                bool emit_lse = false,
                                                float* chunk_lse_out = nullptr)
{
    const int qd = threadIdx.x & 3;
    float p[4];
    const float sc = softmax_update(s, live, m_run, d_run, p, emit_lse, chunk_lse_out);
    PFrag3 f;
    split3<T>(p[0] * pw[0] * kPScale, p[1] * pw[1] * kPScale, f.h0, f.m0, f.l0);
    split3<T>(p[2] * pw[2] * kPScale, p[3] * pw[3] * kPScale, f.h1, f.m1, f.l1);
    f.sc_a = __shfl_sync(kFull, sc, 8 * qd);
    f.sc_b = __shfl_sync(kFull, sc, 8 * qd + 4);
    return f;
}

// Fold a tile's scores into (m_run, d_run) of head g: the tile max over the
// tokens set in `live` (bit t = token t takes part; it must be nonzero),
// one rescale, and the weights exp(s - m) (0 off `live`) as P fragments.
//
// `pscale` (optional, this lane's four tokens in s[]'s layout) weights each
// P before its hi/lo split, leaving (m, d) on the unweighted P: a caller that
// stages V without a per-token factor folds the factor in here. It must keep
// pscale * P * kPScale inside fp16's range, i.e. pscale <= 1.
template <typename T = __half>
__device__ __forceinline__ PFragT<T> softmax_tile(const float (&s)[4], unsigned live,
                                                  float& m_run, float& d_run,
                                                  const float* pscale = nullptr,
                                                  float* sc_own = nullptr,
                                                  bool emit_lse = false,
                                                  float* chunk_lse_out = nullptr)
{
    const int qd = threadIdx.x & 3;
    float p[4];
    const float sc = softmax_update(s, live, m_run, d_run, p, emit_lse, chunk_lse_out);
    // Head g's own rescale, for a caller whose O rows are this lane's heads.
    if (sc_own != nullptr) *sc_own = sc;
    if (pscale != nullptr) {
        #pragma unroll
        for (int i = 0; i < 4; ++i) p[i] *= pscale[i];
    }
    PFragT<T> f;
    if constexpr (std::is_same_v<T, __half> && TQ_MMA_FAST) {
        // P as fp16 hi + lo (see accumulate_pv). The tile's weights of head
        // g are scaled by a power of two that brings their sum into
        // (kPScale / 2, kPScale]: every weight fits fp16, and so does the lo
        // term of any weight that matters, at any softmax temperature. (A
        // sum near 1 leaves a small weight's lo subnormal, dropping the bits
        // the lo term carries; the exact arm's fixed kPScale leaves a tile
        // far below the running max subnormal.) The scale is undone in fp32.
        float ps = (p[0] + p[1]) + (p[2] + p[3]);
        ps += __shfl_xor_sync(kFull, ps, 1);
        ps += __shfl_xor_sync(kFull, ps, 2);
        int k = 0;
        if (ps > 0.0f) k = min(20, max(-100, ((__float_as_int(ps) >> 23) & 0xff) - 126));
        const float pw = __int_as_float((127 - k) << 23) * kPScale;
        const float us = __int_as_float((127 + k) << 23);
        split_hi_lo(p[0] * pw, p[1] * pw, f.h0, f.l0);
        split_hi_lo(p[2] * pw, p[3] * pw, f.h1, f.l1);
        f.us_a = __shfl_sync(kFull, us, 8 * qd);
        f.us_b = __shfl_sync(kFull, us, 8 * qd + 4);
    } else if constexpr (std::is_same_v<T, __half>) {
        split_hi_lo(p[0] * kPScale, p[1] * kPScale, f.h0, f.l0);
        split_hi_lo(p[2] * kPScale, p[3] * kPScale, f.h1, f.l1);
    } else {
        split3<T>(p[0] * kPScale, p[1] * kPScale, f.h0, f.m0, f.l0);
        split3<T>(p[2] * kPScale, p[3] * kPScale, f.h1, f.m1, f.l1);
    }
    // O's columns are heads 2qd and 2qd + 1: their rescale lives on lanes
    // 8 qd and 8 qd + 4.
    f.sc_a = __shfl_sync(kFull, sc, 8 * qd);
    f.sc_b = __shfl_sync(kFull, sc, 8 * qd + 4);
    return f;
}

// ── P.V ──────────────────────────────────────────────────────────────────

// O = O * rescale + V^T P^T over the 16-token V tile.
//
// accumulate_pv_a takes V^T's A fragments of m block mb from `vf(mb, r)`:
// r[0] and r[1] are O rows g and g + 8 at tokens 2qd, +1, r[2] and r[3] the
// same rows at tokens 2qd + 8, +9. Which dim a row stands for is the
// caller's (accumulate_pv: dim 16 mb + row), and O's rows follow it.
template <int D, typename T = __half, typename VF>
__device__ __forceinline__ void accumulate_pv_a(VF&& vf, const PFragT<T>& pf,
                                                float (&o)[D / 16][4])
{
    #pragma unroll
    for (int mb = 0; mb < D / 16; ++mb) {
        uint32_t r[4];
        vf(mb, r);
        float a[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        float b[4] = {0.0f, 0.0f, 0.0f, 0.0f};
        if constexpr (std::is_same_v<T, __half> && TQ_MMA_FAST) {
            // The exact arm's two mmas (hi over lo per 8 tokens, fp32
            // accumulate), scaled back by the tile's power of two.
            mma_16816(a, r[0], r[1], r[0], r[1], pf.h0, pf.l0);
            mma_16816(b, r[2], r[3], r[2], r[3], pf.h1, pf.l1);
            o[mb][0] = fmaf(o[mb][0], pf.sc_a, (a[0] + b[0]) * pf.us_a);
            o[mb][1] = fmaf(o[mb][1], pf.sc_b, (a[1] + b[1]) * pf.us_b);
            o[mb][2] = fmaf(o[mb][2], pf.sc_a, (a[2] + b[2]) * pf.us_a);
            o[mb][3] = fmaf(o[mb][3], pf.sc_b, (a[3] + b[3]) * pf.us_b);
            continue;
        } else if constexpr (std::is_same_v<T, __half>) {
            mma_16816(a, r[0], r[1], r[0], r[1], pf.h0, pf.l0);
            mma_16816(b, r[2], r[3], r[2], r[3], pf.h1, pf.l1);
        } else {
            float c[4] = {0.0f, 0.0f, 0.0f, 0.0f};
            mma_16816_bf16(a, r[0], r[1], r[0], r[1], pf.h0, pf.m0);
            mma_16816_bf16(b, r[2], r[3], r[2], r[3], pf.h1, pf.m1);
            mma_16816_bf16(c, r[0], r[1], r[2], r[3], pf.l0, pf.l1);
            #pragma unroll
            for (int i = 0; i < 4; ++i) b[i] += c[i];
        }
        o[mb][0] = fmaf(o[mb][0], pf.sc_a, a[0] + b[0]);
        o[mb][1] = fmaf(o[mb][1], pf.sc_b, a[1] + b[1]);
        o[mb][2] = fmaf(o[mb][2], pf.sc_a, a[2] + b[2]);
        o[mb][3] = fmaf(o[mb][3], pf.sc_b, a[3] + b[3]);
    }
}

template <int D, typename T = __half>
__device__ __forceinline__ void accumulate_pv(const T* v_tile, int stride, const PFragT<T>& pf,
                                              float (&o)[D / 16][4])
{
    const int lane = threadIdx.x & 31;
    // ldmatrix x4.trans lane rows: tokens (lane & 7) + 8 * bit 4, dims + 8 * bit 3.
    const T* vp = v_tile + ((lane & 7) + (lane >> 4) * 8) * stride + ((lane >> 3) & 1) * 8;
    accumulate_pv_a<D, T>([&](int mb, uint32_t (&r)[4]) { ldsm_x4_trans(r, vp + mb * 16); },
                          pf, o);
}

// Store this lane's O, times fa (head 2qd) / fb (head 2qd + 1) and without
// kPScale, into `dst` [kHeads][dst_stride] fp32 by (head, dim).
//
// store_o_map places row r of m block mb at dim `dim_of(mb, r)` (r = g or
// g + 8), for an O whose rows accumulate_pv_a's caller permuted.
template <int D, typename DimOf>
__device__ __forceinline__ void store_o_map(const float (&o)[D / 16][4], float fa, float fb,
                                            float* dst, int dst_stride, DimOf&& dim_of)
{
    const int lane = threadIdx.x & 31, g = lane >> 2, qd = lane & 3;
    fa *= kPUnscale;
    fb *= kPUnscale;
    float* oa = dst + (2 * qd) * dst_stride;
    float* ob = oa + dst_stride;
    #pragma unroll
    for (int mb = 0; mb < D / 16; ++mb) {
        const int d0 = dim_of(mb, g), d1 = dim_of(mb, g + 8);
        oa[d0] = o[mb][0] * fa;
        ob[d0] = o[mb][1] * fb;
        oa[d1] = o[mb][2] * fa;
        ob[d1] = o[mb][3] * fb;
    }
}

template <int D>
__device__ __forceinline__ void store_o(const float (&o)[D / 16][4], float fa, float fb,
                                        float* dst, int dst_stride)
{
    store_o_map<D>(o, fa, fb, dst, dst_stride, [](int mb, int r) { return mb * 16 + r; });
}

// ── Inter-warp / group merge & sub-tile helpers ─────────────────────────

// Bit t: token t0 + t of the 16-token sub-tile lies in [lo, hi).
__device__ __forceinline__ unsigned range_bits(int t0, int lo, int hi)
{
    const int a = min(max(lo - t0, 0), kSub);
    const int b = min(max(hi - t0, 0), kSub);
    return b > a ? (((1u << b) - 1u) & ~((1u << a) - 1u)) : 0u;
}

// First 16-token sub-tile >= floor(lo / kSub) * kSub owned by group `grp` of
// `kGroups` (by absolute sub-tile index mod kGroups).
template <int kGroups>
__device__ __forceinline__ int first_subtile(int lo, int grp)
{
    const int s0 = (lo / kSub) * kSub;
    return s0 + ((grp - (s0 / kSub) % kGroups + kGroups) % kGroups) * kSub;
}

// Rescale this group/warp's O to the inter-group max across [0, kGroups) and
// store into `dst` [kHeads][dst_stride]. `m_of(k, h)` returns group k's
// running max for local head h in 0..kHeads-1.
template <int D, int kGroups, typename MOf, typename DimOf>
__device__ __forceinline__ void store_o_merge_map(const float (&o)[D / 16][4], int my_group,
                                                  MOf&& m_of, float* dst, int dst_stride,
                                                  DimOf&& dim_of)
{
    const int qd = threadIdx.x & 3;
    const int ha = 2 * qd, hb = ha + 1;
    float ma = -1e30f, mbx = -1e30f;
    #pragma unroll
    for (int k = 0; k < kGroups; ++k) {
        ma = fmaxf(ma, m_of(k, ha));
        mbx = fmaxf(mbx, m_of(k, hb));
    }
    store_o_map<D>(o, __expf(m_of(my_group, ha) - ma), __expf(m_of(my_group, hb) - mbx),
                   dst, dst_stride, static_cast<DimOf&&>(dim_of));
}

template <int D, int kGroups, typename MOf>
__device__ __forceinline__ void store_o_merge(const float (&o)[D / 16][4], int my_group,
                                              MOf&& m_of, float* dst, int dst_stride)
{
    store_o_merge_map<D, kGroups>(o, my_group, static_cast<MOf&&>(m_of), dst, dst_stride,
                                  [](int mb, int r) { return mb * 16 + r; });
}

// Inter-warp/group LSE merge across [0, kGroups): max then __fmaf_rn in
// group order so decode and verify agree bit for bit.
template <int kGroups, typename MOf, typename DOf>
__device__ __forceinline__ void merge_lse(MOf&& m_of, DOf&& d_of, float* dst_lse)
{
    float m = -1e30f;
    #pragma unroll
    for (int k = 0; k < kGroups; ++k) m = fmaxf(m, m_of(k));
    float d = 0.0f;
    #pragma unroll
    for (int k = 0; k < kGroups; ++k) d = __fmaf_rn(d_of(k), __expf(m_of(k) - m), d);
    dst_lse[0] = m;
    dst_lse[1] = d;
}

// ── cp.async ─────────────────────────────────────────────────────────────

__device__ __forceinline__ void cp_async16(void* dst, const void* src)
{
    const uint32_t d = (uint32_t)__cvta_generic_to_shared(dst);
    asm volatile("cp.async.cg.shared.global [%0], [%1], 16;\n" :: "r"(d), "l"(src) : "memory");
}

// 16 bytes, of which the first `src_bytes` (0..16) are read and the rest
// zero-filled: a row outside the walk lands as zeros without a branch
// around the copy.
__device__ __forceinline__ void cp_async16_zfill(void* dst, const void* src, int src_bytes)
{
    const uint32_t d = (uint32_t)__cvta_generic_to_shared(dst);
    asm volatile("cp.async.cg.shared.global [%0], [%1], 16, %2;\n"
                 :: "r"(d), "l"(src), "r"(src_bytes) : "memory");
}

__device__ __forceinline__ void cp_async4(void* dst, const void* src)
{
    const uint32_t d = (uint32_t)__cvta_generic_to_shared(dst);
    asm volatile("cp.async.ca.shared.global [%0], [%1], 4;\n" :: "r"(d), "l"(src) : "memory");
}

// 8 bytes (cp.async.cg is 16-byte only, so this goes through L1 like the
// 4-byte copy): code rows that are whole 8- but not 16-byte chunks.
__device__ __forceinline__ void cp_async8(void* dst, const void* src)
{
    const uint32_t d = (uint32_t)__cvta_generic_to_shared(dst);
    asm volatile("cp.async.ca.shared.global [%0], [%1], 8;\n" :: "r"(d), "l"(src) : "memory");
}

// N bytes (4, 8 or 16), of which the first `src_bytes` (0..N) are read
// and the rest zero-filled.
template <int N>
__device__ __forceinline__ void cp_async_zfill(void* dst, const void* src, int src_bytes)
{
    static_assert(N == 16 || N == 8 || N == 4, "cp.async copies 4, 8 or 16 bytes");
    if constexpr (N == 16) {
        cp_async16_zfill(dst, src, src_bytes);
    } else {
        const uint32_t d = (uint32_t)__cvta_generic_to_shared(dst);
        asm volatile("cp.async.ca.shared.global [%0], [%1], %2, %3;\n"
                     :: "r"(d), "l"(src), "n"(N), "r"(src_bytes) : "memory");
    }
}

template <int N>
__device__ __forceinline__ void cp_async_bytes(void* dst, const void* src)
{
    static_assert(N == 16 || N == 8 || N == 4, "code rows copy in 16-, 8- or 4-byte chunks");
    if constexpr (N == 16) cp_async16(dst, src);
    else if constexpr (N == 8) cp_async8(dst, src);
    else cp_async4(dst, src);
}

__device__ __forceinline__ void cp_async_commit()
{
    asm volatile("cp.async.commit_group;\n" ::: "memory");
}

template <int N>
__device__ __forceinline__ void cp_async_wait()
{
    asm volatile("cp.async.wait_group %0;\n" :: "n"(N) : "memory");
}

}  // namespace tq_mma
