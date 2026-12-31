// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Standalone C ABI for libtkv.so (turbo-attn native C++/CUDA core).
// Zero Python, zero PyTorch, zero CUDA header dependencies.
#ifndef TKV_H
#define TKV_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#if defined(__GNUC__) || defined(__clang__)
#define TKV_API __attribute__((visibility("default")))
#else
#define TKV_API
#endif

#define TKV_API_VERSION 2

// Return the compiled libtkv.so C-ABI version (equals TKV_API_VERSION).
TKV_API int32_t tkv_api_version(void);

// Opaque handles
typedef struct tkv_context tkv_context_t;
typedef struct tkv_cache tkv_cache_t;
typedef struct tkv_plan tkv_plan_t;
typedef struct tkv_bound tkv_bound_t;
typedef struct tkv_manifest tkv_manifest_t;
typedef struct tkv_autotune_table tkv_autotune_table_t;
typedef struct tkv_calibration tkv_calibration_t;
typedef struct tkv_ring_mod tkv_ring_mod_t;
typedef struct tkv_qsa_mod tkv_qsa_mod_t;
typedef struct tkv_mla_glue_mod tkv_mla_glue_mod_t;
typedef struct tkv_kda_mod tkv_kda_mod_t;
typedef struct tkv_prefill_bf16_mod tkv_prefill_bf16_mod_t;
typedef struct tkv_prefill_int8_mod tkv_prefill_int8_mod_t;
typedef struct tkv_layer tkv_layer_t;

// POD dtype & tensor view (zero PyTorch/Python)
typedef enum tkv_dtype {
    TKV_DTYPE_UINT8 = 0,
    TKV_DTYPE_INT8 = 1,
    TKV_DTYPE_INT32 = 2,
    TKV_DTYPE_INT64 = 3,
    TKV_DTYPE_FP16 = 4,
    TKV_DTYPE_BF16 = 5,
    TKV_DTYPE_FP32 = 6,
} tkv_dtype_t;

typedef struct tkv_tensor_view {
    void* data;
    int64_t sizes[4];
    int64_t strides[4];  // in elements
    int32_t ndim;
    tkv_dtype_t dtype;
} tkv_tensor_view_t;

// Opaque CUDA stream (binary-compatible with cudaStream_t / CUstream)
typedef void* tkv_stream_t;

// Status codes
typedef enum tkv_status {
    TKV_OK = 0,
    TKV_ERR_INVALID_ARG = 1,
    TKV_ERR_CUDA = 2,
    TKV_ERR_NOT_FOUND = 3,
    TKV_ERR_ABI_MISMATCH = 4,
    TKV_ERR_UNSUPPORTED = 5,
    TKV_ERR_INTERNAL = 6,
} tkv_status_t;

// Decode kernel variant kind (matches tkv.runtime._autotune_cache)
typedef enum tkv_decode_variant {
    TKV_DECODE_VARIANT_SPLITK = 0,
    TKV_DECODE_VARIANT_SWA_SPLITK = 1,
} tkv_decode_variant_t;

// Decode reduce strategy (selected by planner / runtime)
typedef enum tkv_reduce_kind {
    TKV_REDUCE_SINGLE_FINAL = 0,  // num_splits == 1 && c_single_final: no phase-2 launch
    TKV_REDUCE_WARP = 1,          // num_splits <= warp_reduce_max_splits
    TKV_REDUCE_SPLIT = 2,         // multi-warp block reduce
} tkv_reduce_kind_t;

// Last thread-local error message (never NULL; empty string if none)
TKV_API const char* tkv_last_error(void);

// ---------------------------------------------------------------------------
// 1. Pure C++ KV Cache Layout & Codec Planner (host-only, no GPU required)
// ---------------------------------------------------------------------------

typedef struct tkv_layout {
    int32_t layout_version;
    int32_t head_dim;
    int32_t padded_dim;
    int32_t lane_dim;
    int32_t num_kv_heads;
    int32_t k_bits;
    int32_t v_bits;
    int32_t k_packed_dim;
    int32_t v_packed_dim;
    int32_t k_packed_off;
    int32_t v_packed_off;
    int32_t k_norm_off;
    int32_t v_norm_off;
    int32_t norm_stride;   // 0 for row slots; >0 for page-tail slots
    int32_t code_stride;   // total_bytes - norm_stride
    int32_t total_bytes;   // bytes per token for this layer
    int32_t page_size;     // 0 for row slots; multiple of 16 for page-tail
    int32_t page_tail;     // 1 if page-tail layout was selected, else 0
} tkv_layout_t;

// Compute exact byte layout matching tkv.kernels.cuda_compress_store.fused_cs_layout.
// Pass page_size <= 0 (or 1) for row slots, or a multiple of 16 for page-tail probe.
TKV_API tkv_status_t tkv_compute_layout(
    int32_t num_kv_heads,
    int32_t head_dim,
    int32_t k_bits,
    int32_t v_bits,
    int32_t page_size,
    tkv_layout_t* out_layout);

// ---------------------------------------------------------------------------
// 2. Pure C++ Dense/Ring Decode & MTP Verify Planner (host-only, no GPU required)
// ---------------------------------------------------------------------------

// One row of an optional autotune table passed to tkv_plan_decode.
typedef struct tkv_autotune_entry {
    int32_t batch;
    int32_t seq_len_bucket;
    int32_t variant;       // tkv_decode_variant_t
    int32_t num_splits;
    int32_t tile_tokens;
    int32_t min_blocks;    // -1 if None
    int32_t hpw;           // -1 if None, 8 for DECODE_HPW_MMA
} tkv_autotune_entry_t;

typedef struct tkv_decode_plan_req {
    uint32_t struct_size;             // must be sizeof(tkv_decode_plan_req_t)
    int32_t batch_size;
    int32_t max_seq_len;
    int32_t num_q_heads;
    int32_t num_kv_heads;
    int32_t head_dim;
    int32_t k_bits;
    int32_t v_bits;
    int32_t num_sms;
    int32_t sliding_window;           // 0 if full attention
    int32_t block_m;                  // 1 for single-token decode, >1 for MTP verify

    // Policy / flag knobs (0 = default)
    int32_t mma_allowed;              // 1 = allow tensor-core MMA body, 0 = SIMT
    int32_t hpw_override;             // -1 = unset, 0 = DECODE_HPW_MMA, >0 = SIMT hpw
    int32_t decode_batch_invariant;   // 0 or 1
    int32_t decode_pick_batch;        // 0 = default (8)
    int32_t accept_invariant;         // 0 or 1
    int32_t tile_width_invariant;     // 0 or 1
    int32_t decode_length_heuristic;  // 1 = enabled (default), 0 = disabled
    int32_t decode_balance;           // 1 = enabled (default), 0 = disabled
    int32_t kv_tile_tokens;           // 0 = default (128)
    int32_t reference_seq_len;        // 0 = default (2048)
    int32_t mtp_target_blocks;        // 0 = default (4 waves)
    int32_t mtp_decode_splits_pin;    // 0 = unpinned
    int32_t mtp_window_split_keys;    // 0 = uncapped
    int32_t warp_reduce_max_splits;   // 0 = default (8)
    int32_t reduce_nchunk;            // 0 = default (1)
    int32_t single_final_capable;     // 1 if kernel supports single_final

    // Optional measured autotune table (NULL / 0 -> static fallback heuristic)
    const tkv_autotune_entry_t* table;
    int32_t table_len;
} tkv_decode_plan_req_t;

typedef struct tkv_decode_plan {
    int32_t variant;                  // tkv_decode_variant_t
    int32_t num_splits;
    int32_t tile_tokens;
    int32_t min_blocks;               // -1 if None
    int32_t hpw;                      // -1 if None, 0 = DECODE_HPW_MMA
    int32_t use_mma;                  // 1 if hpw == 0 (DECODE_HPW_MMA)
    int32_t balance_enabled;          // 1 if work-list balancing is enabled
    int32_t plan_items;               // batch * (num_splits + 1)
    int32_t plan_rows;                // plan_items + 17 * batch
    int32_t reduce_kind;              // tkv_reduce_kind_t
    int32_t reduce_nchunk;            // effective nchunk (1 when rows*2 >= num_sms)
    int32_t capture_seq_len_bucket;   // representative_capture_seq_len(max_seq_len)
    // MTP verify fields (populated when block_m > 1)
    int32_t mtp_closed_form_splits;
    int32_t mtp_most_splits;
} tkv_decode_plan_t;

TKV_API tkv_status_t tkv_plan_decode(
    const tkv_decode_plan_req_t* req,
    tkv_decode_plan_t* out_plan);

// ---------------------------------------------------------------------------
// 3. Pure C++ Recent Ring Planner (host-only, no GPU required)
// ---------------------------------------------------------------------------

typedef struct tkv_ring_plan_req {
    uint32_t struct_size;             // must be sizeof(tkv_ring_plan_req_t)
    int32_t enabled;                  // 1 if recent_ring flag enabled
    int32_t head_dim;
    int32_t d_pad;                    // 0 = same as head_dim
    int32_t k_bits;
    int32_t v_bits;
    int32_t num_kv_heads;
    int32_t num_layers;               // number of ring-eligible layers
    int32_t max_seqs;
    int32_t recent_ring_seqs_cap;     // 0 = uncapped
    int32_t pinned_w;                 // <=0 = auto (128 wide / 64 narrow)
    int32_t drafts;
    int32_t max_tokens;
    int32_t page_size;                // 0 = unknown
    int64_t kv_budget_bytes;          // 0 = unbounded
    int64_t sibling_bytes;
} tkv_ring_plan_req_t;

typedef struct tkv_ring_plan {
    int32_t active;                   // 1 if ring is enabled & eligible
    int32_t w;
    int32_t lanes;
    int32_t slot_keyed;
    int64_t entries_per_layer;
    int64_t total_ring_bytes;
    char refusal_reason[128];         // non-empty when refused
} tkv_ring_plan_t;

TKV_API tkv_status_t tkv_plan_ring(
    const tkv_ring_plan_req_t* req,
    tkv_ring_plan_t* out_plan);

// ---------------------------------------------------------------------------
// 4. Pure C++ Prefill Int8 Choice Planner (wraps existing _prefill_choice.h)
// ---------------------------------------------------------------------------

typedef struct tkv_prefill_choice_req {
    uint32_t struct_size;             // must be sizeof(tkv_prefill_choice_req_t)
    int32_t head_dim;
    int32_t k_bits;
    int32_t v_bits;
    int32_t num_q_heads;
    int32_t num_kv_heads;
    int32_t q_len;
    int32_t kv_len;
    int32_t batch_size;
    int32_t num_sms;
    int32_t causal;
    int32_t window_left;              // -1 = full attention
    int32_t requant;
} tkv_prefill_choice_req_t;

typedef struct tkv_prefill_choice_out {
    int32_t build_id;                 // tkv_prefill::Build enum value
    int32_t num_splits;
    int32_t block_m;
    int32_t block_n;
} tkv_prefill_choice_out_t;

TKV_API tkv_status_t tkv_plan_prefill_int8_choice(
    const tkv_prefill_choice_req_t* req,
    tkv_prefill_choice_out_t* out_choice);

// ---------------------------------------------------------------------------
// 5. GPU Context, KV Cache, and Kernel Execution (CUDA Runtime only)
// ---------------------------------------------------------------------------

typedef struct tkv_config {
    uint32_t struct_size;             // must be sizeof(tkv_config_t)
    int32_t num_q_heads;
    int32_t num_kv_heads;
    int32_t head_dim;
    int32_t k_bits;
    int32_t v_bits;
    int32_t page_size;
    int32_t sliding_window;           // 0 = full attention
    int32_t device_id;                // CUDA device ordinal (default 0)
    // Paths to device-only fatbins (compiled with nvcc -fatbin -DTQ_DEVICE_ONLY=1)
    const char* compress_store_fatbin;
    const char* decode_fatbin;
    // Optional custom float32 codebooks on host (NULL = use built-in Lloyd's tables)
    const float* k_centroids_host;    // length 1 << k_bits
    const float* k_boundaries_host;   // length (1 << k_bits) - 1
    const float* v_centroids_host;    // length 1 << v_bits
    const float* v_boundaries_host;   // length (1 << v_bits) - 1
    const float* k_scale_inv_host;    // length num_kv_heads * head_dim (NULL = all 1.0f)
    const float* v_scale_inv_host;    // length num_kv_heads * head_dim (NULL = all 1.0f)
} tkv_config_t;

TKV_API tkv_status_t tkv_context_create(
    const tkv_config_t* cfg,
    tkv_context_t** out_ctx);

TKV_API void tkv_context_destroy(tkv_context_t* ctx);

TKV_API tkv_status_t tkv_context_get_layout(
    const tkv_context_t* ctx,
    tkv_layout_t* out_layout);

// Allocate a new GPU KV cache owned by libtkv.so
TKV_API tkv_status_t tkv_cache_create(
    tkv_context_t* ctx,
    int64_t num_pages,
    tkv_cache_t** out_cache);

// Zero-copy wrap an existing GPU KV cache buffer (e.g. from PyTorch tensor.data_ptr())
// Expected shape: (num_pages, page_size, total_bytes) uint8
TKV_API tkv_status_t tkv_cache_wrap(
    tkv_context_t* ctx,
    void* external_kv_ptr,
    int64_t num_pages,
    int64_t page_stride_bytes,
    int64_t token_stride_bytes,
    tkv_cache_t** out_cache);

TKV_API void tkv_cache_destroy(tkv_cache_t* cache);
TKV_API void* tkv_cache_data(const tkv_cache_t* cache);
TKV_API int64_t tkv_cache_num_pages(const tkv_cache_t* cache);

// Compress and store (num_tokens, num_kv_heads, head_dim) bf16 K/V into paged cache
typedef struct tkv_compress_store_args {
    uint32_t struct_size;     // must be sizeof(tkv_compress_store_args_t)
    const void* key;          // device ptr, bf16 [num_tokens, num_kv_heads, head_dim]
    const void* value;        // device ptr, bf16 [num_tokens, num_kv_heads, head_dim]
    const int64_t* slot_mapping;  // device ptr, int64 [num_tokens]
    int32_t num_tokens;
    int32_t split_sides;      // 0 or 1
    tkv_stream_t stream;      // NULL = default stream
} tkv_compress_store_args_t;

TKV_API tkv_status_t tkv_compress_store(
    tkv_context_t* ctx,
    tkv_cache_t* cache,
    const tkv_compress_store_args_t* args);

// Single-token paged decode attention over compressed KV cache
typedef struct tkv_decode_args {
    uint32_t struct_size;         // must be sizeof(tkv_decode_args_t)
    const void* q;                // device ptr, bf16 [batch, num_q_heads, head_dim]
    void* out;                    // device ptr, bf16 [batch, num_q_heads, head_dim]
    const int32_t* page_indices;  // device ptr, int32 [total_pages]
    const int32_t* page_indptr;   // device ptr, int32 [batch + 1]
    const int32_t* last_page_len; // device ptr, int32 [batch]
    int32_t batch_size;
    int32_t max_seq_len;          // used by C++ planner when num_splits == 0
    int32_t num_splits;           // 0 = auto-plan via tkv_plan_decode
    int32_t sliding_window;       // 0 = use context default
    int32_t vec_dequant;          // 0 or 1 (default 0)
    float* lse_out;               // optional device ptr, fp32 [batch, num_q_heads]
    const float* attn_sink;       // optional device ptr, fp32 [num_q_heads]
    const float* q_prescale;      // optional device ptr, fp32 [head_dim]
    tkv_stream_t stream;          // NULL = default stream
} tkv_decode_args_t;

TKV_API tkv_status_t tkv_attn_decode(
    tkv_context_t* ctx,
    const tkv_cache_t* cache,
    const tkv_decode_args_t* args);

// ---------------------------------------------------------------------------
// 6. Manifest Fatbin Resolver, Autotune JSON & Calibrated Codebook Loader
// ---------------------------------------------------------------------------

TKV_API tkv_status_t tkv_manifest_open(
    const char* manifest_json_path,
    const char* fatbin_dir_override,  // NULL = dirname(manifest_json_path) or $TKV_FATBIN_DIR
    tkv_manifest_t** out_manifest);

TKV_API void tkv_manifest_destroy(tkv_manifest_t* manifest);

// Resolve a logical kernel key (e.g. "compress_store:d128_k4_v4_h8") to an absolute fatbin path.
TKV_API tkv_status_t tkv_manifest_resolve(
    const tkv_manifest_t* manifest,
    const char* key,
    char* out_path,
    size_t out_path_cap);

// Load an autotune JSON artifact (tkv/data/decode_tune/*.json) for a shape matching (h_kv, h_q, head_dim, k_bw, v_bw, block_m).
// Pass <=0 for any axis to match the first shape in the file.
TKV_API tkv_status_t tkv_autotune_table_load(
    const char* json_path,
    int32_t h_kv,
    int32_t h_q,
    int32_t head_dim,
    int32_t k_bw,
    int32_t v_bw,
    int32_t block_m,
    tkv_autotune_table_t** out_table);

TKV_API void tkv_autotune_table_destroy(tkv_autotune_table_t* table);
TKV_API const tkv_autotune_entry_t* tkv_autotune_table_entries(
    const tkv_autotune_table_t* table,
    int32_t* out_len);

// Load a v59 calibration JSON (calibrations/*_v59.json).
TKV_API tkv_status_t tkv_calibration_load(
    const char* json_path,
    tkv_calibration_t** out_calib);

TKV_API void tkv_calibration_destroy(tkv_calibration_t* calib);

// Extract per-channel scale_inv (1.0 / scale) for one layer & side ("k" or "v").
TKV_API tkv_status_t tkv_calibration_get_scale_inv(
    const tkv_calibration_t* calib,
    int32_t layer_idx,
    int32_t is_v,
    float* out_scale_inv,
    int32_t max_elems,
    int32_t* out_num_elems);

// ---------------------------------------------------------------------------
// 7. Native CUDA Recent Ring Staging (replaces Triton ring.py / ring_slots.py)
// ---------------------------------------------------------------------------

TKV_API tkv_status_t tkv_ring_mod_load(
    const char* ring_stage_fatbin_path,
    tkv_ring_mod_t** out_mod);

TKV_API void tkv_ring_mod_destroy(tkv_ring_mod_t* mod);

TKV_API tkv_status_t tkv_ring_stage_claim(
    tkv_ring_mod_t* mod,
    const int64_t* slot_ptr,
    const int64_t* pos_ptr,
    const int64_t* end_ptr,
    const int64_t* lane_ptr,  // NULL if has_lane == 0
    int32_t* tag_ptr,
    int64_t* claim_ptr,
    int64_t* row_ptr,
    int32_t n,
    int64_t rows,
    int64_t w,
    int64_t k_chunks,
    int64_t lanes,
    tkv_stream_t stream);

TKV_API tkv_status_t tkv_ring_stage_tag(
    tkv_ring_mod_t* mod,
    const int64_t* slot_ptr,
    int32_t* tag_ptr,
    int64_t* claim_ptr,
    int64_t* row_ptr,
    int32_t n,
    tkv_stream_t stream);

TKV_API tkv_status_t tkv_ring_invalidate(
    tkv_ring_mod_t* mod,
    const int64_t* slot_ptr,
    int32_t* tag_ptr,
    int32_t n,
    int64_t rows,
    tkv_stream_t stream);

// ---------------------------------------------------------------------------
// 8. BoundStep Recording & Zero-Overhead Replay (torch-free _tkv_bound_adapter)
// ---------------------------------------------------------------------------

// Begin recording all libtkv kernel launches on the current thread into a BoundStep.
TKV_API tkv_status_t tkv_bound_begin_record(void);

// Stop recording and return an opaque tkv_bound_t handle owning the recorded launches.
TKV_API tkv_status_t tkv_bound_end_record(tkv_bound_t** out_bound);

TKV_API int32_t tkv_bound_num_launches(const tkv_bound_t* bound);

// Replay all recorded launches directly on `stream` with zero planning/allocation overhead.
TKV_API tkv_status_t tkv_bound_run(const tkv_bound_t* bound, tkv_stream_t stream);

TKV_API void tkv_bound_destroy(tkv_bound_t* bound);

// ---------------------------------------------------------------------------
// 9. Phase 2: QSA (Sparse Top-K & Selection) + MLA Planner & Native CUDA Glue
// ---------------------------------------------------------------------------

typedef enum tkv_mla_body {
    TKV_MLA_BODY_LATENT = 0,
    TKV_MLA_BODY_WIDE = 1,
    TKV_MLA_BODY_STREAMK = 2,
} tkv_mla_body_t;

typedef struct tkv_mla_plan_req {
    uint32_t struct_size;  // must be sizeof(tkv_mla_plan_req_t)
    int32_t batch_size;
    int32_t max_seq_len;
    int32_t num_heads;
    int32_t gqa_ratio;
    int32_t num_sms;
    int32_t wide_ready;
    int32_t streamk_ready;
    int32_t latent_mma;
} tkv_mla_plan_req_t;

typedef struct tkv_mla_plan {
    int32_t body;         // tkv_mla_body_t
    int32_t num_splits;
    int32_t tile_tokens;
} tkv_mla_plan_t;

TKV_API tkv_status_t tkv_qsa_mod_load(const char* sparse_topk_fatbin, tkv_qsa_mod_t** out_mod);
TKV_API void tkv_qsa_mod_destroy(tkv_qsa_mod_t* mod);

TKV_API tkv_status_t tkv_qsa_sparse_topk_ids(
    tkv_qsa_mod_t* mod,
    const float* scores,
    const uint8_t* valid_bool,  // optional
    const void* live,           // optional int32 or int64
    int64_t* out_ids,
    int32_t rows,
    int32_t entries,
    int64_t score_stride,
    int64_t valid_stride,
    int64_t out_stride,
    int32_t k,
    int64_t base,
    int32_t index_order,
    int32_t live_is_i64,
    tkv_stream_t stream);

TKV_API int32_t tkv_qsa_union_valve_allow(float tile_union_ratio, float limit);

TKV_API tkv_status_t tkv_plan_mla_decode(
    const tkv_mla_plan_req_t* req,
    tkv_mla_plan_t* out_plan);

TKV_API tkv_status_t tkv_mla_glue_load(const char* mla_glue_fatbin, tkv_mla_glue_mod_t** out_mod);
TKV_API void tkv_mla_glue_destroy(tkv_mla_glue_mod_t* mod);

TKV_API tkv_status_t tkv_mla_output_gate_bf16(
    tkv_mla_glue_mod_t* mod,
    const void* value,
    const void* logits,
    void* output,
    int32_t tokens,
    int32_t heads,
    int32_t width,
    int64_t v_token, int64_t v_head, int64_t v_lane,
    int64_t g_token, int64_t g_head, int64_t g_lane,
    int32_t head_wise,
    tkv_stream_t stream);

TKV_API tkv_status_t tkv_mla_prepare_query_bf16(
    tkv_mla_glue_mod_t* mod,
    const void* x,
    const void* pe,
    const float* scale,
    float* scaled,
    void* rotary,
    int32_t batch,
    int32_t heads,
    int32_t width,
    int32_t rope_width,
    int64_t xs0, int64_t xs1, int64_t xs2,
    int64_t ps0, int64_t ps1, int64_t ps2,
    int64_t ss,
    tkv_stream_t stream);

TKV_API tkv_status_t tkv_mla_rope_bf16(
    tkv_mla_glue_mod_t* mod,
    const void* q,
    const void* k,
    const void* pos,
    const float* cos_t,
    const float* sin_t,
    void* out_q,
    void* out_k,
    int32_t n,
    int32_t heads,
    int32_t width,
    int32_t rotary,
    int64_t table_rows,
    int64_t q_row, int64_t q_head,
    int64_t k_row,
    int64_t pos_row,
    int64_t cos_row, int64_t sin_row,
    int32_t interleaved,
    int32_t pos_is_i64,
    tkv_stream_t stream);

// ---------------------------------------------------------------------------
// 10. Phase 3: KDA (Kimi Delta Attention) Planner & Native CUDA Kernels
// ---------------------------------------------------------------------------

typedef enum tkv_kda_mode {
    TKV_KDA_MODE_DECODE_LOGITS = 0,
    TKV_KDA_MODE_LINEAR_CHAIN = 1,
    TKV_KDA_MODE_CHUNKED_PREFILL = 2,
} tkv_kda_mode_t;

typedef struct tkv_kda_plan_req {
    uint32_t struct_size;  // must be sizeof(tkv_kda_plan_req_t)
    int32_t batch_size;
    int32_t max_tokens_per_seq;
    int32_t key_dim;
    int32_t value_dim;
    int32_t is_speculative;
} tkv_kda_plan_req_t;

typedef struct tkv_kda_plan {
    int32_t mode;  // tkv_kda_mode_t
    int32_t token_tile;
    int32_t num_chunks;
    int32_t supports_fast_decode_logits;
} tkv_kda_plan_t;

TKV_API tkv_status_t tkv_plan_kda_step(const tkv_kda_plan_req_t* req, tkv_kda_plan_t* out_plan);
TKV_API tkv_status_t tkv_kda_mod_load(const char* kda_fatbin, tkv_kda_mod_t** out_mod);
TKV_API void tkv_kda_mod_destroy(tkv_kda_mod_t* mod);

TKV_API tkv_status_t tkv_kda_decode_logits_bf16(
    tkv_kda_mod_t* mod,
    const void* q, const void* k, const void* v, const void* g, const void* beta,
    const float* a_log, const float* dt_bias, float* state, const void* slots, void* out,
    int32_t batch, int32_t h, int32_t hv, int32_t dk, int32_t dv,
    int64_t q_row, int64_t k_row, int64_t v_row, int64_t g_row,
    int64_t beta_row, int64_t beta_head, int64_t slot_stride, int64_t state_row,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm, int32_t slots_is_i64,
    tkv_stream_t stream);

TKV_API tkv_status_t tkv_kda_linear_chain_bf16(
    tkv_kda_mod_t* mod,
    const void* q, const void* k, const void* v, const void* g, const void* beta,
    const float* a_log, const float* dt_bias, float* state, const void* slots, void* out,
    int32_t batch, int32_t t_steps, int32_t h, int32_t hv, int32_t dk, int32_t dv,
    int64_t q_seq, int64_t q_tok, int64_t k_seq, int64_t k_tok,
    int64_t v_seq, int64_t v_tok, int64_t g_seq, int64_t g_tok,
    int64_t b_seq, int64_t b_tok, int64_t slot_stride, int64_t state_row,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm,
    int32_t write_back_state, int32_t slots_is_i64, tkv_stream_t stream);

TKV_API tkv_status_t tkv_kda_causal_conv4_bf16(
    tkv_kda_mod_t* mod,
    const void* x, const void* w, const void* prior,
    const int32_t* cu_seqlens, const int32_t* slots, const uint8_t* has_initial, void* out,
    int32_t batch, int32_t total_tokens, int32_t channels,
    int64_t stride_x_t, int64_t stride_w_c, int64_t stride_prior_b, int64_t stride_prior_c,
    tkv_stream_t stream);

// Fused varlen KDA prefill with persistent indexed [slot, HV, DV, DK] FP32 state
// and optional boundary-state emission (0, 1, or 2 lanes).
// io_dtype: 0 = bf16, 1 = fp16. beta_dtype: 0 = fp32, 1 = bf16, 2 = fp16.
TKV_API tkv_status_t tkv_kda_varlen_prefill(
    tkv_kda_mod_t* mod,
    const void* q, const void* k, const void* v, const void* g, const void* beta,
    const float* a_log, const float* dt_bias, float* state,
    const void* slots, const void* cu_seqlens, void* out,
    const int32_t* emit_table, float* emit_out,
    int32_t batch, int32_t h, int32_t hv, int32_t dk, int32_t dv,
    int64_t state_row, int32_t emit_rows, int64_t emit_stride, int32_t emit_lanes,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm,
    int32_t io_dtype, int32_t beta_dtype, int32_t slots_is_i64, int32_t cu_is_i64,
    tkv_stream_t stream);

// ---------------------------------------------------------------------------
// 11. Prefill (BF16 & INT8) + Pure-C++ BoundLayer (zero libtorch/libpython)
// ---------------------------------------------------------------------------

typedef struct tkv_prefill_bf16_meta {
    int32_t abi;
    int32_t head_dim;
    int32_t kv_fmt;
    int32_t tile_m;
    int32_t tile_n;
    int32_t threads;
    int32_t smem;
    int32_t softcap;
    int32_t alibi;
    int32_t relbias;
    int32_t params_bytes;
    int32_t bw_k;
    int32_t bw_v;
    int32_t pair_k;
    int32_t pair_v;
} tkv_prefill_bf16_meta_t;

typedef struct tkv_prefill_bf16_args {
    uint32_t struct_size;        // must be sizeof(tkv_prefill_bf16_args_t)
    const void* q;
    const void* k;
    const void* v;
    const int32_t* block_table;  // nullptr for flat/unpaged
    const int32_t* cu_q;
    const int32_t* cu_k;
    void* out;
    float* lse;        // nullable
    float* o_accum;    // nullable
    float* lse_accum;  // nullable

    int64_t q_tok_bytes;
    int64_t q_head_bytes;
    int64_t k_page_bytes;
    int64_t k_tok_bytes;
    int64_t k_head_bytes;
    int64_t v_page_bytes;
    int64_t v_tok_bytes;
    int64_t v_head_bytes;
    int64_t out_tok_bytes;
    int64_t out_head_bytes;

    int32_t bt_row_stride;
    int32_t page_size;
    int32_t total_q;
    int32_t num_q_heads;
    int32_t num_kv_heads;
    int32_t num_seqs;
    int32_t num_splits;

    int32_t causal;
    int32_t window_left;
    int32_t window_right;
    float softmax_scale;
    float softcap;
    float k_scale;
    float v_scale;

    const float* sink;  // nullable
    int32_t sink_tok;
    const int32_t* ancestor_mask;  // nullable
    int32_t ancestor_m;
    int32_t ancestor_seq_stride;
    const float* alibi_slopes;  // nullable
    const float* rel_r;         // nullable
    const float* rel_p;         // nullable
    int32_t rel_e;

    int64_t key_first;
    int64_t key_count;

    // Optional stored codec (kv_fmt == 3)
    const void* k_norm;
    const void* v_norm;
    int64_t k_norm_page_bytes, k_norm_tok_bytes, k_norm_head_bytes;
    int64_t v_norm_page_bytes, v_norm_tok_bytes, v_norm_head_bytes;
    const uint32_t* k_lut;
    const uint32_t* v_lut;
    const uint32_t* k_tab_host;  // 8 host uint32_t words when width <= 4 && !pair
    const uint32_t* v_tab_host;
    const void* fresh_k;
    const void* fresh_v;
    int64_t fresh_tok_bytes, fresh_head_bytes;
    const int32_t* cached_len;
    const int32_t* fresh_off;
    void* keys_out;
    void* values_out;
    int64_t decode_rows;
} tkv_prefill_bf16_args_t;

TKV_API tkv_status_t tkv_prefill_bf16_mod_load(const char* fatbin_path, tkv_prefill_bf16_mod_t** out_mod);
TKV_API void tkv_prefill_bf16_mod_destroy(tkv_prefill_bf16_mod_t* mod);
TKV_API tkv_status_t tkv_prefill_bf16_get_meta(const tkv_prefill_bf16_mod_t* mod, tkv_prefill_bf16_meta_t* out_meta);
TKV_API tkv_status_t tkv_attn_prefill_bf16(
    tkv_prefill_bf16_mod_t* mod,
    const tkv_prefill_bf16_args_t* args,
    tkv_stream_t stream);

typedef struct tkv_prefill_int8_meta {
    int32_t abi;
    int32_t d, tm, tn, tnf, nthreads, smem_bytes;
    int32_t bwk, bwv, prmt_k, prmt_v, ent_k, ent_v, lut_elem_k, lut_elem_v;
    int32_t need_qscratch, need_vmax;
    int32_t ring, ring_idx, vmax_ring_idx, ring_map, predec;
    int32_t softcap, alibi, relbias, persist, sched, pair, seqgrid, fresh;
    int32_t rq_k, rq_v, sparse, codec_only, vfold;
} tkv_prefill_int8_meta_t;

typedef struct tkv_prefill_int8_args {
    uint32_t struct_size;        // must be sizeof(tkv_prefill_int8_args_t)
    const void* q;
    int8_t* q_i8;
    float* q_scale;
    const uint8_t* kv_cache;
    const int32_t* block_table;
    const int32_t* cu_q;
    const int32_t* cu_k;
    const uint8_t* k_lut;
    const uint8_t* v_lut;
    const uint32_t* k_tab;
    const uint32_t* v_tab;
    float* vmax;
    const void* fresh_k;
    const void* fresh_v;
    const int32_t* cached_len;
    const int32_t* fresh_off;
    void* out;
    float* lse;

    int32_t total_q;
    int32_t num_q_heads;
    int32_t num_kv_heads;
    int32_t num_seqs;
    int32_t page_size;
    int32_t bt_row_stride;
    int32_t table_pages;
    int32_t cache_pages;
    int64_t kv_row_stride;
    int64_t kv_page_stride;
    int32_t k_packed_off;
    int32_t v_packed_off;
    int32_t k_norm_off;
    int32_t v_norm_off;
    int32_t page_tail;
    int64_t q_tok_stride;
    int64_t out_tok_stride;
    int64_t kv_tok_stride;
    int32_t fresh_rows;
    int32_t fresh_s8;

    float k_unit;
    float v_unit;
    float softmax_scale;
    float softcap;
    int32_t causal;
    int32_t window_left;
    int32_t window_right;

    const float* sink;
    int32_t sink_tok;
    const int32_t* ancestor_mask;
    int32_t ancestor_m;
    int32_t ancestor_seq_stride;
    int32_t num_splits;
    int32_t pool_splits;
    float* o_accum;
    float* lse_accum;
    uint64_t* prof;
    int32_t* tile_counter;
    int64_t max_seqlen_k_bound;
    uint8_t* pd_scratch;
    int64_t pd_scratch_bytes;
    int64_t kv_lo;
    int64_t kv_hi;
    int64_t carry;
    int64_t phases;
    int64_t mb_part;

    const int8_t* ring_q;
    const float* ring_s;
    const int32_t* ring_tag;
    int32_t ring_w;
    int32_t ring_entries;
    int32_t* ring_idx;

    const float* alibi_slopes;
    const float* rel_r;
    const float* rel_p;
    int32_t rel_e;
    const float* norm_q;
    const float* norm_k;
    float norm_eps;
    const float* rope_cos;
    const float* rope_sin;
    int64_t rope_tok;
    int32_t rope_pair;

    const int32_t* sp_ids;
    int64_t sp_k;
    int64_t sp_stride;
    int64_t sp_bs;
} tkv_prefill_int8_args_t;

TKV_API tkv_status_t tkv_prefill_int8_mod_load(const char* fatbin_path, tkv_prefill_int8_mod_t** out_mod);
TKV_API void tkv_prefill_int8_mod_destroy(tkv_prefill_int8_mod_t* mod);
TKV_API tkv_status_t tkv_prefill_int8_get_meta(const tkv_prefill_int8_mod_t* mod, tkv_prefill_int8_meta_t* out_meta);
TKV_API tkv_status_t tkv_prefill_int8_ctas_per_sm(tkv_prefill_int8_mod_t* mod, int32_t device, int32_t* out_ctas);
TKV_API tkv_status_t tkv_attn_prefill_int8(
    tkv_prefill_int8_mod_t* mod,
    const tkv_prefill_int8_args_t* args,
    tkv_stream_t stream);

// Pure-C++ BoundLayer (ABI-compatible with TkvStep from _tkv_layer.h, zero torch/Python)
typedef struct tkv_step {
    uint64_t size;            // sizeof(tkv_step_t)
    const int64_t* q_lens;    // host: rows per sequence
    const int64_t* kv_lens;   // host: total KV keys per sequence
    int64_t seqs;
    int64_t verify_seqs;
    int64_t capturing;
} tkv_step_t;

TKV_API tkv_status_t tkv_layer_create(tkv_layer_t** out_layer);
TKV_API void tkv_layer_destroy(tkv_layer_t* layer);
TKV_API tkv_status_t tkv_layer_add_whole(
    tkv_layer_t* layer, int64_t seqs, int64_t rows, int64_t max_kv, tkv_bound_t* bound);
TKV_API tkv_status_t tkv_layer_set_store(tkv_layer_t* layer, tkv_bound_t* store_bound);
TKV_API tkv_status_t tkv_layer_set_prompts_bf16(
    tkv_layer_t* layer,
    tkv_prefill_bf16_mod_t* bf16_mod,
    int64_t below_kv,
    int64_t max_rows,
    int64_t max_seqs,
    const tkv_prefill_bf16_args_t* template_args,
    tkv_bound_t* before_bound,
    tkv_bound_t* after_bound);
TKV_API tkv_status_t tkv_layer_run(tkv_layer_t* layer, const tkv_step_t* step, tkv_stream_t stream);
TKV_API tkv_status_t tkv_layer_identity(tkv_layer_t* layer, const tkv_step_t* step, uint64_t* out_id);

#ifdef __cplusplus
}
#endif

#endif  // TKV_H
