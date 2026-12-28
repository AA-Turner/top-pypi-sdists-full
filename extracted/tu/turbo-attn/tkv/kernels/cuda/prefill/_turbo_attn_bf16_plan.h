// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The launches of the bf16 prefill kernel (_turbo_attn_bf16_paged.cu) for a run
// of sequences, as data (_tkv_plan.h): its grid, block, shared memory and
// argument, and the split combine behind it. No torch, no Python and no CUDA.
#pragma once

#include <cstdint>
#include <string>

#include "_tkv_combine_emit.h"
#include "_tkv_plan.h"
#include "_turbo_attn_bf16_params.h"

namespace tkv_bf16 {

// The m-blocks of a run. The kernel finds a block's sequence from
// cu_q[b] * gqa / TM + b, measured from cu_q[0]. When a run starts inside a
// block (its offsets are a slice of the step's), those floors can pass one more
// block than the run's own rows make.
constexpr int64_t m_blocks(int64_t rows, int64_t first_row, int gqa, int seqs, int tile_m)
{
    return rows * gqa / tile_m + seqs + (first_row * gqa % tile_m != 0);
}

// Where a launch finds its keys.
enum class Reads { kRows, kCodes, kCodesToDecode };

// What the kernel's build reads whenever it runs.
struct Build {
    bool alibi = false;
    int relbias = 0;
};

// Refuses a launch told to read what it has no address for. The kernel tells an
// absent input by one field alone and trusts the rest that belong to it.
inline void check_inputs(const Bf16Params& p, Reads reads, const Build& build)
{
    const auto need = [](bool told, const void* at, const char* what) {
        tkv_plan::need(told, at, "a bf16 prefill launch", what);
    };
    const bool coded = reads != Reads::kRows, attends = reads != Reads::kCodesToDecode;
    need(true, p.k, "k");
    need(true, p.v, "v");
    need(true, p.cu_k, "cu_k");
    need(coded || p.bt_row_stride != 0 || p.k_page_bytes != 0 || p.v_page_bytes != 0, p.block_table,
         "block_table");
    if (attends) {
        need(true, p.q, "q");
        need(true, p.cu_q, "cu_q");
        const bool parts = p.num_splits > 1 || p.o_accum != nullptr || p.lse_accum != nullptr;
        need(parts, p.o_accum, "o_accum");
        need(parts, p.lse_accum, "lse_accum");
        need(!parts, p.out, "out");
        need(build.alibi, p.alibi_slopes, "alibi_slopes");
        need(build.relbias != 0 || p.rel_e != 0, p.rel_r, "rel_r");
        need(build.relbias == 1, p.rel_p, "rel_p");
        need(p.sink_tok != 0, p.sink, "sink");
        need(p.ancestor_m != 0, p.ancestor, "ancestor");
    }
    if (!coded) return;
    const Bf16Codec& c = p.codec;
    const auto levels = [](const uint32_t (&tab)[8]) {
        uint32_t any = 0;
        for (uint32_t word : tab) any |= word;
        return any != 0;
    };
    need(true, c.k_norm, "k_norm");
    need(true, c.v_norm, "v_norm");
    need(!levels(c.k_tab), c.k_lut, "k_lut");
    need(!levels(c.v_tab), c.v_lut, "v_lut");
    const bool own = c.fresh_k != nullptr || c.fresh_v != nullptr || c.cached_len != nullptr
                     || c.fresh_off != nullptr;
    need(own, c.fresh_k, "fresh_k");
    need(own, c.fresh_v, "fresh_v");
    need(own, c.cached_len, "cached_len");
    need(own, c.fresh_off, "fresh_off");
}

inline void check_merge(const tkv_combine::Call& c)
{
    if (const char* what = tkv_combine::missing(c))
        throw tkv_plan::Refused(std::string("a merge of partials was given no address for ") + what);
}

// What stays fixed for a bound layer.
struct Layer {
    int head_dim;
    Build build;
    // Indices into the layer's kernels (tkv_plan::Launch::kernel).
    int32_t attend, combine;
    int combine_threads;
    // Strides, heads, page geometry, window, scale and score inputs. The rest
    // is filled per run.
    Bf16Params facts;
};

// Offsets and page rows are the run's own; q and out are the step's, whose rows
// the offsets index.
struct Run {
    tkv_plan::Address q, k, v, block_table, cu_q, cu_k, out, lse;
    int seqs, rows, first_row, splits;
};

inline uint64_t round_up(uint64_t bytes)
{
    return (bytes + tkv_plan::Scratch::kAlign - 1) / tkv_plan::Scratch::kAlign
           * tkv_plan::Scratch::kAlign;
}

// The most a run within these lengths takes.
inline tkv_plan::Limits limits(const Layer& l, int64_t max_rows, int max_splits)
{
    if (max_splits <= 1) return {0, 1};
    const uint64_t lse = (uint64_t)max_splits * max_rows * l.facts.num_q_heads * sizeof(float);
    return {round_up(lse * l.head_dim) + round_up(lse), 2};
}

inline void check(const Layer& l)
{
    if (!serves(l.head_dim))
        throw tkv_plan::Refused("the bf16 prefill kernel serves head dims 64, 128, 256 and 512, not "
                                + std::to_string(l.head_dim));
    const Bf16Params& p = l.facts;
    if (p.num_kv_heads <= 0 || p.num_q_heads % p.num_kv_heads != 0)
        throw tkv_plan::Refused(std::to_string(p.num_q_heads) + " query heads do not divide over "
                                + std::to_string(p.num_kv_heads) + " KV heads");
}

inline void attend(tkv_plan::Plan& plan, tkv_plan::Scratch& scratch, const Layer& l, const Run& r)
{
    using tkv_plan::Address;
    check(l);
    if (r.rows <= 0 || r.seqs <= 0) return;
    const Shape s = shape_of(l.head_dim);
    const int splits = r.splits > 1 ? r.splits : 1;
    Bf16Params p = l.facts;
    p.gqa = p.num_q_heads / p.num_kv_heads;
    p.q = reinterpret_cast<const uint8_t*>(r.q);
    p.k = reinterpret_cast<const uint8_t*>(r.k);
    p.v = reinterpret_cast<const uint8_t*>(r.v);
    p.block_table = reinterpret_cast<const int*>(r.block_table);
    p.cu_q = reinterpret_cast<const int*>(r.cu_q);
    p.cu_k = reinterpret_cast<const int*>(r.cu_k);
    p.out = reinterpret_cast<uint8_t*>(r.out);
    p.num_seqs = r.seqs;
    p.num_splits = splits;
    p.q_rows_total = r.rows * p.num_q_heads;
    const int64_t blocks = m_blocks(r.rows, r.first_row, p.gqa, r.seqs, s.tile_m);
    p.num_m_blocks = (int)blocks;
    const tkv_plan::Grid grid{(uint32_t)(blocks * p.num_kv_heads), (uint32_t)splits, 1};
    const tkv_plan::Grid block{(uint32_t)s.threads, 1, 1};
    p.o_accum = nullptr;
    p.lse_accum = nullptr;
    p.lse = splits == 1 ? reinterpret_cast<float*>(r.lse) : nullptr;
    if (splits == 1) {
        check_inputs(p, Reads::kRows, l.build);
        plan.launch(l.attend, tkv_plan::How::kPlain, grid, block, s.smem, p);
        return;
    }
    const uint64_t mark = scratch.mark();
    const uint64_t row = (uint64_t)p.num_q_heads * sizeof(float);
    const uint64_t lse_bytes = (uint64_t)splits * r.rows * row;
    const Address o = scratch.take(lse_bytes * l.head_dim, "split outputs");
    const Address lse = scratch.take(lse_bytes, "split log-sums");
    // The kernel indexes the partials by the step's rows; they hold the run's.
    p.o_accum = reinterpret_cast<float*>(o - r.first_row * row * l.head_dim);
    p.lse_accum = reinterpret_cast<float*>(lse - r.first_row * row);
    check_inputs(p, Reads::kRows, l.build);
    plan.launch(l.attend, tkv_plan::How::kPlain, grid, block, s.smem, p);

    const long long h = p.num_q_heads, d = l.head_dim;
    tkv_combine::Call c{};
    c.o_accum = reinterpret_cast<const float*>(o);
    c.lse_accum = reinterpret_cast<const float*>(lse);
    c.out = reinterpret_cast<void*>(r.out + (uint64_t)r.first_row * p.out_tok_bytes);
    c.splits = splits, c.tokens = r.rows, c.heads = p.num_q_heads, c.head_dim = l.head_dim;
    c.o_split = r.rows * h * d, c.o_tok = h * d, c.o_head = d;
    c.lse_split = r.rows * h, c.lse_tok = h, c.lse_head = 1;
    c.out_tok = p.out_tok_bytes / 2, c.out_head = p.out_head_bytes / 2;
    if (r.lse) {
        c.lse_out = reinterpret_cast<float*>(r.lse + r.first_row * row);
        c.lse_out_tok = h, c.lse_out_head = 1;
    }
    c.consume = true;
    check_merge(c);
    tkv_combine::emit(c, l.combine_threads, [&](unsigned at, unsigned threads, size_t smem, auto... args) {
        plan.launch(l.combine, tkv_plan::How::kPlain, {at, 1, 1}, {threads, 1, 1}, (uint32_t)smem, args...);
    });
    scratch.release(mark);
}

}  // namespace tkv_bf16
