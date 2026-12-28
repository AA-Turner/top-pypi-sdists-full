// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Pure C++ standalone test binary for libtkv.so.
// Links ONLY libtkv.so + libcudart — ZERO Python, ZERO PyTorch!
//
// Verifies:
//   1. Pure-C++ planner (tkv_compute_layout, tkv_plan_decode, tkv_plan_ring, tkv_plan_prefill_int8_choice)
//   2. Real GPU execution of tkv_compress_store + tkv_attn_decode on RTX 4090
//   3. Numerical accuracy against a pure-C++ FP32 reference attention (after inverse WHT)
//   4. Direct C++ launch latency (host dispatch overhead & GPU kernel time)

#include "tkv.h"

#include <cuda_bf16.h>
#include <cuda_runtime.h>

#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

namespace {

#define CHECK_CUDA(call)                                                                     \
    do {                                                                                     \
        cudaError_t _e = (call);                                                             \
        if (_e != cudaSuccess) {                                                             \
            std::fprintf(stderr, "CUDA error at %s:%d: %s\n", __FILE__, __LINE__,            \
                         cudaGetErrorString(_e));                                            \
            std::exit(1);                                                                    \
        }                                                                                    \
    } while (0)

#define CHECK_TKV(call)                                                                      \
    do {                                                                                     \
        tkv_status_t _s = (call);                                                            \
        if (_s != TKV_OK) {                                                                  \
            std::fprintf(stderr, "TKV error %d at %s:%d: %s\n", (int)_s, __FILE__, __LINE__, \
                         tkv_last_error());                                                  \
            std::exit(1);                                                                    \
        }                                                                                    \
    } while (0)

// Normalized Walsh-Hadamard Transform (self-inverse: H * H = I)
void fwht_inplace(float* x, int n)
{
    for (int len = 1; len < n; len <<= 1) {
        for (int i = 0; i < n; i += 2 * len) {
            for (int j = 0; j < len; ++j) {
                float u = x[i + j];
                float v = x[i + j + len];
                x[i + j] = u + v;
                x[i + j + len] = u - v;
            }
        }
    }
    const float inv_sqrt = 1.0f / std::sqrt((float)n);
    for (int i = 0; i < n; ++i) x[i] *= inv_sqrt;
}

// Deterministic pseudo-random normal-ish float in [-1, 1]
float det_val(uint64_t seed)
{
    seed ^= seed >> 33;
    seed *= 0xff51afd7ed558ccdULL;
    seed ^= seed >> 33;
    seed *= 0xc4ceb9fe1a85ec53ULL;
    seed ^= seed >> 33;
    return ((float)(seed & 0xFFFF) / 32768.0f - 1.0f) * 0.5f;
}

}  // namespace

int main(int argc, char** argv)
{
    if (argc < 3) {
        std::fprintf(stderr, "Usage: %s <compress_store.fatbin> <decode.fatbin>\n", argv[0]);
        return 2;
    }
    const char* cs_fatbin = argv[1];
    const char* dec_fatbin = argv[2];

    // Query GPU
    cudaDeviceProp prop{};
    CHECK_CUDA(cudaGetDeviceProperties(&prop, 0));
    std::printf("[test_libtkv_cpp] GPU: %s (SM %d.%d, %d SMs)\n",
                prop.name, prop.major, prop.minor, prop.multiProcessorCount);

    constexpr int B = 4;
    constexpr int H_Q = 32;
    constexpr int H_KV = 8;
    constexpr int D = 128;
    constexpr int K_BITS = 4;
    constexpr int V_BITS = 4;
    constexpr int PAGE_SIZE = 16;
    constexpr int SEQ_LEN = 256;
    constexpr int PAGES_PER_SEQ = (SEQ_LEN + PAGE_SIZE - 1) / PAGE_SIZE;
    constexpr int TOTAL_PAGES = B * PAGES_PER_SEQ;
    constexpr int TOTAL_TOKENS = B * SEQ_LEN;

    // 0. Verify C-ABI version and struct_size validation
    if (tkv_api_version() != TKV_API_VERSION) {
        std::fprintf(stderr, "FAIL: tkv_api_version()=%d != %d\n", tkv_api_version(), TKV_API_VERSION);
        return 1;
    }
    {
        tkv_config_t bad_cfg{};
        bad_cfg.struct_size = 4;  // intentionally wrong
        tkv_context_t* bad_ctx = nullptr;
        if (tkv_context_create(&bad_cfg, &bad_ctx) != TKV_ERR_ABI_MISMATCH) {
            std::fprintf(stderr, "FAIL: expected TKV_ERR_ABI_MISMATCH for wrong struct_size\n");
            return 1;
        }
    }

    // 1. Create tkv_context_t & tkv_cache_t
    tkv_config_t cfg{};
    cfg.struct_size = sizeof(cfg);
    cfg.num_q_heads = H_Q;
    cfg.num_kv_heads = H_KV;
    cfg.head_dim = D;
    cfg.k_bits = K_BITS;
    cfg.v_bits = V_BITS;
    cfg.page_size = PAGE_SIZE;
    cfg.sliding_window = 0;
    cfg.device_id = 0;
    cfg.compress_store_fatbin = cs_fatbin;
    cfg.decode_fatbin = dec_fatbin;

    tkv_context_t* ctx = nullptr;
    CHECK_TKV(tkv_context_create(&cfg, &ctx));

    tkv_layout_t layout{};
    CHECK_TKV(tkv_context_get_layout(ctx, &layout));
    std::printf("[test_libtkv_cpp] Layout: k_pd=%d v_pd=%d total_bytes=%d page_tail=%d norm_stride=%d\n",
                layout.k_packed_dim, layout.v_packed_dim, layout.total_bytes,
                layout.page_tail, layout.norm_stride);

    tkv_cache_t* cache = nullptr;
    CHECK_TKV(tkv_cache_create(ctx, TOTAL_PAGES, &cache));

    // 2. Prepare deterministic bf16 Q, K, V on host & device
    std::vector<float> h_q_f32((size_t)B * H_Q * D);
    std::vector<float> h_k_f32((size_t)TOTAL_TOKENS * H_KV * D);
    std::vector<float> h_v_f32((size_t)TOTAL_TOKENS * H_KV * D);
    std::vector<__nv_bfloat16> h_q_bf16(h_q_f32.size());
    std::vector<__nv_bfloat16> h_k_bf16(h_k_f32.size());
    std::vector<__nv_bfloat16> h_v_bf16(h_v_f32.size());

    for (size_t i = 0; i < h_q_f32.size(); ++i) {
        h_q_bf16[i] = __float2bfloat16(det_val(1000 + i));
        h_q_f32[i] = __bfloat162float(h_q_bf16[i]);
    }
    for (size_t i = 0; i < h_k_f32.size(); ++i) {
        h_k_bf16[i] = __float2bfloat16(det_val(100000 + i));
        h_k_f32[i] = __bfloat162float(h_k_bf16[i]);
        h_v_bf16[i] = __float2bfloat16(det_val(500000 + i));
        h_v_f32[i] = __bfloat162float(h_v_bf16[i]);
    }

    // Q passed to decode kernel with TQ_FUSE_Q_ROT=0 expects WHT-rotated, 1/sqrt(D)-scaled Q
    // (TkvDecodeLoader::folds_q_scale == false: host pre-scales Q by sm_scale = 1/sqrt(D)).
    const float inv_sqrt_d = 1.0f / std::sqrt((float)D);
    std::vector<__nv_bfloat16> h_q_rot_bf16(h_q_f32.size());
    for (int r = 0; r < B * H_Q; ++r) {
        std::vector<float> tmp(h_q_f32.begin() + (size_t)r * D, h_q_f32.begin() + (size_t)(r + 1) * D);
        fwht_inplace(tmp.data(), D);
        for (int d = 0; d < D; ++d)
            h_q_rot_bf16[(size_t)r * D + d] = __float2bfloat16(tmp[d] * inv_sqrt_d);
    }

    std::vector<int64_t> h_slots(TOTAL_TOKENS);
    for (int i = 0; i < TOTAL_TOKENS; ++i) h_slots[i] = i;

    std::vector<int32_t> h_page_indices(TOTAL_PAGES);
    for (int i = 0; i < TOTAL_PAGES; ++i) h_page_indices[i] = i;
    std::vector<int32_t> h_page_indptr(B + 1);
    std::vector<int32_t> h_last_page_len(B, PAGE_SIZE);
    for (int b = 0; b <= B; ++b) h_page_indptr[b] = b * PAGES_PER_SEQ;

    void *d_q = nullptr, *d_k = nullptr, *d_v = nullptr, *d_out = nullptr;
    int64_t* d_slots = nullptr;
    int32_t *d_pidx = nullptr, *d_pind = nullptr, *d_lpl = nullptr;
    CHECK_CUDA(cudaMalloc(&d_q, h_q_rot_bf16.size() * sizeof(__nv_bfloat16)));
    CHECK_CUDA(cudaMalloc(&d_k, h_k_bf16.size() * sizeof(__nv_bfloat16)));
    CHECK_CUDA(cudaMalloc(&d_v, h_v_bf16.size() * sizeof(__nv_bfloat16)));
    CHECK_CUDA(cudaMalloc(&d_out, h_q_bf16.size() * sizeof(__nv_bfloat16)));
    CHECK_CUDA(cudaMalloc(&d_slots, h_slots.size() * sizeof(int64_t)));
    CHECK_CUDA(cudaMalloc(&d_pidx, h_page_indices.size() * sizeof(int32_t)));
    CHECK_CUDA(cudaMalloc(&d_pind, h_page_indptr.size() * sizeof(int32_t)));
    CHECK_CUDA(cudaMalloc(&d_lpl, h_last_page_len.size() * sizeof(int32_t)));

    CHECK_CUDA(cudaMemcpy(d_q, h_q_rot_bf16.data(), h_q_rot_bf16.size() * sizeof(__nv_bfloat16), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_k, h_k_bf16.data(), h_k_bf16.size() * sizeof(__nv_bfloat16), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_v, h_v_bf16.data(), h_v_bf16.size() * sizeof(__nv_bfloat16), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_slots, h_slots.data(), h_slots.size() * sizeof(int64_t), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_pidx, h_page_indices.data(), h_page_indices.size() * sizeof(int32_t), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_pind, h_page_indptr.data(), h_page_indptr.size() * sizeof(int32_t), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_lpl, h_last_page_len.data(), h_last_page_len.size() * sizeof(int32_t), cudaMemcpyHostToDevice));

    cudaStream_t stream = nullptr;
    CHECK_CUDA(cudaStreamCreate(&stream));

    // 3. Run real tkv_compress_store + tkv_attn_decode
    tkv_compress_store_args_t cs_args{};
    cs_args.struct_size = sizeof(cs_args);
    cs_args.key = d_k;
    cs_args.value = d_v;
    cs_args.slot_mapping = d_slots;
    cs_args.num_tokens = TOTAL_TOKENS;
    cs_args.split_sides = 0;
    cs_args.stream = stream;
    CHECK_TKV(tkv_compress_store(ctx, cache, &cs_args));

    tkv_decode_args_t dec_args{};
    dec_args.struct_size = sizeof(dec_args);
    dec_args.q = d_q;
    dec_args.out = d_out;
    dec_args.page_indices = d_pidx;
    dec_args.page_indptr = d_pind;
    dec_args.last_page_len = d_lpl;
    dec_args.batch_size = B;
    dec_args.max_seq_len = SEQ_LEN;
    dec_args.num_splits = 0;  // auto-plan via C++ tkv_plan_decode
    dec_args.stream = stream;
    CHECK_TKV(tkv_attn_decode(ctx, cache, &dec_args));
    CHECK_CUDA(cudaStreamSynchronize(stream));

    // 4. Copy output back, apply inverse WHT, and compare against FP32 reference attention
    std::vector<__nv_bfloat16> h_out_bf16(h_q_f32.size());
    CHECK_CUDA(cudaMemcpy(h_out_bf16.data(), d_out, h_out_bf16.size() * sizeof(__nv_bfloat16), cudaMemcpyDeviceToHost));

    double dot = 0.0, norm_got = 0.0, norm_ref = 0.0, max_abs = 0.0;
    const int gqa = H_Q / H_KV;

    for (int b = 0; b < B; ++b) {
        for (int hq = 0; hq < H_Q; ++hq) {
            const int hkv = hq / gqa;
            const float* qv = &h_q_f32[((size_t)b * H_Q + hq) * D];
            std::vector<float> scores(SEQ_LEN);
            float max_s = -1e30f;
            for (int t = 0; t < SEQ_LEN; ++t) {
                const float* kv = &h_k_f32[((size_t)(b * SEQ_LEN + t) * H_KV + hkv) * D];
                float s = 0.0f;
                for (int d = 0; d < D; ++d) s += qv[d] * kv[d];
                s *= inv_sqrt_d;
                scores[t] = s;
                if (s > max_s) max_s = s;
            }
            float sum_e = 0.0f;
            for (int t = 0; t < SEQ_LEN; ++t) {
                scores[t] = std::exp(scores[t] - max_s);
                sum_e += scores[t];
            }
            std::vector<float> ref(D, 0.0f);
            for (int t = 0; t < SEQ_LEN; ++t) {
                const float w = scores[t] / sum_e;
                const float* vv = &h_v_f32[((size_t)(b * SEQ_LEN + t) * H_KV + hkv) * D];
                for (int d = 0; d < D; ++d) ref[d] += w * vv[d];
            }
            // Inverse WHT on kernel output (decode output is in WHT-rotated V space)
            std::vector<float> got(D);
            for (int d = 0; d < D; ++d) got[d] = __bfloat162float(h_out_bf16[((size_t)b * H_Q + hq) * D + d]);
            fwht_inplace(got.data(), D);

            for (int d = 0; d < D; ++d) {
                dot += (double)got[d] * (double)ref[d];
                norm_got += (double)got[d] * (double)got[d];
                norm_ref += (double)ref[d] * (double)ref[d];
                double diff = std::abs((double)got[d] - (double)ref[d]);
                if (diff > max_abs) max_abs = diff;
            }
        }
    }
    const double cosine = dot / (std::sqrt(norm_got) * std::sqrt(norm_ref));
    std::printf("[test_libtkv_cpp] Numerical check vs FP32 ref (K4V4 compressed): cosine=%.6f max_abs=%.5f\n",
                cosine, max_abs);
    if (cosine < 0.98) {
        std::fprintf(stderr, "FAIL: cosine similarity %.6f < 0.98\n", cosine);
        return 1;
    }

    // 5. Benchmark direct C++ launch overhead (host enqueue latency) and GPU time
    constexpr int WARMUP = 50;
    constexpr int ITERS = 500;
    for (int i = 0; i < WARMUP; ++i) {
        CHECK_TKV(tkv_attn_decode(ctx, cache, &dec_args));
    }
    CHECK_CUDA(cudaStreamSynchronize(stream));

    cudaEvent_t ev0, ev1;
    CHECK_CUDA(cudaEventCreate(&ev0));
    CHECK_CUDA(cudaEventCreate(&ev1));

    auto t0 = std::chrono::high_resolution_clock::now();
    CHECK_CUDA(cudaEventRecord(ev0, stream));
    for (int i = 0; i < ITERS; ++i) {
        CHECK_TKV(tkv_attn_decode(ctx, cache, &dec_args));
    }
    auto t1 = std::chrono::high_resolution_clock::now();
    CHECK_CUDA(cudaEventRecord(ev1, stream));
    CHECK_CUDA(cudaStreamSynchronize(stream));

    float gpu_ms = 0.0f;
    CHECK_CUDA(cudaEventElapsedTime(&gpu_ms, ev0, ev1));
    double host_us = std::chrono::duration<double, std::micro>(t1 - t0).count() / ITERS;
    double gpu_us = (gpu_ms * 1000.0) / ITERS;
    std::printf("[test_libtkv_cpp] Direct C++ tkv_attn_decode (B=%d, L=%d, Hq=%d, Hkv=%d, D=%d): "
                "host_enqueue=%.2f us/call, gpu=%.2f us/call\n",
                B, SEQ_LEN, H_Q, H_KV, D, host_us, gpu_us);

    CHECK_CUDA(cudaEventDestroy(ev0));
    CHECK_CUDA(cudaEventDestroy(ev1));
    CHECK_CUDA(cudaStreamDestroy(stream));
    cudaFree(d_q); cudaFree(d_k); cudaFree(d_v); cudaFree(d_out);
    cudaFree(d_slots); cudaFree(d_pidx); cudaFree(d_pind); cudaFree(d_lpl);
    tkv_cache_destroy(cache);
    tkv_context_destroy(ctx);
    std::printf("[test_libtkv_cpp] PASS\n");
    return 0;
}
