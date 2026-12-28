// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The launch of the prefill split-KV combine (_cuda_prefill_split_combine.cu)
// from addresses, strides and sizes. The torch pipeline (_tkv_aux_host.h)
// submits it and the native prefill planner records it. Plain C++.
#pragma once

#include <cstddef>
#include <cstdint>

namespace tkv_combine {

struct Call {
    const float* o_accum;    // (S, T, H, D)
    const float* lse_accum;  // (S, T, H)
    void* out;               // (T, H, D) bf16, or fp32 under `fold`
    float* lse_out;          // (T, H), or null
    const float* sink;       // logits (H,) or (T, H) of a key that carries no value, or null
    int splits, tokens, heads, head_dim;
    // In elements.
    long long o_split, o_tok, o_head;
    long long lse_split, lse_tok, lse_head;
    long long out_tok, out_head;
    long long lse_out_tok, lse_out_head;
    long long sink_tok, sink_head;
    // The partials are scratch that nothing reads after the merge.
    bool consume;
    // The merge is a partial again, and may take the place of split 0.
    bool fold;
};

// The threads of a combine's CTA. A grid with no more rows than the card has
// SMs takes the latency of its rows' chains, which twice the threads halve.
constexpr int64_t kThreads = 128, kWideThreads = 256;
constexpr int64_t threads(int64_t rows, int64_t sms)
{
    return 0 < rows && rows <= sms ? kWideThreads : kThreads;
}

// Every 128-byte line of the partials lies inside one row, so the kernel may
// drop it from L2 after its last read. Contiguity is the caller's to hold.
inline bool discards(const Call& c)
{
    return c.consume && !c.fold && c.head_dim % 32 == 0
           && (reinterpret_cast<uintptr_t>(c.o_accum) & 127) == 0;
}

// The input or output a merge has a size for and no address, or null.
inline const char* missing(const Call& c)
{
    if (c.tokens == 0 || c.heads == 0) return nullptr;
    if (c.o_accum == nullptr) return "o_accum";
    if (c.lse_accum == nullptr) return "lse_accum";
    if (c.out == nullptr) return "out";
    if (c.lse_out == nullptr && (c.fold || c.lse_out_tok != 0 || c.lse_out_head != 0)) return "lse_out";
    if (c.sink == nullptr && (c.sink_tok != 0 || c.sink_head != 0)) return "sink";
    return nullptr;
}

// `launch(grid_x, block_x, smem, args...)`.
template <typename Launch>
inline void emit(const Call& c, int64_t threads, Launch&& launch)
{
    if (c.tokens == 0 || c.heads == 0) return;
    // A row's staged LSEs, the sink's behind them, rounded up to whole 16-byte
    // vectors: the compiler's vector load of the tail reads to the next 16
    // bytes (tests/kernels/test_prefill_split_combine_memcheck.py).
    const int staged = c.splits + (c.sink ? 1 : 0);
    const size_t smem = (size_t)((staged + 3) & ~3) * sizeof(float);
    launch((unsigned)(c.tokens * c.heads), (unsigned)threads, smem, c.o_accum, c.lse_accum, c.out,
           c.lse_out, c.splits, c.tokens, c.heads, c.head_dim, c.o_split, c.o_tok, c.o_head,
           c.lse_split, c.lse_tok, c.lse_head, c.out_tok, c.out_head, c.lse_out_tok,
           c.lse_out_head, c.fold ? 2 : (int)discards(c), c.sink, c.sink_tok, c.sink_head);
}

}  // namespace tkv_combine
