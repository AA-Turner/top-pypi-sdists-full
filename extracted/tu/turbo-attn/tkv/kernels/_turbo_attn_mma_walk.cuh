// SPDX-License-Identifier: Apache-2.0
// The direct walk: mma fragments built in registers straight from landed code
// rows (no fp16 staging tile), shared by every decode body that walks a codec
// cache with mma.sync.m16n8k16 (S^T = K Q^T, O^T = V^T P^T).
//
// Layouts (lane = 4 g + qd):
//   K's A fragment of 16-dim chunk j, kf[j][0..3]: tokens g | g + 8 (rows) x
//     dims 16 j + 2 qd, +1 | 16 j + 8 + 2 qd, +1 (cols), in the mma's order
//     {(g, lo), (g + 8, lo), (g, hi), (g + 8, hi)}.
//   V^T's A fragment of the same 16 dims as an m block is K's transposed
//     (v_frags_from_k): where V aliases K (a shared latent) the words K was
//     built from are V's, so V costs four movmatrix per m block, no loads.
//
// Codes are an LSB-first bitstream per row; at 4 bits byte p holds dims 2p
// (low nibble) and 2p + 1. A byte maps to its two table entries as one
// half2 through a 256-entry pair table in SMEM (pair_table_store), already
// scaled by the caller's table scale; a token's norm is NOT in the
// fragment: the caller multiplies K's dot by it and folds V's into P.
#pragma once

#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cstdint>

#include "_turbo_attn_mma_core.cuh"

namespace tq_mma {

// The 8x8 b16 transpose across the warp: in, row g cols 2qd, 2qd + 1 of M;
// out, the same of M^T.
__device__ __forceinline__ uint32_t movm_trans(uint32_t x)
{
    uint32_t y;
    asm volatile("movmatrix.sync.aligned.m8n8.trans.b16 %0, %1;\n" : "=r"(y) : "r"(x));
    return y;
}

// The 256-entry pair table of a 16-entry scalar table times `scale`, rounded
// to fp16: entry b = (tab[b & 15], tab[b >> 4]) * scale, low dim first. Every
// thread of the block calls it; the caller's barrier publishes it.
__device__ __forceinline__ void pair_table_store(uint32_t* tab2, const float* tab, float scale,
                                                 int tid, int nthreads)
{
    for (int b = tid; b < 256; b += nthreads)
        tab2[b] = h2_bits(__floats2half2_rn(tab[b & 15] * scale, tab[b >> 4] * scale));
}

// K's A fragments of NJ 16-dim chunks of a 4-bit code run, for this lane's
// tokens: row `ra` (token g) and row `rb` (token g + 8) point at the run's
// first byte (a slice base; any byte alignment). Byte qd + 4 k of a row is
// chunk k / 2's (k even: dims 2qd, +1; odd: dims 8 + 2qd, +1).
template <int NJ>
__device__ __forceinline__ void direct_k_frags4(const uint8_t* ra, const uint8_t* rb,
                                                const uint32_t* tab2, uint32_t (&kf)[NJ][4])
{
    const int qd = threadIdx.x & 3;
    uint32_t ba[2 * NJ], bb[2 * NJ];
    #pragma unroll
    for (int k = 0; k < 2 * NJ; ++k) {
        ba[k] = ra[qd + 4 * k];
        bb[k] = rb[qd + 4 * k];
    }
    #pragma unroll
    for (int j = 0; j < NJ; ++j) {
        kf[j][0] = tab2[ba[2 * j]];
        kf[j][1] = tab2[bb[2 * j]];
        kf[j][2] = tab2[ba[2 * j + 1]];
        kf[j][3] = tab2[bb[2 * j + 1]];
    }
}

// V^T's A fragment of m block j from K's chunk j fragment (see the header).
__device__ __forceinline__ void v_frags_from_k(const uint32_t (&k)[4], uint32_t (&v)[4])
{
    v[0] = movm_trans(k[0]);
    v[1] = movm_trans(k[2]);
    v[2] = movm_trans(k[1]);
    v[3] = movm_trans(k[3]);
}

// S^T of the chunks against Q's B words (qf[2 j], qf[2 j + 1]: chunk j), two
// accumulator chains. Out: token g + 8 (i >> 1), head 2qd + (i & 1).
template <int NJ>
__device__ __forceinline__ void score_frags(const uint32_t (&kf)[NJ][4], const uint32_t* qf,
                                            float (&s)[4])
{
    float a[2][4] = {{0.f, 0.f, 0.f, 0.f}, {0.f, 0.f, 0.f, 0.f}};
    #pragma unroll
    for (int j = 0; j < NJ; ++j)
        mma_16816(a[j & 1], kf[j][0], kf[j][1], kf[j][2], kf[j][3], qf[2 * j], qf[2 * j + 1]);
    #pragma unroll
    for (int i = 0; i < 4; ++i) s[i] = a[0][i] + a[1][i];
}

// N words of a SMEM run whose start is A-byte aligned, through the widest
// loads that alignment allows.
template <int N, int A>
__device__ __forceinline__ void lds_words(uint32_t (&w)[N], const uint8_t* p)
{
    if constexpr (A % 16 == 0 && N % 4 == 0) {
        #pragma unroll
        for (int i = 0; i < N / 4; ++i) {
            const uint4 v = reinterpret_cast<const uint4*>(p)[i];
            w[4 * i] = v.x; w[4 * i + 1] = v.y; w[4 * i + 2] = v.z; w[4 * i + 3] = v.w;
        }
    } else if constexpr (A % 8 == 0 && N % 2 == 0) {
        #pragma unroll
        for (int i = 0; i < N / 2; ++i) {
            const uint2 v = reinterpret_cast<const uint2*>(p)[i];
            w[2 * i] = v.x; w[2 * i + 1] = v.y;
        }
    } else {
        #pragma unroll
        for (int i = 0; i < N; ++i) w[i] = reinterpret_cast<const uint32_t*>(p)[i];
    }
}

// The NB-bit field at bit o of w, o known to lie in [o_lo, o_hi] (constants
// once the caller's loops unroll, so the word is picked by selects, never by
// a dynamic register index).
template <int NB, int N>
__device__ __forceinline__ uint32_t field_at(const uint32_t (&w)[N], int o, int o_lo, int o_hi)
{
    const int a0 = o_lo >> 5, a1 = o_hi >> 5, a = o >> 5;
    uint32_t lo = w[a0], hi = a0 + 1 < N ? w[a0 + 1] : 0u;
    #pragma unroll
    for (int k = a0 + 1; k <= a1; ++k) {
        if (a == k) {
            lo = w[k];
            hi = k + 1 < N ? w[k + 1] : 0u;
        }
    }
    return __funnelshift_r(lo, hi, (unsigned)o & 31u) & ((1u << NB) - 1u);
}

// A GQA codec sub-tile's fragments straight from its landed rows
// (TkvDecodeLoader's async row: K codes, V codes, then the K and V norm words
// of an even/odd head pair; kRowB bytes a row). A dim pair is one 2 BW-bit
// field: the vq2 pair index, or two scalar codes, low dim first. Entries are
// the centroid pair times the token's norm in fp32, rounded to fp16, exactly
// as a staging store writes them.
template <int D, int LD, int KBW, int VBW, bool kVqK, bool kVqV, int kKB, int kVB, int kRowB,
          bool kExactHead>
struct TqDirectRows {
    static constexpr int kMBlocks = D / 16;
    // V: this lane's pairs are the kMBlocks contiguous pairs from g kMBlocks
    // (pair_dim): the kMBlocks 2 VBW bits from bit g kMBlocks 2 VBW of a row.
    static constexpr int kVBits = kMBlocks * 2 * VBW;
    // Whether every lane's run starts on a word (else it is shifted into
    // place once per row).
    static constexpr bool kVAligned = kVBits % 32 == 0;
    static constexpr int kVW = (kVBits + 31) / 32;
    static constexpr int kVAl = (kVBits / 8) % 16 == 0 ? 16 : ((kVBits / 8) % 8 == 0 ? 8 : 4);

    const float* kcent;  // K's table (vq2 half2 entries or scalar floats)
    const float* vcent;
    int norm_shift;      // this head's half of a norm word: (kv head & 1) * 16
    int g, qd;

    template <bool kIsV>
    __device__ __forceinline__ float2 pair(uint32_t b) const
    {
        constexpr bool kVq = kIsV ? kVqV : kVqK;
        constexpr int BW = kIsV ? VBW : KBW;
        const float* cent = kIsV ? vcent : kcent;
        if constexpr (kVq)
            return __half22float2(reinterpret_cast<const __half2*>(cent)[b]);
        else
            return make_float2(cent[b & ((1u << BW) - 1u)], cent[b >> BW]);
    }

    // The token's norm: its head's bf16 half of the side's word (K 0, V 4).
    __device__ __forceinline__ float norm(const uint8_t* row, int side_off) const
    {
        const uint32_t word = *reinterpret_cast<const uint32_t*>(row + kKB + kVB + side_off);
        const uint16_t nb = (uint16_t)(word >> norm_shift);
        return __bfloat162float(*reinterpret_cast<const __nv_bfloat16*>(&nb));
    }

    // K's A fragments of score chunks 4j .. 4j + 3 (dims 32 j ..), tokens g
    // (row ka, norm na) and g + 8 (kb, nb): chunk c holds dims 8c + 2qd, +1,
    // pair 4c + qd. Chunks 4j .. 4j + 3 are KBW words from byte 4 KBW j, and
    // this lane's field of chunk 4j + x sits at bit 8 KBW x + 2 KBW qd of them
    // (at 4 bits, byte qd of word x). An exact head's chunks past its stored
    // width meet a zero Q: they enter as +0 halves, never decoded.
    __device__ __forceinline__ void k_frag(const uint8_t* ka, const uint8_t* kb, float na, float nb,
                                           int j, uint32_t (&a)[4][2]) const
    {
        if (kExactHead && 32 * j >= LD) {
            #pragma unroll
            for (int x = 0; x < 4; ++x) a[x][0] = a[x][1] = 0u;
            return;
        }
        if constexpr (KBW == 4) {
            const unsigned ksel = 0x4440u | (unsigned)qd;  // byte qd, zero-extended
            const uint4 wa = *reinterpret_cast<const uint4*>(ka + 16 * j);
            const uint4 wb = *reinterpret_cast<const uint4*>(kb + 16 * j);
            const uint32_t xa[4] = {wa.x, wa.y, wa.z, wa.w};
            const uint32_t xb[4] = {wb.x, wb.y, wb.z, wb.w};
            #pragma unroll
            for (int x = 0; x < 4; ++x) {
                const float2 ca = pair<false>(__byte_perm(xa[x], 0u, ksel));
                const float2 cb = pair<false>(__byte_perm(xb[x], 0u, ksel));
                a[x][0] = h2_bits(__floats2half2_rn(ca.x * na, ca.y * na));
                a[x][1] = h2_bits(__floats2half2_rn(cb.x * nb, cb.y * nb));
            }
        } else {
            constexpr int kAl = (4 * KBW) % 16 == 0 ? 16 : ((4 * KBW) % 8 == 0 ? 8 : 4);
            uint32_t xa[KBW], xb[KBW];
            lds_words<KBW, kAl>(xa, ka + 4 * KBW * j);
            lds_words<KBW, kAl>(xb, kb + 4 * KBW * j);
            #pragma unroll
            for (int x = 0; x < 4; ++x) {
                const int lo = 8 * KBW * x, o = lo + 2 * KBW * qd;
                const float2 ca = pair<false>(field_at<2 * KBW>(xa, o, lo, lo + 6 * KBW));
                const float2 cb = pair<false>(field_at<2 * KBW>(xb, o, lo, lo + 6 * KBW));
                a[x][0] = h2_bits(__floats2half2_rn(ca.x * na, ca.y * na));
                a[x][1] = h2_bits(__floats2half2_rn(cb.x * nb, cb.y * nb));
            }
        }
        if constexpr (kExactHead) {
            #pragma unroll
            for (int x = 0; x < 4; ++x)
                if (8 * (4 * j + x) >= LD) a[x][0] = a[x][1] = 0u;
        }
    }

    // V's codes and norms of this lane's P tokens 2qd, +1, +8, +9.
    struct V {
        uint32_t c[4][kVW];
        float n[4];
    };
    __device__ __forceinline__ void v_load(const uint8_t* st, V& v) const
    {
        #pragma unroll
        for (int k = 0; k < 4; ++k) {
            const int r = 2 * qd + (k & 1) + (k >> 1) * 8;
            const uint8_t* row = st + r * kRowB;
            if constexpr (kVAligned) {
                lds_words<kVW, kVAl>(v.c[k], row + kKB + g * (kVBits / 8));
            } else {
                // One word past the run is read: the norm words follow the V
                // codes in every row.
                const int b0 = g * kVBits;
                const uint32_t* wp = reinterpret_cast<const uint32_t*>(row + kKB) + (b0 >> 5);
                uint32_t raw[kVW + 1];
                #pragma unroll
                for (int i = 0; i <= kVW; ++i) raw[i] = wp[i];
                #pragma unroll
                for (int i = 0; i < kVW; ++i)
                    v.c[k][i] = __funnelshift_r(raw[i], raw[i + 1], (unsigned)b0 & 31u);
            }
            v.n[k] = norm(row, 4);
        }
    }

    // V^T's A fragment of m block mb; m01 / m23 clear the halves of tokens
    // outside the walk (after the rounding, so a NaN their unlanded bytes
    // decode to is dropped too).
    __device__ __forceinline__ void v_frag(const V& v, int mb, uint32_t m01, uint32_t m23,
                                           uint32_t (&r)[4]) const
    {
        float2 c[4];
        #pragma unroll
        for (int k = 0; k < 4; ++k) {
            uint32_t f;
            if constexpr (VBW == 4) {
                f = __byte_perm(v.c[k][mb >> 2], 0u, 0x4440u | (unsigned)(mb & 3));
            } else {
                const int o = mb * 2 * VBW;
                f = field_at<2 * VBW>(v.c[k], o, o, o);
            }
            const float2 e = pair<true>(f);
            c[k] = make_float2(e.x * v.n[k], e.y * v.n[k]);
        }
        r[0] = h2_bits(__floats2half2_rn(c[0].x, c[1].x)) & m01;
        r[1] = h2_bits(__floats2half2_rn(c[0].y, c[1].y)) & m01;
        r[2] = h2_bits(__floats2half2_rn(c[2].x, c[3].x)) & m23;
        r[3] = h2_bits(__floats2half2_rn(c[2].y, c[3].y)) & m23;
    }
};

}  // namespace tq_mma
