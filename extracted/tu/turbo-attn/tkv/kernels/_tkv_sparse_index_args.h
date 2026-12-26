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
// Words one token's persistent selection keeps past the scores before its
// per-CTA counts: the radix levels' histograms (11 + 11 + 10 bits).
constexpr int kIndexPersistHistWords = (1 << 11) + (1 << 11) + (1 << 10);
constexpr int kIndexMaxPersist = 1024;
// Bins of the persistent selection's first radix level (TqIndexScoreArgs::l0_off).
constexpr int kIndexL0Bins = 1 << 11;
// Bytes of one int8 key slot (TqIndexScoreArgs::key_fmt 2): 128 codes, then
// four float32 scales, one per 32 channels.
constexpr int kIndexS8Slot = 128 + 4 * 4;
// Shared-memory stride in bytes of one FP8 E4M3FN key slot (key_fmt 3,
// D = 128, key_group = 128): 128 code bytes, one fp32 scale, 4 bytes pad.
constexpr int kIndexFp8SmemStride = 128 + 4 + 4;

struct TqIndexScoreArgs {
    // Index queries (T, H, D), last dim contiguous; dtype 0 fp32, 1 bf16, 2 fp16.
    const void* q;
    int64_t q_s0;
    int64_t q_s1;
    // One key per page, key_s0 elements apart. key_fmt 0: bf16 (P, D), last
    // dim contiguous. key_fmt 1: packed FP4 slots (P, bytes): D / 2 bytes of
    // E2M1 codes (even channel in the low nibble), then D / key_group UE8M0
    // scale bytes, the layout DeepSeek V4 and V4.1 index keys are stored in.
    // key_fmt 2: int8 slots (P, bytes) of D = 128 codes, then D / 32 fp32
    // scales, each key rotated at its position and through the normalised
    // Hadamard when stored (sparse_index_key_store), so no key RoPE is given.
    // key_fmt 3: FP8 E4M3FN slots (P, bytes) of D code bytes, then
    // D / key_group float32 scales (e.g. 132-byte slots for D = 128,
    // key_group = 128, matching Mistral 5 / DeepSeek-V3.2 FP8 index keys).
    const void* keys;
    int64_t key_s0;
    int key_fmt;
    int key_group;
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
    // Key RoPE computed instead (nullable, exclusive with the tables): the
    // (rot / 2,) fp32 inverse frequencies, column w at position
    // w * key_pos_stride, as cos(torch.outer(t, inv_freq)) in the RoPE
    // tables' dtype (rope_is_bf16, from the query tables).
    const float* key_freq;
    int key_pos_stride;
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
    // Materialised and > 0: a cooperative launch of `persist` CTAs per group
    // (grid.y), each owning a contiguous run of the group's tiles; the
    // selection's histograms and per-CTA counts follow the (T, sc_s0) scores.
    int persist;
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
    // Column map (nullable, (T, M) int32): column w of token t is block-table
    // column col_map[t][w / map_block] * map_block + w % map_block, so a token
    // scores only the blocks it was handed (group 1). Emitted ids are mapped.
    const int* col_map;
    int64_t cm_s0;
    int map_block;
    // Columns per selected unit (a power of two dividing a key tile): a unit
    // scores as its best live column, the unit holding the token's last live
    // column always ranks first, and ids_out names units. 1: units are columns.
    int unit;
    // The bf16 boundaries DeepSeek V4's indexer was trained with: each head's
    // dot, its weighted ReLU and the head sum round to bf16.
    int round_bf16;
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
    // Bytes of one key-tile slot when a persistent CTA rings its key tiles
    // through cp.async (bf16 keys staged in runs, or int8 slots), and the
    // slots in the ring: 2 for bf16 keys; int8 keys keep ring_n - 1 tiles in
    // flight and score into an accumulator area past the slots. 0: one slot,
    // staged synchronously.
    int ring;
    int ring_n;
    // Byte offset past the key tile(s) of a one-token group's level-0
    // histogram, summed while scoring (persistent path); 0: none.
    int l0_off;
};

// Pooled index keys stored as int8 slots (TqIndexScoreArgs::key_fmt 2): row
// r of `rows` (bf16 (n, 128)) is rotated at its page's start position, through
// the normalised Hadamard and rounded per 32 channels into slot pages[r].
struct TqIndexKeyStoreArgs {
    const void* rows;
    int64_t rows_s0;
    const int* pages;         // (n,) destination slots; one outside the store is skipped
    // Key RoPE, one of: a computed angle, positions[r] * inv_freq (rot / 2,),
    // its cosine and sine rounded to bf16 when rope_is_bf16; or per-row
    // tables cos / sin (n, rot), bf16 when rope_is_bf16, rope_s0 apart. Neither:
    // no rotation.
    const int* positions;
    const float* inv_freq;
    const void* cos;
    const void* sin;
    int64_t rope_s0;
    int rope_is_bf16;
    int rot;
    int n;
    int num_pages;
    unsigned char* out;
    int64_t out_s0;
    // Optional fused write + page-pool + RMSNorm before RoPE + Hadamard + int8
    // store: when index_view != nullptr, row r of `rows` is written to
    // index_view[page, pos_in_page] (for slot = slots[r], page = slot / ratio),
    // all `ratio` rows of that page are averaged in fp32 and rounded to bf16,
    // normalized with `norm_w` (fp32 folded weight) and `eps`, and then stored
    // as an int8 slot in out[page]. Callers must ensure distinct pages per row.
    void* index_view;         // (P, ratio, 128) bf16, nullable
    int64_t index_s0;         // page stride in bf16 elements
    int64_t index_s1;         // slot-in-page stride in bf16 elements
    const void* slots;        // (n,) int32 or int64
    const float* norm_w;      // (128,) fp32 folded RMSNorm weight
    float eps;
    int ratio;
    int slots_is_i64;
};

// Union page builder for multi-token speculative verify: merges M <= 16
// sorted per-row selected block lists into one sorted union page list plus a
// per-page 16-bit token mask, appending the frontier pages containing the M
// verify tokens in ascending order so causal packed verify is exact.
struct TqBuildUnionPagesArgs {
    const int64_t* selected_ids;  // (M, K) int64 ascending per row, -1 padded
    int64_t sel_s0;
    const int* block_table;       // (1, W) int32
    const int* seq_len;           // (1,) int32
    int* union_pages;             // (max_union,) int32
    uint16_t* page_token_mask;    // (max_union,) uint16/int16
    int* indptr;                  // (2,) int32 -> [0, num_union]
    int* last_page_len;           // (1,) int32
    int* num_union;               // (1,) int32
    int m;
    int k;
    int width;
    int page_size;
    int max_union;
};
