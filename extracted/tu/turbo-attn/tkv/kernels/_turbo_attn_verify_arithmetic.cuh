// SPDX-License-Identifier: Apache-2.0
#pragma once

// Compile-time arithmetic contract of the packed Stream-K verify walk.
// The logical exchange is a 16-token x 8-column score tile, with four
// scores per lane. The policy describes how the physical MMA instructions
// consume that tile, the Q/V chunk widths and fragment representations,
// and how raw accumulators become FP32 scores/outputs. It never owns the
// KV traversal, masking, online softmax or split/CTA merge.
//
// Two policies, one per build (TQ_SKV_INT8): FP16 and INT8. Each lays its
// own fragments (k_code_word, k_ring_word, v_fragment: which head dims and
// tokens a lane's MMA operand words hold) and keeps the same logical exchange,
// so the walk and the producer never branch on the precision.
struct TqSkvFp16Arithmetic {
    using Word = uint32_t;
    using ScoreAccumulator = float;
    using KFragment = Word[4];
    using VFragment = Word[4];
    static constexpr int kTokenTile = 16;
    static constexpr int kColumns = 8;
    static constexpr int kQKStep = 16;
    static constexpr int kPVStep = 16;
    static constexpr int kQWordsPerStep = 2;
    static constexpr int kLaneOutputs = 4;
    static constexpr int kTableBytes = 2 * 256 * sizeof(Word);

    // `read(d)`: Q at dims d, d + 1 of this lane's column.
    template <int Slice, typename Read, typename Write>
    __device__ __forceinline__ static float prepare_q(int qd, Read read, Write write)
    {
        return tq_mma::build_q_frags_from<Slice, 1, __half>(
            [&](int c) { return read(8 * c + 2 * qd); }, write);
    }

    __device__ __forceinline__ static float centroid_scale(float mx)
    {
        float up = 1.0f, down = 1.0f;
        if (mx > 0.0f) tq_sk::pow2_bracket(mx, up, down);
        return down * 16384.0f;
    }

    __device__ __forceinline__ static Word pack_centroids(float2 c, float s)
    {
        return tq_mma::h2_bits(__floats2half2_rn(c.x * s, c.y * s));
    }

    __device__ __forceinline__ static Word pack_ring_pair(const int8_t* p)
    {
        const char2 v = *reinterpret_cast<const char2*>(p);
        return tq_mma::h2_bits(__halves2half2(__int2half_rn(v.x), __int2half_rn(v.y)));
    }

    // K step j's words of one token row: dims 16 j + 2 qd, +1 (lo) and
    // 16 j + 8 + 2 qd, +1 (hi), from its codes or its s8 ring row.
    // K word H (0: fragment words 0/1, 1: words 2/3) of MMA step j from a row's codes.
    template <int H>
    __device__ __forceinline__ static Word k_code_word(const Word* tab, const uint8_t* codes, int j, int qd)
    {
        return tab[codes[qd + 8 * j + 4 * H]];
    }

    // The same word from a ring row's s8 values.
    template <int H>
    __device__ __forceinline__ static Word k_ring_word(const int8_t* row, int j, int qd)
    {
        return pack_ring_pair(row + 16 * j + 8 * H + 2 * qd);
    }

    __device__ __forceinline__ static float q_factor(float scale, float tsc)
    {
        return scale / tsc;
    }

    __device__ __forceinline__ static float ring_factor(float scale, float tsc)
    {
        return scale * tsc;
    }

    template <typename ReadQ>
    __device__ __forceinline__ static void qk(
        ScoreAccumulator (&acc)[kLaneOutputs], const KFragment& k, ReadQ read_q)
    {
        tq_mma::mma_16816(acc, k[0], k[1], k[2], k[3], read_q(0), read_q(1));
    }

    __device__ __forceinline__ static float score(
        ScoreAccumulator acc, float qscale, float kscale)
    {
        return acc * qscale * kscale;
    }

    struct ProbabilityScale {
        float output;
        float weight;
    };

    __device__ __forceinline__ static ProbabilityScale probability_scale(float fmx, float tsc_v)
    {
        float up = 1.0f, down = 1.0f;
        if (fmx > 0.0f) tq_sk::pow2_bracket(fmx, up, down);
        return {up / tsc_v, down * tq_mma::kPScale};
    }

    struct Probability {
        Word h0, h1;
#if TQ_SKV_P2
        Word l0, l1;
#endif
    };

    __device__ __forceinline__ static void prepare_probability(
        Probability& p, const float (&pw)[kLaneOutputs])
    {
#if TQ_SKV_P2
        tq_mma::split_hi_lo(pw[0], pw[1], p.h0, p.l0);
        tq_mma::split_hi_lo(pw[2], pw[3], p.h1, p.l1);
#else
        p.h0 = tq_mma::h2_bits(__floats2half2_rn(pw[0], pw[1]));
        p.h1 = tq_mma::h2_bits(__floats2half2_rn(pw[2], pw[3]));
#endif
    }

    __device__ __forceinline__ static void v_fragment(const Word (&e)[4], Word (&v)[4])
    {
        v[0] = __byte_perm(e[0], e[1], 0x5410);
        v[1] = __byte_perm(e[0], e[1], 0x7632);
        v[2] = __byte_perm(e[2], e[3], 0x5410);
        v[3] = __byte_perm(e[2], e[3], 0x7632);
    }

    // Expose the accumulated P.V tile in FP32. Online softmax's rescaling
    // and the persistent output accumulator are common across policies.
    __device__ __forceinline__ static void pv(
        float (&acc)[kLaneOutputs], const Word (&v)[4], const Probability& p)
    {
#if TQ_SKV_P2
        float acc2[4] = {0.f, 0.f, 0.f, 0.f};
        tq_mma::mma_16816(acc, v[0], v[1], v[0], v[1], p.h0, p.l0);
        tq_mma::mma_16816(acc2, v[2], v[3], v[2], v[3], p.h1, p.l1);
        #pragma unroll
        for (int x = 0; x < 4; ++x) acc[x] += acc2[x];
#else
        tq_mma::mma_16816(acc, v[0], v[1], v[2], v[3], p.h0, p.h1);
#endif
    }
};

// INT8: the native int8 prefill route's contract (cuda/prefill/_turbo_attn_int8.cu)
// on the same logical tile. Q is symmetric s8 per (column, head-dim slice),
// K and V centroids s8 at the codebook's |max| / 127, a ring row its own s8
// bytes; Q.K is s8 x s8 summed exactly in int32 (m16n8k32), the token's K
// factor and the column's Q scale applied once per score. P is u8 at
// 255 / the sub-tile's largest V factor, V's factor riding in it, and P.V is
// u8 x s8 in int32 (m16n8k16), converted once per sub-tile into the common
// fp32 O. Needs sm_80.
//
// Lane layout: Q.K step j covers dims 32 j .. 32 j + 31; a lane's A/B words
// hold dims 32 j + 4 qd .. + 3 (lo) and 32 j + 16 + 4 qd .. + 3 (hi), so a
// ring row's word is one aligned load. P.V's k slot 4 qd + k is token
// 2 qd + (k & 1) + 8 (k >> 1), the token the walk's P lane holds.
struct TqSkvInt8Arithmetic {
    using Word = uint32_t;
    using ScoreAccumulator = int;
    using KFragment = Word[4];
    using VFragment = Word[2];
    static constexpr int kTokenTile = 16;
    static constexpr int kColumns = 8;
    static constexpr int kQKStep = 32;
    static constexpr int kPVStep = 16;
    static constexpr int kQWordsPerStep = 2;
    static constexpr int kLaneOutputs = 4;
    static constexpr int kTableBytes = 2 * 256 * sizeof(Word);

    // Exact for |i| < 2^22: |Q.K| <= 127^2 * 128 and |P.V| <= 255 * 127 * 16.
    __device__ __forceinline__ static float to_float(int i)
    {
        return __int_as_float(i + 0x4B400000) - 12582912.0f;
    }

    __device__ __forceinline__ static Word s8x4(float a, float b, float c, float d)
    {
        const int x = max(-127, min(127, __float2int_rn(a)));
        const int y = max(-127, min(127, __float2int_rn(b)));
        const int z = max(-127, min(127, __float2int_rn(c)));
        const int w = max(-127, min(127, __float2int_rn(d)));
        return __byte_perm(__byte_perm(x, y, 0x40), __byte_perm(z, w, 0x40), 0x5410);
    }

    template <int Slice, typename Read, typename Write>
    __device__ __forceinline__ static float prepare_q(int qd, Read read, Write write)
    {
        constexpr int kSteps = Slice / kQKStep;
        float2 x[kSteps][4];
        float amax = 0.0f;
        #pragma unroll
        for (int j = 0; j < kSteps; ++j) {
            #pragma unroll
            for (int h = 0; h < 2; ++h) {
                x[j][2 * h] = read(32 * j + 16 * h + 4 * qd);
                x[j][2 * h + 1] = read(32 * j + 16 * h + 4 * qd + 2);
                amax = fmaxf(amax, fmaxf(fmaxf(fabsf(x[j][2 * h].x), fabsf(x[j][2 * h].y)),
                                         fmaxf(fabsf(x[j][2 * h + 1].x), fabsf(x[j][2 * h + 1].y))));
            }
        }
        amax = fmaxf(amax, __shfl_xor_sync(tq_mma::kFull, amax, 1));
        amax = fmaxf(amax, __shfl_xor_sync(tq_mma::kFull, amax, 2));
        const float inv = amax > 0.0f ? 127.0f / amax : 0.0f;
        #pragma unroll
        for (int j = 0; j < kSteps; ++j) {
            #pragma unroll
            for (int h = 0; h < 2; ++h) {
                const float2 a = x[j][2 * h], b = x[j][2 * h + 1];
                write(2 * j + h, s8x4(a.x * inv, a.y * inv, b.x * inv, b.y * inv));
            }
        }
        return amax > 0.0f ? amax * (1.0f / 127.0f) : 1.0f;
    }

    __device__ __forceinline__ static float centroid_scale(float mx)
    {
        return mx > 0.0f ? 127.0f / mx : 1.0f;
    }

    // An s8 pair in the low half: the even dim's byte first.
    __device__ __forceinline__ static Word pack_centroids(float2 c, float s)
    {
        const int x = max(-127, min(127, __float2int_rn(c.x * s)));
        const int y = max(-127, min(127, __float2int_rn(c.y * s)));
        return __byte_perm(x, y, 0x40);
    }

    __device__ __forceinline__ static Word pack_ring_pair(const int8_t* p)
    {
        return *reinterpret_cast<const uint16_t*>(p);
    }

    // Dims 32j + 16H + 4qd .. +3: two codes (one u16 load), two s8 pairs.
    template <int H>
    __device__ __forceinline__ static Word k_code_word(const Word* tab, const uint8_t* codes, int j, int qd)
    {
        const uint32_t c = *reinterpret_cast<const uint16_t*>(codes + 16 * j + 8 * H + 2 * qd);
        return __byte_perm(tab[c & 0xFFu], tab[c >> 8], 0x5410);
    }

    template <int H>
    __device__ __forceinline__ static Word k_ring_word(const int8_t* row, int j, int qd)
    {
        return *reinterpret_cast<const uint32_t*>(row + 32 * j + 16 * H + 4 * qd);
    }

    __device__ __forceinline__ static float q_factor(float scale, float tsc)
    {
        return scale / tsc;
    }

    __device__ __forceinline__ static float ring_factor(float scale, float tsc)
    {
        return scale * tsc;
    }

    template <typename ReadQ>
    __device__ __forceinline__ static void qk(
        ScoreAccumulator (&acc)[kLaneOutputs], const KFragment& k, ReadQ read_q)
    {
#if __CUDA_ARCH__ >= 800
        asm(
            "mma.sync.aligned.m16n8k32.row.col.s32.s8.s8.s32 "
            "{%0,%1,%2,%3}, {%4,%5,%6,%7}, {%8,%9}, {%0,%1,%2,%3};\n"
            : "+r"(acc[0]), "+r"(acc[1]), "+r"(acc[2]), "+r"(acc[3])
            : "r"(k[0]), "r"(k[1]), "r"(k[2]), "r"(k[3]), "r"(read_q(0)), "r"(read_q(1)));
#else
        __trap();
#endif
    }

    __device__ __forceinline__ static float score(
        ScoreAccumulator acc, float qscale, float kscale)
    {
        return to_float(acc) * qscale * kscale;
    }

    struct ProbabilityScale {
        float output;
        float weight;
    };

    // weight * output == kPScale / tsc_v, the FP16 policy's unit.
    __device__ __forceinline__ static ProbabilityScale probability_scale(float fmx, float tsc_v)
    {
        if (!(fmx > 0.0f)) return {0.0f, 0.0f};
        return {fmx * (tq_mma::kPScale / 255.0f) / tsc_v, 255.0f / fmx};
    }

    struct Probability {
        Word p;
    };

    __device__ __forceinline__ static void prepare_probability(
        Probability& p, const float (&pw)[kLaneOutputs])
    {
        uint32_t u[4];
        #pragma unroll
        for (int x = 0; x < 4; ++x) u[x] = min(255u, __float2uint_rn(pw[x]));
        p.p = __byte_perm(__byte_perm(u[0], u[1], 0x40), __byte_perm(u[2], u[3], 0x40), 0x5410);
    }

    // e[k]: token 2 qd + (k & 1) + 8 (k >> 1)'s pair (row g's dim low, row
    // g + 8's high). Row g's A word takes the four low bytes, row g + 8's
    // the high ones.
    __device__ __forceinline__ static void v_fragment(const Word (&e)[4], Word (&v)[2])
    {
        const Word t01 = __byte_perm(e[0], e[1], 0x5410);
        const Word t23 = __byte_perm(e[2], e[3], 0x5410);
        v[0] = __byte_perm(t01, t23, 0x6420);
        v[1] = __byte_perm(t01, t23, 0x7531);
    }

    __device__ __forceinline__ static void pv(
        float (&acc)[kLaneOutputs], const Word (&v)[2], const Probability& p)
    {
        int c[4] = {0, 0, 0, 0};
#if __CUDA_ARCH__ >= 800
        asm(
            "mma.sync.aligned.m16n8k16.row.col.s32.s8.u8.s32 "
            "{%0,%1,%2,%3}, {%4,%5}, {%6}, {%0,%1,%2,%3};\n"
            : "+r"(c[0]), "+r"(c[1]), "+r"(c[2]), "+r"(c[3])
            : "r"(v[0]), "r"(v[1]), "r"(p.p));
#else
        __trap();
#endif
        #pragma unroll
        for (int x = 0; x < 4; ++x) acc[x] += to_float(c[x]);
    }
};
