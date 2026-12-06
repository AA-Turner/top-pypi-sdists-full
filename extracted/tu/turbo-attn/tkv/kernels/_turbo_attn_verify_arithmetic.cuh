// SPDX-License-Identifier: Apache-2.0
#pragma once

// Compile-time arithmetic contract of the packed Stream-K verify walk.
// The logical exchange is a 16-token x 8-column score tile, with four
// scores per lane. The policy describes how the physical MMA instructions
// consume that tile, the Q/V chunk widths and fragment representations,
// and how raw accumulators become FP32 scores/outputs. It never owns the
// KV traversal, masking, online softmax or split/CTA merge.
//
// Only FP16 is instantiated. A future integer policy can use an integer
// Q/K/P/V representation and integer MMA accumulation within the same
// logical exchange; a wider logical tile would additionally require an
// exchange/ownership layout. No runtime precision dispatch is in the loop.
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

    template <int Slice, typename Read, typename Write>
    __device__ __forceinline__ static float prepare_q(Read read, Write write)
    {
        return tq_mma::build_q_frags_from<Slice, 1, __half>(read, write);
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
