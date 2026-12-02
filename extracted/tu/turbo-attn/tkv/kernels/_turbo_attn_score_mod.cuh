// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Score modifiers of the decode / verify kernels: attention logit soft-capping
// and ALiBi. One definition, so every body that forms a Q.K score applies the
// same function, in the same order, to the score as the body forms it (the
// softmax scale already folded into Q):
//
//     s <- cap * tanh(s / cap)                  (TQ_SOFTCAP)
//     s <- s + slope[head] * (k_pos - q_pos)    (TQ_ALIBI)
//
// before the mask and the softmax. A third modifier is the low-rank relative
// bias of a model whose attention adds, per query token t and head h,
//
//     s <- s + sum_k r[t, h, k] * P[k, d]   for 0 <= d < E, d = q_pos - k_pos
//
// (TQ_RELBIAS; zero outside the window, never clamped), computed per score
// from the token's factors and the table's column, so no [T, H, E] tensor is
// materialised. Positions are absolute (the key's index in
// its sequence, the query's own index), so a split range, a sliding window or
// a verify row changes which keys are visited, never what a key is offset by.
//
// Both are build parameters. A build without them defines neither macro, and
// every function below then compiles to the identity, so the default decode
// kernels carry no code for them and keep their machine code.
//
//   TQ_SOFTCAP  a float literal (the cap); defined only for a soft-capped build.
//   TQ_ALIBI    1 for an ALiBi build, whose kernels take one extra pointer, the
//               per-local-query-head fp32 slopes, as their last parameter.
//   TQ_RELBIAS  1 for a relative-bias build, whose kernels take, after any
//               ALiBi slopes, the factors [T, H, 16] (fp32), the table [16, E]
//               (fp32), E and the factors' row stride in floats (H * 16).
//               Exclusive with soft-capping and ALiBi.
#pragma once

#include <cuda_runtime.h>

#ifdef TQ_SOFTCAP
#define TQ_SOFTCAP_ON 1
#else
#define TQ_SOFTCAP_ON 0
#endif
#ifndef TQ_ALIBI
#define TQ_ALIBI 0
#endif
#ifndef TQ_RELBIAS
#define TQ_RELBIAS 0
#endif
// A relative-bias build reads the factors and the table (0) or the per-distance logits (1).
#ifndef TQ_RB_LOGITS
#define TQ_RB_LOGITS 0
#endif
#if TQ_RB_LOGITS && !TQ_RELBIAS
#error "TQ_RB_LOGITS is a form of the relative bias: it needs TQ_RELBIAS"
#endif
#if TQ_RELBIAS && (TQ_SOFTCAP_ON || TQ_ALIBI)
#error "TQ_RELBIAS excludes soft-capping and ALiBi: no served model combines them"
#endif
#define TQ_SCORE_MOD (TQ_SOFTCAP_ON || TQ_ALIBI || TQ_RELBIAS)
// The rank of the relative bias' factorisation.
#define TQ_RB_RANK 16

// What a body reads to modify a score: the slopes (null unless TQ_ALIBI) and
// the absolute position of the query row it scores (a body that walks several
// rows, the verify kernels, adds the row's offset to it). The relative bias
// reads the factors of the row it scores, `rb_r` ([H][16], this row's), the
// table `rb_p` ([16][rb_e]) and `rb_row`, the floats between two rows'
// factors; a body that walks several rows moves to a row with tq_score_mod_at.
struct TqScoreMod {
    const float* slopes;
    int q_pos;
    const float* rb_r;
    const float* rb_p;
    int rb_e;
    int rb_row;
};

// `base` (whose factors are those of the CTA's first row) moved to the row
// `row` rows on, whose query token sits at absolute position `q_pos`.
__device__ __forceinline__ TqScoreMod tq_score_mod_at(const TqScoreMod& base, int q_pos, int row)
{
    TqScoreMod sm = base;
    sm.q_pos = q_pos;
#if TQ_RELBIAS
    sm.rb_r = base.rb_r + (size_t)row * base.rb_row;
#else
    (void)row;
#endif
    return sm;
}

// tanh(x) by expm1: tanh(|x|) = -em / (2 + em), em = expm1(-2|x|). Accurate
// across the range under --use_fast_math, where tanhf lowers to tanh.approx
// (2^-11): a cap of tens turns that into a logit error of order 1e-2.
__device__ __forceinline__ float tq_tanh_accurate(float x)
{
    const float em = expm1f(-2.0f * fabsf(x));
    return copysignf(-em / (2.0f + em), x);
}

__device__ __forceinline__ float tq_alibi_slope(const TqScoreMod& sm, int head)
{
#if TQ_ALIBI
    return __ldg(sm.slopes + head);
#else
    (void)sm;
    (void)head;
    return 0.0f;
#endif
}

// The modified score; `slope` from tq_alibi_slope, `dpos` = k_pos - q_pos.
__device__ __forceinline__ float tq_score_mod(float s, float slope, int dpos)
{
#if TQ_SOFTCAP_ON
    s = TQ_SOFTCAP * tq_tanh_accurate(s * (1.0f / TQ_SOFTCAP));
#endif
#if TQ_ALIBI
    s = __fmaf_rn(slope, (float)dpos, s);
#else
    (void)slope;
    (void)dpos;
#endif
    return s;
}

// The relative bias of head `head` for a key `dpos` = k_pos - q_pos on from
// the query (<= 0 for a visible key), added to `s`. Outside [0, E) back it is
// 0 and no table column is read. A build without TQ_RELBIAS returns `s` as is.
__device__ __forceinline__ float tq_rel_bias_add(float s, const TqScoreMod& sm, int head, int dpos)
{
#if TQ_RELBIAS
    const int d = -dpos;
    if (d < 0 || d >= sm.rb_e) return s;
#if TQ_RB_LOGITS
    // A logits build (its own module: TQ_RB_LOGITS is part of the build, never a runtime branch, because a branch
    // beside the factors loop costs the verify loaders registers): `rb_r` holds the dot already evaluated per
    // distance (rel_bias.rel_logits, this same fma chain), [H][E] for this row, and the table is unused.
    return s + __ldg(sm.rb_r + head * sm.rb_e + d);
#else
    const float* r = sm.rb_r + head * TQ_RB_RANK;
    float acc = 0.0f;
    #pragma unroll 4
    for (int k = 0; k < TQ_RB_RANK; ++k)
        acc = __fmaf_rn(__ldg(r + k), __ldg(sm.rb_p + k * sm.rb_e + d), acc);
    return s + acc;
#endif
#else
    (void)sm;
    (void)head;
    (void)dpos;
    return s;
#endif
}
