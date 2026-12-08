// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Parameter blocks of the sparse selection family's kernels
// (_cuda_sparse_topk.cu), shared by the kernels and the launch pipeline
// (_tkv_aux_host.h). Each kernel takes one block by value, so the launch's
// parameter-size check (_tkv_launch.h) covers every field at once.
//
// Plain C++: included by nvcc and by the host compiler alike.
#pragma once

#include <cstdint>

// The generic top-k over a dense score matrix.
struct TqTopkArgs {
    const float* scores;
    const bool* valid;       // nullable: every entry competes
    const void* live;        // nullable: (rows,) per-row width, int32 or int64
    int64_t* out;
    int64_t score_stride;
    int64_t valid_stride;
    int64_t out_stride;
    int64_t base;
    int num_entries;
    int k;
    int k_pow2;
    int index_order;         // 1: ascending index; 0: score descending
    int live_is_i64;
};

// One step's plan: every query token becomes one row of a decode-shaped
// sparse call over its selected complete pages plus its trailing partial page.
struct TqIndexPlanArgs {
    const int* cu_seqlens_q;  // (R + 1,)
    const int* seq_lens;      // (R,)
    const int64_t* held;      // nullable (T, k): a selection to re-emit
    int64_t held_stride;
    int* row_of;              // (T,)  batch row of each token
    int* live;                // (T,)  complete pages visible to the token
    int* tail;                // (T,)  tokens on its trailing partial page
    int* indptr;              // (T + 1,)
    int* seq_lens_out;        // (T,)
    int* cu_seqlens_k;        // (T + 1,)
    int* last_page_len;       // (T,)
    int* group_start;         // (max_groups,) first token of each group, -1 past the last
    int num_rows;
    int num_tokens;
    int page_size;
    int k;
    int group;
    int max_groups;
};

// The fused indexer score + select + emission over one step's plan.
// The fused score-select streams a group's columns in at most kIndexMaxChunks
// chunks (one CTA each), none spanning fewer than kIndexMinChunkPerK * k
// columns: a chunk's fixed cost is one compaction and its share of the merge,
// about k entries each, so a narrower chunk spends more on handing over its
// survivors than it saves by scoring in parallel.
constexpr int kIndexMaxChunks = 32;
constexpr int kIndexMinChunkPerK = 8;

struct TqIndexScoreArgs {
    // Index queries (T, H, D), last dim contiguous; dtype 0 fp32, 1 bf16, 2 fp16.
    const void* q;
    int64_t q_s0;
    int64_t q_s1;
    // One key per page (P, D) bf16, last dim contiguous.
    const void* keys;
    int64_t key_s0;
    const int* block_table;   // (R, W)
    int64_t bt_s0;
    const float* head_weights;  // nullable (T, H)
    int64_t hw_s0;
    // Key RoPE: element d of the key at (row, column) reads
    // cos[row * kr_s0 + column * kr_s1 + d]. Null: keys are used as stored.
    const void* key_cos;
    const void* key_sin;
    int64_t kr_s0;
    int64_t kr_s1;
    // Query RoPE: row (q_pos ? q_pos[t] : t) of a (., rot) table. Null: as given.
    const void* q_cos;
    const void* q_sin;
    int64_t qr_s0;
    const void* q_pos;        // int32 or int64 (q_pos_is_i64)
    // The plan (TqIndexPlanArgs) this step was planned with.
    const int* row_of;
    const int* live;
    const int* tail;
    const int* group_start;
    // Zero between launches: (G,) group tickets, G = the grid's groups, then
    // (G, max_chunks) chunk tickets of a materialised split.
    int* counters;
    int max_chunks;           // chunks a materialised group may split into; < 2: none
    int resident;             // CTAs of this kernel the device holds at once
    // The workspace, read one of two ways (n_chunks says which):
    // * n_chunks == 0, scores materialised: (T, sc_s0 >= W) fp32 scores.
    // * n_chunks > 0, streamed: one candidate slot per (token, chunk) of
    //   `cand_cap` keys (the radix image of the score), `cand_cap` columns,
    //   then the slot's count. A chunk keeps only the entries that can still
    //   reach its top k, so a slot's size never depends on the row's width.
    float* scores;
    int64_t sc_s0;
    unsigned int* cand;
    int cand_cap;
    int n_chunks;             // streamed: chunks per group (grid.y); 0: materialised
    // A selection to re-emit instead of scoring (nullable, (T, k) int64).
    const int64_t* ids_in;
    int64_t ids_in_s0;
    // Outputs, each nullable.
    int64_t* ids_out;         // (T, k) selected columns, ascending, -1 padded
    int64_t ids_out_s0;
    const int* indptr;        // CSR row starts from the plan
    int* indices;             // CSR page ids
    int* bt_out;              // (T, k + 1) padded per-token page table
    int64_t bt_out_s0;
    float scale;
    int q_dtype;
    int rope_is_bf16;
    int q_pos_is_i64;
    int rot;
    int heads;
    int dim;
    int width;
    int num_pages;
    int num_tokens;
    int k;
    int group;
    // Keys, their RoPE tables and every stride are 16-byte aligned and the
    // rotation's halves split on whole 8-element runs: keys stage in runs.
    int vec8;
};
