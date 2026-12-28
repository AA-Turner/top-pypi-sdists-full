// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Zero-Python, zero-PyTorch C++17/CUDA adapter bridging llama.cpp (ggml-cuda)
// KV cache lifecycle and flash-attention directly to libtkv.so (tkv.h).
//
// Supported matrix:
//   - Head dims: D = 64, 128, 256
//   - GQA ratios: 1..8 (MHA, GQA, MQA)
//   - Dtypes: Q in {F32, F16, BF16}, K/V in {F16, BF16, F32}, dst in {F32, F16, BF16}
//   - Bitrates / Codecs: K4V4, K3V5, optional recent_s8 (sink + recent INT8 ring)
//   - Attention modifiers: causal mask, SWA mask & ring wrap-around, logit softcap
//     (Gemma-2/3/4), attention sinks
//   - KV lifecycle: prefill + decode compress-store, chunked prefill over compressed
//     pages, seq_rm, seq_cp, seq_keep, defrag, multi-slot batching (-np 4..16),
//     100% CUDA-graph-capturable hot path.
#ifndef TKV_LLAMACPP_ADAPTER_H
#define TKV_LLAMACPP_ADAPTER_H

#include "tkv.h"

#include <cuda_runtime_api.h>

#include <cstddef>
#include <cstdint>

namespace tkv_llamacpp {

enum class Dtype : int32_t {
    F32 = 0,
    F16 = 1,
    BF16 = 2,
};

struct Config {
    int32_t num_q_heads = 32;
    int32_t num_kv_heads = 8;
    int32_t head_dim = 128;
    int32_t k_bits = 4;
    int32_t v_bits = 4;
    int32_t page_size = 16;
    int32_t sliding_window = 0;
    int32_t device_id = 0;
    int64_t max_pages = 1024;
    // Optional recent_s8 ring: keeps first `sink_tokens` (multiple of page_size, e.g. 16)
    // and most recent `recent_s8_window` tokens (e.g. 64) in INT8 for high-fidelity
    // uncalibrated GGUF decode, merged with libtkv.so compressed middle pages via exact LSE.
    int32_t recent_s8_window = 0;
    int32_t recent_s8_sinks = 16;
    const char* compress_store_fatbin = nullptr;
    const char* decode_fatbin = nullptr;
    // Optional per-channel calibration scale_inv arrays on host (length num_kv_heads * head_dim)
    const float* k_scale_inv_host = nullptr;
    const float* v_scale_inv_host = nullptr;
    // Optional zero-copy external KV cache buffer (e.g., ggml_backend_buffer GPU ptr).
    // When non-null, libtkv wraps this buffer via tkv_cache_wrap instead of allocating.
    void* external_kv_buffer = nullptr;
    int64_t external_kv_bytes = 0;
};

struct MemoryStats {
    int64_t num_tokens = 0;
    int64_t fp16_kv_bytes = 0;
    int64_t tkv_kv_bytes = 0;
    int64_t tkv_packed_code_bytes = 0;
    int64_t recent_s8_bytes = 0;
    double compression_ratio = 0.0;
    double raw_code_compression_ratio = 0.0;
};

struct PagedBlockTable {
    const int32_t* page_indices = nullptr;   // device ptr, [total_pages]
    const int32_t* page_indptr = nullptr;    // device ptr, [batch + 1]
    const int32_t* last_page_len = nullptr;  // device ptr, [batch]
    int32_t batch_size = 0;
    int32_t max_seq_len = 0;
};

struct DecodeOptions {
    int32_t num_splits = 0;          // 0 = auto-plan via libtkv C++ planner
    int32_t sliding_window = 0;      // 0 = use config default
    float logit_softcap = 0.0f;      // >0 = Gemma-2/3/4 softcap * tanh(score / softcap)
    const float* attn_sink = nullptr;  // optional device ptr, fp32 [num_q_heads]
    float* lse_out = nullptr;        // optional device ptr, fp32 [batch, num_q_heads]
};

class Adapter {
public:
    Adapter() = default;
    ~Adapter();

    Adapter(const Adapter&) = delete;
    Adapter& operator=(const Adapter&) = delete;

    // Initialize libtkv context, compressed KV cache (owned or zero-copy wrapped),
    // and optional recent_s8 ring buffer.
    tkv_status_t init(const Config& cfg);
    void destroy();

    // Compress and store incoming K/V tokens [num_tokens, num_kv_heads, head_dim]
    // into the paged compressed cache at slot_mapping[0..num_tokens-1] on `stream`.
    tkv_status_t store_kv(
        const void* k_dev,
        const void* v_dev,
        Dtype kv_dtype,
        const int64_t* slot_mapping_dev,
        int32_t num_tokens,
        cudaStream_t stream = nullptr);

    // Compress and store K/V in ggml_flash_attn_ext layout:
    //   ggml ne = {head_dim, seq_len, num_kv_heads, batch} (row-major [B, H_kv, L, D])
    tkv_status_t store_kv_bhnd(
        const void* k_dev,
        const void* v_dev,
        Dtype kv_dtype,
        const int64_t* slot_mapping_dev,
        int32_t batch_size,
        int32_t seq_len,
        cudaStream_t stream = nullptr);

    // KV lifecycle ops (raw compressed record manipulation, zero re-quantization):
    // Copy compressed records from src_slots[i] -> dst_slots[i] (seq_cp / move).
    tkv_status_t copy_slots(
        const int64_t* src_slots_dev,
        const int64_t* dst_slots_dev,
        int32_t num_slots,
        cudaStream_t stream = nullptr);

    // Overlap-safe compaction from src_slots[i] -> dst_slots[i] (llama_kv_cache defrag).
    tkv_status_t defrag_slots(
        const int64_t* src_slots_dev,
        const int64_t* dst_slots_dev,
        int32_t num_slots,
        cudaStream_t stream = nullptr);

    // Zero compressed records and invalidate matching recent_s8 ring entries (seq_rm / seq_keep).
    tkv_status_t invalidate_slots(
        const int64_t* slots_dev,
        int32_t num_slots,
        cudaStream_t stream = nullptr);

    // Dequantize compressed KV slots [num_slots] back to [num_slots, num_kv_heads, head_dim]
    // (FP16 / BF16 / FP32) for inspection or dequant-gather prefill.
    tkv_status_t dequantize_slots(
        const int64_t* slots_dev,
        int32_t num_slots,
        void* k_out_dev,
        void* v_out_dev,
        Dtype out_dtype,
        cudaStream_t stream = nullptr);

    // Full ggml-cuda decode bridge:
    //   - Supports D=64, 128, 256; GQA 1..8; K4V4 & K3V5; SWA; attn_sink; logit_softcap; recent_s8.
    //   - Executes asynchronously on `stream` with zero host syncs.
    tkv_status_t decode(
        const void* q_dev,
        Dtype q_dtype,
        void* out_dev,
        Dtype out_dtype,
        const PagedBlockTable& table,
        float scale,
        cudaStream_t stream = nullptr,
        int32_t num_splits = 0);

    tkv_status_t decode_ex(
        const void* q_dev,
        Dtype q_dtype,
        void* out_dev,
        Dtype out_dtype,
        const PagedBlockTable& table,
        float scale,
        const DecodeOptions& opts,
        cudaStream_t stream = nullptr);

    // Direct decode for pre-rotated, pre-scaled BF16 Q (measures raw libtkv path).
    tkv_status_t decode_prerotated_bf16(
        const void* q_rot_bf16_dev,
        void* out_rot_bf16_dev,
        const PagedBlockTable& table,
        cudaStream_t stream = nullptr,
        int32_t num_splits = 0);

    // Chunked prefill (n_q >= 1) directly over compressed pages in this cache.
    // Q: [n_q, num_q_heads, head_dim], out: [n_q, num_q_heads, head_dim].
    // Token q_idx attends causally to [0 .. cached_len + q_idx] (or SWA window if sw > 0)
    // indexed through `page_indices[0..num_pages-1]`.
    tkv_status_t prefill_chunked(
        const void* q_dev,
        Dtype q_dtype,
        void* out_dev,
        Dtype out_dtype,
        const int32_t* page_indices_dev,
        int32_t total_kv_len,
        int32_t cached_len,
        int32_t n_q,
        float scale,
        const DecodeOptions& opts,
        cudaStream_t stream = nullptr);

    // Compute exact KV cache memory usage vs FP16 baseline for `num_tokens`.
    MemoryStats memory_stats(int64_t num_tokens) const;

    const tkv_layout_t& layout() const { return layout_; }
    tkv_context_t* context() const { return ctx_; }
    tkv_cache_t* cache() const { return cache_; }
    int32_t page_size() const { return cfg_.page_size; }
    bool is_initialized() const { return ctx_ != nullptr && cache_ != nullptr; }

private:
    tkv_status_t ensure_scratch(size_t need_kv_elems, size_t need_q_elems);
    tkv_status_t init_codebook_copies();

    Config cfg_{};
    tkv_layout_t layout_{};
    tkv_context_t* ctx_ = nullptr;
    tkv_cache_t* cache_ = nullptr;

    // Device copies of centroids for adapter-side softcap / chunked-prefill / dequant kernels
    float* d_k_centroids_ = nullptr;
    float* d_v_centroids_ = nullptr;

    // Optional recent_s8 INT8 ring buffer (sink + recent tokens)
    int8_t* d_ring_k_ = nullptr;
    int8_t* d_ring_v_ = nullptr;
    float* d_ring_ks_ = nullptr;
    float* d_ring_vs_ = nullptr;
    int64_t* d_ring_slot_ = nullptr;
    int32_t ring_cap_ = 0;

    // Reusable device scratch buffers (zero cudaMalloc on hot path after warmup)
    void* d_k_bf16_ = nullptr;
    void* d_v_bf16_ = nullptr;
    size_t kv_scratch_elems_ = 0;

    void* d_q_rot_bf16_ = nullptr;
    void* d_out_rot_bf16_ = nullptr;
    float* d_lse_mid_ = nullptr;
    size_t q_scratch_elems_ = 0;

    uint8_t* d_defrag_tmp_ = nullptr;
    size_t defrag_tmp_bytes_ = 0;

    int32_t* d_mid_pidx_ = nullptr;
    int32_t* d_mid_pind_ = nullptr;
    int32_t* d_mid_lpl_ = nullptr;
    int32_t cap_mid_pages_ = 0;
    int32_t cap_mid_batch_ = 0;
};

// ---------------------------------------------------------------------------
// Multi-layer ggml-cuda hook API (zero llama.cpp header dependency)
// ---------------------------------------------------------------------------

void ggml_hook_on_set_rows(
    int32_t device_id,
    const void* dst_buf,
    int64_t dst_ne0,
    int64_t dst_ne1,
    const void* src0_data,
    Dtype src0_dtype,
    int64_t n_tokens,
    size_t src0_nb1,
    const void* slot_ptr,
    bool slot_is_i64,
    cudaStream_t stream);

// Overload preserving backwards compatibility with earlier patch + extended signature
// with mask_s1_elems (stride between query rows in mask) and attn_sink pointer.
bool ggml_hook_try_flash_attn_decode(
    int32_t device_id,
    const void* q_data,
    Dtype q_dtype,
    const void* k_data,
    Dtype k_dtype,
    const void* v_data,
    Dtype v_dtype,
    const void* mask_f16_data,  // nullable; FP16 [n_kv, n_q, 1, B]
    int64_t mask_s1_elems,      // stride between n_q rows in mask (in halfs)
    int64_t mask_s3_elems,      // stride between batch elements in mask (in halfs)
    void* dst_data,
    Dtype dst_dtype,
    int32_t head_dim,
    int32_t n_q,
    int32_t num_q_heads,
    int32_t num_kv_heads,
    int32_t n_kv,
    int32_t batch_size,
    float scale,
    float max_bias,
    float logit_softcap,
    const float* sinks_f32,     // nullable; FP32 [num_q_heads]
    cudaStream_t stream);

// Legacy 22-arg wrapper (forwards to the extended hook above)
bool ggml_hook_try_flash_attn_decode(
    int32_t device_id,
    const void* q_data,
    Dtype q_dtype,
    const void* k_data,
    Dtype k_dtype,
    const void* v_data,
    Dtype v_dtype,
    const void* mask_f16_data,
    int64_t mask_s3_elems,
    void* dst_data,
    Dtype dst_dtype,
    int32_t head_dim,
    int32_t n_q,
    int32_t num_q_heads,
    int32_t num_kv_heads,
    int32_t n_kv,
    int32_t batch_size,
    float scale,
    float max_bias,
    float logit_softcap,
    bool has_sinks,
    cudaStream_t stream);

}  // namespace tkv_llamacpp

#endif  // TKV_LLAMACPP_ADAPTER_H
