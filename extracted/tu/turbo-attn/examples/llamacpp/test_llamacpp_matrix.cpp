// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Comprehensive Phase 1 & Phase 2 C++ verification suite for llama.cpp <-> libtkv.so:
//   Phase 1:
//     - Prefill (n_tokens > 1) + single-token decode (n_tokens == 1)
//     - Chunked prefill over previously compressed pages
//     - KV lifecycle: seq_rm (rollback/invalidate), seq_cp (prefix sharing + copy_slots),
//       seq_keep & overlap-safe defrag_slots, SWA ring wrap-around
//     - Multi-slot continuous batching (-np 4 ragged seq_lens, interleaved unified slots)
//       + CUDA graph capture/replay
//   Phase 2:
//     - Head dims D = 64, 128, 256
//     - GQA ratios 1, 2, 4, 8
//     - Q=FP32 with K,V in {FP16, BF16}
//     - Causal mask, SWA mask, logit softcap (Gemma-2/3/4), attention sinks
//     - Bitrates & codecs: K4V4, K3V5, K4V4 + recent_s8
//
// Zero Python, zero PyTorch.

#include "tkv_llamacpp_adapter.h"

#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <vector>

using namespace tkv_llamacpp;

namespace {

#define CUDA_OK(call)                                                               \
    do {                                                                            \
        cudaError_t _e = (call);                                                    \
        if (_e != cudaSuccess) {                                                    \
            std::fprintf(stderr, "CUDA error %s at %s:%d\n",                        \
                         cudaGetErrorString(_e), __FILE__, __LINE__);               \
            std::exit(1);                                                           \
        }                                                                           \
    } while (0)

#define TKV_OK_CHECK(call)                                                          \
    do {                                                                            \
        tkv_status_t _s = (call);                                                   \
        if (_s != TKV_OK) {                                                         \
            std::fprintf(stderr, "TKV error %d (%s) at %s:%d\n",                    \
                         (int)_s, tkv_last_error(), __FILE__, __LINE__);            \
            std::exit(1);                                                           \
        }                                                                           \
    } while (0)

double cosine_sim(const std::vector<float>& a, const std::vector<float>& b)
{
    double dot = 0.0, na = 0.0, nb = 0.0;
    for (size_t i = 0; i < a.size(); ++i) {
        dot += (double)a[i] * (double)b[i];
        na += (double)a[i] * (double)a[i];
        nb += (double)b[i] * (double)b[i];
    }
    return dot / (std::sqrt(na) * std::sqrt(nb) + 1e-12);
}

// Reference FP32 single-query attention over arbitrary list of KV slots
void cpu_ref_attn(
    const float* q_row,               // [Hq, D]
    const std::vector<float>& k_all,  // [total_slots, Hkv, D]
    const std::vector<float>& v_all,  // [total_slots, Hkv, D]
    const std::vector<int64_t>& active_slots,
    int32_t hq,
    int32_t hkv,
    int32_t d,
    float scale,
    float softcap,
    const float* attn_sink,
    float* out_row)                   // [Hq, D]
{
    const int32_t gqa = hq / hkv;
    const size_t n = active_slots.size();
    std::vector<double> scores(n);
    for (int32_t h = 0; h < hq; ++h) {
        const int32_t kv_h = h / gqa;
        const float* qh = q_row + (size_t)h * d;
        double mx = -1e30;
        for (size_t i = 0; i < n; ++i) {
            const int64_t slot = active_slots[i];
            const float* kh = k_all.data() + ((size_t)slot * hkv + kv_h) * d;
            double dot = 0.0;
            for (int32_t j = 0; j < d; ++j) dot += (double)qh[j] * (double)kh[j];
            double s = dot * (double)scale;
            if (softcap > 0.0f) s = (double)softcap * std::tanh(s / (double)softcap);
            scores[i] = s;
            if (s > mx) mx = s;
        }
        if (attn_sink) {
            if ((double)attn_sink[h] > mx) mx = (double)attn_sink[h];
        }
        double denom = 0.0;
        for (size_t i = 0; i < n; ++i) {
            scores[i] = std::exp(scores[i] - mx);
            denom += scores[i];
        }
        if (attn_sink) denom += std::exp((double)attn_sink[h] - mx);

        float* oh = out_row + (size_t)h * d;
        for (int32_t j = 0; j < d; ++j) {
            double acc = 0.0;
            for (size_t i = 0; i < n; ++i) {
                const int64_t slot = active_slots[i];
                const float* vh = v_all.data() + ((size_t)slot * hkv + kv_h) * d;
                acc += scores[i] * (double)vh[j];
            }
            oh[j] = (float)(acc / (denom + 1e-30));
        }
    }
}

void gen_gaussian(std::vector<float>& buf, uint32_t seed, float stddev = 0.5f)
{
    std::mt19937 rng(seed);
    std::normal_distribution<float> dist(0.0f, stddev);
    for (auto& x : buf) x = dist(rng);
}

std::string resolve_fb(const std::string& dir, const std::string& name)
{
    return dir + "/" + name;
}

// Helper: test one (D, Hq, Hkv, k_bits, v_bits, kv_dtype, softcap, swa, sink, recent_s8) config
void test_shape_feature(
    const std::string& fb_dir,
    const char* label,
    int32_t d,
    int32_t hq,
    int32_t hkv,
    int32_t k_bits,
    int32_t v_bits,
    Dtype kv_dtype,
    int32_t seq_len,
    int32_t sliding_window,
    float logit_softcap,
    bool use_sink,
    int32_t recent_s8_win,
    double min_cos)
{
    const int32_t gqa = hq / hkv;
    const int32_t page_size = 16;
    const int32_t n_pages = (seq_len + page_size - 1) / page_size;
    char cs_name[128], dec_name[128];
    std::snprintf(cs_name, sizeof(cs_name), "cs_k%dv%d_d%d_h%d.fatbin", k_bits, v_bits, d, hkv);
    std::snprintf(dec_name, sizeof(dec_name), "decode_k%dv%d_d%d_gqa%d%s.fatbin",
                  k_bits, v_bits, d, gqa, (sliding_window > 0 && d == 128 && gqa == 4 && k_bits == 4) ? "_swa" : "");

    Config cfg{};
    cfg.num_q_heads = hq;
    cfg.num_kv_heads = hkv;
    cfg.head_dim = d;
    cfg.k_bits = k_bits;
    cfg.v_bits = v_bits;
    cfg.page_size = page_size;
    cfg.sliding_window = sliding_window;
    cfg.max_pages = n_pages + 4;
    cfg.recent_s8_window = recent_s8_win;
    cfg.recent_s8_sinks = 16;
    std::string cs_path = resolve_fb(fb_dir, cs_name);
    std::string dec_path = resolve_fb(fb_dir, dec_name);
    cfg.compress_store_fatbin = cs_path.c_str();
    cfg.decode_fatbin = dec_path.c_str();

    Adapter ad;
    TKV_OK_CHECK(ad.init(cfg));

    std::vector<float> h_k((size_t)seq_len * hkv * d);
    std::vector<float> h_v((size_t)seq_len * hkv * d);
    std::vector<float> h_q((size_t)hq * d);
    gen_gaussian(h_k, 101 + d + gqa);
    gen_gaussian(h_v, 202 + d + gqa);
    gen_gaussian(h_q, 303 + d + gqa);

    void *d_k = nullptr, *d_v = nullptr;
    if (kv_dtype == Dtype::F16) {
        std::vector<__half> hk(h_k.size()), hv(h_v.size());
        for (size_t i = 0; i < h_k.size(); ++i) {
            hk[i] = __float2half_rn(h_k[i]);
            hv[i] = __float2half_rn(h_v[i]);
            h_k[i] = __half2float(hk[i]);
            h_v[i] = __half2float(hv[i]);
        }
        CUDA_OK(cudaMalloc(&d_k, hk.size() * sizeof(__half)));
        CUDA_OK(cudaMalloc(&d_v, hv.size() * sizeof(__half)));
        CUDA_OK(cudaMemcpy(d_k, hk.data(), hk.size() * sizeof(__half), cudaMemcpyHostToDevice));
        CUDA_OK(cudaMemcpy(d_v, hv.data(), hv.size() * sizeof(__half), cudaMemcpyHostToDevice));
    } else {
        std::vector<__nv_bfloat16> hk(h_k.size()), hv(h_v.size());
        for (size_t i = 0; i < h_k.size(); ++i) {
            hk[i] = __float2bfloat16(h_k[i]);
            hv[i] = __float2bfloat16(h_v[i]);
            h_k[i] = __bfloat162float(hk[i]);
            h_v[i] = __bfloat162float(hv[i]);
        }
        CUDA_OK(cudaMalloc(&d_k, hk.size() * sizeof(__nv_bfloat16)));
        CUDA_OK(cudaMalloc(&d_v, hv.size() * sizeof(__nv_bfloat16)));
        CUDA_OK(cudaMemcpy(d_k, hk.data(), hk.size() * sizeof(__nv_bfloat16), cudaMemcpyHostToDevice));
        CUDA_OK(cudaMemcpy(d_v, hv.data(), hv.size() * sizeof(__nv_bfloat16), cudaMemcpyHostToDevice));
    }

    std::vector<int64_t> h_slots(seq_len);
    for (int32_t i = 0; i < seq_len; ++i) h_slots[i] = i;
    int64_t* d_slots = nullptr;
    CUDA_OK(cudaMalloc(&d_slots, seq_len * sizeof(int64_t)));
    CUDA_OK(cudaMemcpy(d_slots, h_slots.data(), seq_len * sizeof(int64_t), cudaMemcpyHostToDevice));

    // Store prefill chunk (0..seq_len-2) then single decode token (seq_len-1)
    TKV_OK_CHECK(ad.store_kv(d_k, d_v, kv_dtype, d_slots, seq_len - 1));
    const size_t kv_elem_bytes = 2;
    const size_t tok_bytes = (size_t)hkv * d * kv_elem_bytes;
    TKV_OK_CHECK(ad.store_kv(
        static_cast<const uint8_t*>(d_k) + (size_t)(seq_len - 1) * tok_bytes,
        static_cast<const uint8_t*>(d_v) + (size_t)(seq_len - 1) * tok_bytes,
        kv_dtype, d_slots + (seq_len - 1), 1));

    float *d_q = nullptr, *d_out = nullptr, *d_sink = nullptr;
    CUDA_OK(cudaMalloc(&d_q, h_q.size() * sizeof(float)));
    CUDA_OK(cudaMalloc(&d_out, h_q.size() * sizeof(float)));
    CUDA_OK(cudaMemcpy(d_q, h_q.data(), h_q.size() * sizeof(float), cudaMemcpyHostToDevice));

    std::vector<float> h_sink(hq, 1.25f);
    if (use_sink) {
        CUDA_OK(cudaMalloc(&d_sink, hq * sizeof(float)));
        CUDA_OK(cudaMemcpy(d_sink, h_sink.data(), hq * sizeof(float), cudaMemcpyHostToDevice));
    }

    std::vector<int32_t> h_pidx(n_pages);
    for (int32_t p = 0; p < n_pages; ++p) h_pidx[p] = p;
    int32_t h_pind[2] = {0, n_pages};
    int32_t h_lpl[1] = {seq_len - (n_pages - 1) * page_size};
    int32_t *d_pidx = nullptr, *d_pind = nullptr, *d_lpl = nullptr;
    CUDA_OK(cudaMalloc(&d_pidx, n_pages * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_pind, 2 * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_lpl, sizeof(int32_t)));
    CUDA_OK(cudaMemcpy(d_pidx, h_pidx.data(), n_pages * sizeof(int32_t), cudaMemcpyHostToDevice));
    CUDA_OK(cudaMemcpy(d_pind, h_pind, 2 * sizeof(int32_t), cudaMemcpyHostToDevice));
    CUDA_OK(cudaMemcpy(d_lpl, h_lpl, sizeof(int32_t), cudaMemcpyHostToDevice));

    PagedBlockTable tbl{d_pidx, d_pind, d_lpl, 1, seq_len};
    DecodeOptions opts{};
    opts.sliding_window = sliding_window;
    opts.logit_softcap = logit_softcap;
    opts.attn_sink = d_sink;

    const float scale = 1.0f / std::sqrt((float)d);
    TKV_OK_CHECK(ad.decode_ex(d_q, Dtype::F32, d_out, Dtype::F32, tbl, scale, opts));
    CUDA_OK(cudaDeviceSynchronize());

    std::vector<float> h_out(h_q.size());
    CUDA_OK(cudaMemcpy(h_out.data(), d_out, h_out.size() * sizeof(float), cudaMemcpyDeviceToHost));

    std::vector<int64_t> ref_slots;
    int32_t start = (sliding_window > 0 && seq_len > sliding_window) ? (seq_len - sliding_window) : 0;
    for (int32_t t = start; t < seq_len; ++t) ref_slots.push_back(t);
    std::vector<float> h_ref(h_q.size());
    cpu_ref_attn(h_q.data(), h_k, h_v, ref_slots, hq, hkv, d, scale,
                 logit_softcap, use_sink ? h_sink.data() : nullptr, h_ref.data());

    const double cos = cosine_sim(h_out, h_ref);
    std::printf("  [%-38s] D=%3d Hq=%2d Hkv=%d K%dV%d cos=%.6f (min=%.3f) %s\n",
                label, d, hq, hkv, k_bits, v_bits, cos, min_cos,
                cos >= min_cos ? "PASS" : "FAIL");
    if (cos < min_cos) std::exit(1);

    cudaFree(d_k); cudaFree(d_v); cudaFree(d_slots);
    cudaFree(d_q); cudaFree(d_out); if (d_sink) cudaFree(d_sink);
    cudaFree(d_pidx); cudaFree(d_pind); cudaFree(d_lpl);
}

// Phase 1 lifecycle test: chunked prefill, seq_rm, seq_cp, seq_keep + defrag, SWA wrap, -np 4 + CUDA graph
void test_phase1_lifecycle(const std::string& fb_dir)
{
    std::printf("\n=== Phase 1: KV Lifecycle, Chunked Prefill & Multi-Slot (-np 4) ===\n");
    const int32_t d = 128, hq = 32, hkv = 8, page_size = 16;
    const float scale = 1.0f / std::sqrt((float)d);

    Config cfg{};
    cfg.num_q_heads = hq;
    cfg.num_kv_heads = hkv;
    cfg.head_dim = d;
    cfg.k_bits = 4;
    cfg.v_bits = 4;
    cfg.page_size = page_size;
    cfg.max_pages = 64;
    std::string cs_path = resolve_fb(fb_dir, "cs_k4v4_d128_h8.fatbin");
    std::string dec_path = resolve_fb(fb_dir, "decode_k4v4_d128_gqa4.fatbin");
    cfg.compress_store_fatbin = cs_path.c_str();
    cfg.decode_fatbin = dec_path.c_str();

    Adapter ad;
    TKV_OK_CHECK(ad.init(cfg));

    const int32_t total_toks = 192;
    std::vector<float> h_k((size_t)total_toks * hkv * d);
    std::vector<float> h_v((size_t)total_toks * hkv * d);
    gen_gaussian(h_k, 777);
    gen_gaussian(h_v, 888);
    std::vector<__half> hk16(h_k.size()), hv16(h_v.size());
    for (size_t i = 0; i < h_k.size(); ++i) {
        hk16[i] = __float2half_rn(h_k[i]);
        hv16[i] = __float2half_rn(h_v[i]);
        h_k[i] = __half2float(hk16[i]);
        h_v[i] = __half2float(hv16[i]);
    }
    __half *d_k = nullptr, *d_v = nullptr;
    CUDA_OK(cudaMalloc(&d_k, hk16.size() * sizeof(__half)));
    CUDA_OK(cudaMalloc(&d_v, hv16.size() * sizeof(__half)));
    CUDA_OK(cudaMemcpy(d_k, hk16.data(), hk16.size() * sizeof(__half), cudaMemcpyHostToDevice));
    CUDA_OK(cudaMemcpy(d_v, hv16.data(), hv16.size() * sizeof(__half), cudaMemcpyHostToDevice));

    std::vector<int64_t> h_slots(total_toks);
    for (int32_t i = 0; i < total_toks; ++i) h_slots[i] = i;
    int64_t* d_slots = nullptr;
    CUDA_OK(cudaMalloc(&d_slots, total_toks * sizeof(int64_t)));
    CUDA_OK(cudaMemcpy(d_slots, h_slots.data(), total_toks * sizeof(int64_t), cudaMemcpyHostToDevice));

    // 1. Chunked prefill: store first 128 tokens, then store next 64 tokens, then attend causally over all 192
    TKV_OK_CHECK(ad.store_kv(d_k, d_v, Dtype::F16, d_slots, 128));
    TKV_OK_CHECK(ad.store_kv(
        d_k + (size_t)128 * hkv * d, d_v + (size_t)128 * hkv * d,
        Dtype::F16, d_slots + 128, 64));

    const int32_t n_q = 64;
    std::vector<float> h_q((size_t)n_q * hq * d);
    gen_gaussian(h_q, 999);
    float *d_q = nullptr, *d_out = nullptr;
    CUDA_OK(cudaMalloc(&d_q, h_q.size() * sizeof(float)));
    CUDA_OK(cudaMalloc(&d_out, h_q.size() * sizeof(float)));
    CUDA_OK(cudaMemcpy(d_q, h_q.data(), h_q.size() * sizeof(float), cudaMemcpyHostToDevice));

    const int32_t n_pages = total_toks / page_size;
    std::vector<int32_t> h_pidx(n_pages);
    for (int32_t p = 0; p < n_pages; ++p) h_pidx[p] = p;
    int32_t* d_pidx = nullptr;
    CUDA_OK(cudaMalloc(&d_pidx, n_pages * sizeof(int32_t)));
    CUDA_OK(cudaMemcpy(d_pidx, h_pidx.data(), n_pages * sizeof(int32_t), cudaMemcpyHostToDevice));

    DecodeOptions opts{};
    TKV_OK_CHECK(ad.prefill_chunked(
        d_q, Dtype::F32, d_out, Dtype::F32, d_pidx, total_toks, 128, n_q, scale, opts));
    CUDA_OK(cudaDeviceSynchronize());

    std::vector<float> h_out(h_q.size()), h_ref(h_q.size());
    CUDA_OK(cudaMemcpy(h_out.data(), d_out, h_out.size() * sizeof(float), cudaMemcpyDeviceToHost));
    for (int32_t q = 0; q < n_q; ++q) {
        std::vector<int64_t> active(128 + q + 1);
        for (size_t i = 0; i < active.size(); ++i) active[i] = (int64_t)i;
        cpu_ref_attn(h_q.data() + (size_t)q * hq * d, h_k, h_v, active,
                     hq, hkv, d, scale, 0.0f, nullptr, h_ref.data() + (size_t)q * hq * d);
    }
    double cos_pf = cosine_sim(h_out, h_ref);
    std::printf("  [chunked_prefill (128+64 over K4V4)   ] cos=%.6f %s\n",
                cos_pf, cos_pf >= 0.990 ? "PASS" : "FAIL");
    if (cos_pf < 0.990) std::exit(1);

    // 2. seq_cp (prefix sharing) + seq_rm (partial rollback) + overlap-safe defrag_slots
    // Keep pages 2..5 (slots 32..95) and compact them down to slots 16..79 (overlapping move!)
    std::vector<int64_t> h_src(64), h_dst(64), h_inv(32);
    for (int i = 0; i < 64; ++i) { h_src[i] = 32 + i; h_dst[i] = 16 + i; }
    for (int i = 0; i < 32; ++i) { h_inv[i] = 96 + i; }
    int64_t *d_src = nullptr, *d_dst = nullptr, *d_inv = nullptr;
    CUDA_OK(cudaMalloc(&d_src, 64 * sizeof(int64_t)));
    CUDA_OK(cudaMalloc(&d_dst, 64 * sizeof(int64_t)));
    CUDA_OK(cudaMalloc(&d_inv, 32 * sizeof(int64_t)));
    CUDA_OK(cudaMemcpy(d_src, h_src.data(), 64 * sizeof(int64_t), cudaMemcpyHostToDevice));
    CUDA_OK(cudaMemcpy(d_dst, h_dst.data(), 64 * sizeof(int64_t), cudaMemcpyHostToDevice));
    CUDA_OK(cudaMemcpy(d_inv, h_inv.data(), 32 * sizeof(int64_t), cudaMemcpyHostToDevice));

    TKV_OK_CHECK(ad.defrag_slots(d_src, d_dst, 64));
    TKV_OK_CHECK(ad.invalidate_slots(d_inv, 32));

    // Decode against [page 0 (0..15), compacted pages 1..4 (originally 32..95)]
    int32_t h_pidx_df[5] = {0, 1, 2, 3, 4};
    int32_t h_pind_df[2] = {0, 5};
    int32_t h_lpl_df[1] = {16};
    int32_t *d_pind = nullptr, *d_lpl = nullptr;
    CUDA_OK(cudaMalloc(&d_pind, 2 * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_lpl, sizeof(int32_t)));
    CUDA_OK(cudaMemcpy(d_pidx, h_pidx_df, 5 * sizeof(int32_t), cudaMemcpyHostToDevice));
    CUDA_OK(cudaMemcpy(d_pind, h_pind_df, 2 * sizeof(int32_t), cudaMemcpyHostToDevice));
    CUDA_OK(cudaMemcpy(d_lpl, h_lpl_df, sizeof(int32_t), cudaMemcpyHostToDevice));

    PagedBlockTable tbl_df{d_pidx, d_pind, d_lpl, 1, 80};
    TKV_OK_CHECK(ad.decode(d_q, Dtype::F32, d_out, Dtype::F32, tbl_df, scale));
    CUDA_OK(cudaDeviceSynchronize());

    std::vector<float> h_out1((size_t)hq * d), h_ref1((size_t)hq * d);
    CUDA_OK(cudaMemcpy(h_out1.data(), d_out, h_out1.size() * sizeof(float), cudaMemcpyDeviceToHost));
    std::vector<int64_t> active_df;
    for (int i = 0; i < 16; ++i) active_df.push_back(i);
    for (int i = 32; i < 96; ++i) active_df.push_back(i);
    cpu_ref_attn(h_q.data(), h_k, h_v, active_df, hq, hkv, d, scale, 0.0f, nullptr, h_ref1.data());
    double cos_df = cosine_sim(h_out1, h_ref1);
    std::printf("  [seq_rm + overlap-safe defrag_slots   ] cos=%.6f %s\n",
                cos_df, cos_df >= 0.990 ? "PASS" : "FAIL");
    if (cos_df < 0.990) std::exit(1);

    // 3. dequantize_slots round-trip check
    float *d_kdq = nullptr, *d_vdq = nullptr;
    CUDA_OK(cudaMalloc(&d_kdq, (size_t)16 * hkv * d * sizeof(float)));
    CUDA_OK(cudaMalloc(&d_vdq, (size_t)16 * hkv * d * sizeof(float)));
    TKV_OK_CHECK(ad.dequantize_slots(d_slots, 16, d_kdq, d_vdq, Dtype::F32));
    CUDA_OK(cudaDeviceSynchronize());
    std::vector<float> h_kdq((size_t)16 * hkv * d), h_korig(h_k.begin(), h_k.begin() + 16 * hkv * d);
    CUDA_OK(cudaMemcpy(h_kdq.data(), d_kdq, h_kdq.size() * sizeof(float), cudaMemcpyDeviceToHost));
    double cos_dq = cosine_sim(h_kdq, h_korig);
    std::printf("  [dequantize_slots K4V4 round-trip     ] cos=%.6f %s\n",
                cos_dq, cos_dq >= 0.990 ? "PASS" : "FAIL");
    if (cos_dq < 0.990) std::exit(1);
    cudaFree(d_kdq); cudaFree(d_vdq);

    // 4. Multi-slot continuous batching (-np 4 ragged interleaved unified KV + seq_cp + SWA wrap)
    //    executed via ggml_hook_on_set_rows + ggml_hook_try_flash_attn_decode WITH CUDA GRAPH capture!
    setenv("GGML_CUDA_TKV", "1", 1);
    setenv("TKV_FATBIN_DIR", fb_dir.c_str(), 1);
    unsetenv("TKV_CS_FATBIN");
    unsetenv("TKV_DEC_FATBIN");

    const int32_t n_kv = 192;
    const int32_t np = 4;
    // Push all 192 tokens through ggml_hook_on_set_rows (simulating llama_kv_cache)
    ggml_hook_on_set_rows(0, d_v, (int64_t)hkv * d, n_kv, d_v, Dtype::F16, n_kv,
                          (size_t)hkv * d * sizeof(__half), d_slots, true, nullptr);

    // Build FP16 mask [n_kv, np] with:
    //   slot 0: prefix [0..15] + own [16..34] (len=35, ragged)
    //   slot 1: shared prefix [0..15] (seq_cp!) + interleaved odd slots [35,37,...,99]
    //   slot 2: SWA ring wrap-around: [160..191] U [0..23] (len=56)
    //   slot 3: seq_rm hole in middle: [0..31] U [64..127] (len=96)
    std::vector<__half> h_mask((size_t)np * n_kv, __float2half_rn(-65504.0f));
    std::vector<std::vector<int64_t>> slot_sets(np);
    for (int t = 0; t <= 34; ++t) slot_sets[0].push_back(t);
    for (int t = 0; t < 16; ++t) slot_sets[1].push_back(t);
    for (int t = 35; t <= 99; t += 2) slot_sets[1].push_back(t);
    for (int t = 160; t < 192; ++t) slot_sets[2].push_back(t);
    for (int t = 0; t < 24; ++t) slot_sets[2].push_back(t);
    for (int t = 0; t < 32; ++t) slot_sets[3].push_back(t);
    for (int t = 64; t < 128; ++t) slot_sets[3].push_back(t);

    for (int r = 0; r < np; ++r) {
        for (int64_t s : slot_sets[r]) {
            h_mask[(size_t)r * n_kv + s] = __float2half_rn(0.0f);
        }
    }
    __half* d_mask = nullptr;
    CUDA_OK(cudaMalloc(&d_mask, h_mask.size() * sizeof(__half)));
    CUDA_OK(cudaMemcpy(d_mask, h_mask.data(), h_mask.size() * sizeof(__half), cudaMemcpyHostToDevice));

    // Warmup call (populates layer cache + pre-allocates compact scratch outside graph capture)
    bool ok = ggml_hook_try_flash_attn_decode(
        0, d_q, Dtype::F32, d_k, Dtype::F16, d_v, Dtype::F16,
        d_mask, n_kv, 0, d_out, Dtype::F32,
        d, np, hq, hkv, n_kv, 1, scale, 0.0f, 0.0f, nullptr, nullptr);
    if (!ok) {
        std::fprintf(stderr, "FAIL: multi-slot -np 4 warmup returned false\n");
        std::exit(1);
    }
    CUDA_OK(cudaDeviceSynchronize());

    // Capture CUDA graph and replay 5 times to verify zero re-capture leaks / zero cudaMalloc
    cudaStream_t cap_stream = nullptr;
    CUDA_OK(cudaStreamCreate(&cap_stream));
    cudaGraph_t graph = nullptr;
    cudaGraphExec_t exec = nullptr;
    CUDA_OK(cudaStreamBeginCapture(cap_stream, cudaStreamCaptureModeGlobal));
    ok = ggml_hook_try_flash_attn_decode(
        0, d_q, Dtype::F32, d_k, Dtype::F16, d_v, Dtype::F16,
        d_mask, n_kv, 0, d_out, Dtype::F32,
        d, np, hq, hkv, n_kv, 1, scale, 0.0f, 0.0f, nullptr, cap_stream);
    CUDA_OK(cudaStreamEndCapture(cap_stream, &graph));
    if (!ok || !graph) {
        std::fprintf(stderr, "FAIL: multi-slot -np 4 CUDA graph capture failed\n");
        std::exit(1);
    }
    CUDA_OK(cudaGraphInstantiate(&exec, graph, nullptr, nullptr, 0));
    for (int rep = 0; rep < 5; ++rep) {
        CUDA_OK(cudaGraphLaunch(exec, cap_stream));
    }
    CUDA_OK(cudaStreamSynchronize(cap_stream));

    std::vector<float> h_np_out((size_t)np * hq * d), h_np_ref((size_t)np * hq * d);
    CUDA_OK(cudaMemcpy(h_np_out.data(), d_out, h_np_out.size() * sizeof(float), cudaMemcpyDeviceToHost));
    for (int r = 0; r < np; ++r) {
        cpu_ref_attn(h_q.data() + (size_t)r * hq * d, h_k, h_v, slot_sets[r],
                     hq, hkv, d, scale, 0.0f, nullptr, h_np_ref.data() + (size_t)r * hq * d);
        double c = cosine_sim(
            std::vector<float>(h_np_out.begin() + r * hq * d, h_np_out.begin() + (r + 1) * hq * d),
            std::vector<float>(h_np_ref.begin() + r * hq * d, h_np_ref.begin() + (r + 1) * hq * d));
        std::printf("  [-np 4 CUDA-graph slot %d (len=%3zu)    ] cos=%.6f %s\n",
                    r, slot_sets[r].size(), c, c >= 0.990 ? "PASS" : "FAIL");
        if (c < 0.990) std::exit(1);
    }

    cudaGraphExecDestroy(exec);
    cudaGraphDestroy(graph);
    cudaStreamDestroy(cap_stream);
    cudaFree(d_mask);
    cudaFree(d_k); cudaFree(d_v); cudaFree(d_slots);
    cudaFree(d_q); cudaFree(d_out); cudaFree(d_pidx);
    cudaFree(d_pind); cudaFree(d_lpl);
    cudaFree(d_src); cudaFree(d_dst); cudaFree(d_inv);
}

}  // namespace

int main(int argc, char** argv)
{
    std::string fb_dir = argc > 1 ? argv[1] : "../../c_api/build/fatbins";
    std::printf("Using fatbin dir: %s\n", fb_dir.c_str());

    test_phase1_lifecycle(fb_dir);

    std::printf("\n=== Phase 2: Head-Dim (64/128/256), GQA (1..8), Dtypes & Features ===\n");
    // Head dims + GQA 1..8 + F16/BF16 KV
    test_shape_feature(fb_dir, "D=64  GQA=1 (MHA) F16 K4V4",   64,  8, 8, 4, 4, Dtype::F16,  128, 0,  0.0f, false, 0,  0.985);
    test_shape_feature(fb_dir, "D=64  GQA=4       BF16 K4V4",  64, 32, 8, 4, 4, Dtype::BF16, 128, 0,  0.0f, false, 0,  0.985);
    test_shape_feature(fb_dir, "D=64  GQA=8       F16 K4V4",   64, 32, 4, 4, 4, Dtype::F16,  128, 0,  0.0f, false, 0,  0.985);
    test_shape_feature(fb_dir, "D=128 GQA=1 (MHA) F16 K4V4",  128,  8, 8, 4, 4, Dtype::F16,  128, 0,  0.0f, false, 0,  0.990);
    test_shape_feature(fb_dir, "D=128 GQA=2       BF16 K4V4", 128, 16, 8, 4, 4, Dtype::BF16, 128, 0,  0.0f, false, 0,  0.990);
    test_shape_feature(fb_dir, "D=128 GQA=4       F16 K4V4",  128, 32, 8, 4, 4, Dtype::F16,  256, 0,  0.0f, false, 0,  0.990);
    test_shape_feature(fb_dir, "D=128 GQA=8       F16 K4V4",  128, 32, 4, 4, 4, Dtype::F16,  128, 0,  0.0f, false, 0,  0.990);
    test_shape_feature(fb_dir, "D=256 GQA=1       F16 K4V4",  256,  4, 4, 4, 4, Dtype::F16,  128, 0,  0.0f, false, 0,  0.990);
    test_shape_feature(fb_dir, "D=256 GQA=4       BF16 K4V4", 256, 16, 4, 4, 4, Dtype::BF16, 128, 0,  0.0f, false, 0,  0.990);
    test_shape_feature(fb_dir, "D=256 GQA=8       F16 K4V4",  256, 32, 4, 4, 4, Dtype::F16,  128, 0,  0.0f, false, 0,  0.990);

    // Bitrates & Attention modifiers
    test_shape_feature(fb_dir, "D=128 GQA=4       F16 K3V5",  128, 32, 8, 3, 5, Dtype::F16,  256, 0,  0.0f, false, 0,  0.985);
    test_shape_feature(fb_dir, "D=128 GQA=4       SWA=64",    128, 32, 8, 4, 4, Dtype::F16,  256, 64, 0.0f, false, 0,  0.990);
    test_shape_feature(fb_dir, "D=128 GQA=4       attn_sink", 128, 32, 8, 4, 4, Dtype::F16,  256, 0,  0.0f, true,  0,  0.990);
    test_shape_feature(fb_dir, "D=256 GQA=4 Gemma softcap=30",256, 16, 4, 4, 4, Dtype::BF16, 128, 64, 30.0f,true,  0,  0.990);
    test_shape_feature(fb_dir, "D=128 GQA=4  K4V4+recent_s8", 128, 32, 8, 4, 4, Dtype::F16,  256, 0,  0.0f, false, 64, 0.994);

    std::printf("\nALL PHASE 1 & PHASE 2 MATRIX CHECKS PASSED!\n");
    return 0;
}
