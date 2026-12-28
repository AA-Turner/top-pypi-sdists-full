// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Standalone C++17 verification & benchmark harness for llama.cpp (ggml-cuda) <-> libtkv.so.
// Links ONLY libtkv.so + libcudart (ZERO libpython, ZERO libtorch, ZERO libc10).
//
// Tests Llama-3-8B GQA geometry (H_q=32, H_kv=8, D=128, page_size=16, K4V4):
//   1. Real ggml-cuda tensor dtypes: Q=FP32, K/V=FP16, Out=FP32
//   2. Zero-copy tkv_cache_wrap (external GPU buffer simulating ggml_backend_buffer)
//      AND owned tkv_cache_create
//   3. Numerical parity vs pure-C++ FP32 reference attention (cosine >= 0.995)
//   4. Exact KV cache memory compression ratio (K4V4 vs FP16)
//   5. RTX 4090 latency sweep across B={1, 4} and L={256, 2048, 8192}:
//      both full ggml-cuda bridge (FP32<->BF16 + GPU FWHT/iFWHT + tkv_attn_decode)
//      and raw libtkv tkv_attn_decode.

#include "tkv_llamacpp_adapter.h"

#include <cuda_fp16.h>
#include <cuda_runtime.h>

#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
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

// Deterministic pseudo-normal value in [-1, 1] via Box-Muller-like sum of uniforms
float det_val(uint64_t seed)
{
    auto u = [](uint64_t s) {
        s ^= s >> 33;
        s *= 0xff51afd7ed558ccdULL;
        s ^= s >> 33;
        s *= 0xc4ceb9fe1a85ec53ULL;
        s ^= s >> 33;
        return (float)(s & 0xFFFF) / 32768.0f - 1.0f;
    };
    return 0.35f * (u(seed) + u(seed ^ 0x9e3779b97f4a7c15ULL));
}

struct ParityResult {
    double cosine = 0.0;
    double max_abs = 0.0;
    double mean_abs = 0.0;
};

ParityResult run_case(
    const char* cs_fatbin,
    const char* dec_fatbin,
    int B,
    int SEQ_LEN,
    bool use_external_wrap,
    bool verify_parity,
    cudaStream_t stream)
{
    constexpr int H_Q = 32;
    constexpr int H_KV = 8;
    constexpr int D = 128;
    constexpr int PAGE_SIZE = 16;
    const int PAGES_PER_SEQ = (SEQ_LEN + PAGE_SIZE - 1) / PAGE_SIZE;
    const int TOTAL_PAGES = B * PAGES_PER_SEQ;
    const int TOTAL_TOKENS = B * SEQ_LEN;
    const float scale = 1.0f / std::sqrt((float)D);

    // Compute layout to optionally pre-allocate an external ggml_backend_buffer-style GPU buffer
    tkv_layout_t layout{};
    CHECK_TKV(tkv_compute_layout(H_KV, D, 4, 4, PAGE_SIZE, &layout));
    const int64_t ext_bytes = (int64_t)TOTAL_PAGES * PAGE_SIZE * layout.total_bytes;

    void* ext_buf = nullptr;
    if (use_external_wrap) {
        CHECK_CUDA(cudaMalloc(&ext_buf, (size_t)ext_bytes));
        CHECK_CUDA(cudaMemset(ext_buf, 0, (size_t)ext_bytes));
    }

    tkv_llamacpp::Config cfg{};
    cfg.num_q_heads = H_Q;
    cfg.num_kv_heads = H_KV;
    cfg.head_dim = D;
    cfg.k_bits = 4;
    cfg.v_bits = 4;
    cfg.page_size = PAGE_SIZE;
    cfg.sliding_window = 0;
    cfg.device_id = 0;
    cfg.max_pages = TOTAL_PAGES;
    cfg.compress_store_fatbin = cs_fatbin;
    cfg.decode_fatbin = dec_fatbin;
    cfg.external_kv_buffer = ext_buf;
    cfg.external_kv_bytes = use_external_wrap ? ext_bytes : 0;

    tkv_llamacpp::Adapter adapter;
    CHECK_TKV(adapter.init(cfg));

    // Prepare llama.cpp / ggml-cuda tensors: Q in FP32, K/V in FP16, Out in FP32
    std::vector<float> h_q((size_t)B * H_Q * D);
    std::vector<__half> h_k_f16((size_t)TOTAL_TOKENS * H_KV * D);
    std::vector<__half> h_v_f16((size_t)TOTAL_TOKENS * H_KV * D);
    std::vector<float> h_k_f32;
    std::vector<float> h_v_f32;
    if (verify_parity) {
        h_k_f32.resize(h_k_f16.size());
        h_v_f32.resize(h_v_f16.size());
    }

    for (size_t i = 0; i < h_q.size(); ++i) {
        h_q[i] = det_val(1000 + i);
    }
    for (size_t i = 0; i < h_k_f16.size(); ++i) {
        h_k_f16[i] = __float2half_rn(det_val(100000 + i));
        h_v_f16[i] = __float2half_rn(det_val(500000 + i));
        if (verify_parity) {
            h_k_f32[i] = __half2float(h_k_f16[i]);
            h_v_f32[i] = __half2float(h_v_f16[i]);
        }
    }

    std::vector<int64_t> h_slots(TOTAL_TOKENS);
    for (int i = 0; i < TOTAL_TOKENS; ++i) h_slots[i] = i;

    std::vector<int32_t> h_pidx(TOTAL_PAGES);
    for (int i = 0; i < TOTAL_PAGES; ++i) h_pidx[i] = i;
    std::vector<int32_t> h_pind(B + 1);
    for (int b = 0; b <= B; ++b) h_pind[b] = b * PAGES_PER_SEQ;
    const int last_len = (SEQ_LEN % PAGE_SIZE == 0) ? PAGE_SIZE : (SEQ_LEN % PAGE_SIZE);
    std::vector<int32_t> h_lpl(B, last_len);

    float *d_q = nullptr, *d_out = nullptr;
    __half *d_k = nullptr, *d_v = nullptr;
    int64_t* d_slots = nullptr;
    int32_t *d_pidx = nullptr, *d_pind = nullptr, *d_lpl = nullptr;

    CHECK_CUDA(cudaMalloc(&d_q, h_q.size() * sizeof(float)));
    CHECK_CUDA(cudaMalloc(&d_out, h_q.size() * sizeof(float)));
    CHECK_CUDA(cudaMalloc(&d_k, h_k_f16.size() * sizeof(__half)));
    CHECK_CUDA(cudaMalloc(&d_v, h_v_f16.size() * sizeof(__half)));
    CHECK_CUDA(cudaMalloc(&d_slots, h_slots.size() * sizeof(int64_t)));
    CHECK_CUDA(cudaMalloc(&d_pidx, h_pidx.size() * sizeof(int32_t)));
    CHECK_CUDA(cudaMalloc(&d_pind, h_pind.size() * sizeof(int32_t)));
    CHECK_CUDA(cudaMalloc(&d_lpl, h_lpl.size() * sizeof(int32_t)));

    CHECK_CUDA(cudaMemcpy(d_q, h_q.data(), h_q.size() * sizeof(float), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_k, h_k_f16.data(), h_k_f16.size() * sizeof(__half), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_v, h_v_f16.data(), h_v_f16.size() * sizeof(__half), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_slots, h_slots.data(), h_slots.size() * sizeof(int64_t), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_pidx, h_pidx.data(), h_pidx.size() * sizeof(int32_t), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_pind, h_pind.data(), h_pind.size() * sizeof(int32_t), cudaMemcpyHostToDevice));
    CHECK_CUDA(cudaMemcpy(d_lpl, h_lpl.data(), h_lpl.size() * sizeof(int32_t), cudaMemcpyHostToDevice));

    // Store FP16 K/V -> K4V4 compressed paged cache
    CHECK_TKV(adapter.store_kv(
        d_k, d_v, tkv_llamacpp::Dtype::F16, d_slots, TOTAL_TOKENS, stream));

    tkv_llamacpp::PagedBlockTable table{};
    table.page_indices = d_pidx;
    table.page_indptr = d_pind;
    table.last_page_len = d_lpl;
    table.batch_size = B;
    table.max_seq_len = SEQ_LEN;

    // Decode FP32 Q -> K4V4 paged attention -> FP32 Out
    CHECK_TKV(adapter.decode(
        d_q, tkv_llamacpp::Dtype::F32,
        d_out, tkv_llamacpp::Dtype::F32,
        table, scale, stream));
    CHECK_CUDA(cudaStreamSynchronize(stream));

    ParityResult parity{};
    if (verify_parity) {
        std::vector<float> h_out(h_q.size());
        CHECK_CUDA(cudaMemcpy(h_out.data(), d_out, h_out.size() * sizeof(float), cudaMemcpyDeviceToHost));

        double dot = 0.0, ng = 0.0, nr = 0.0, sum_abs = 0.0;
        const int gqa = H_Q / H_KV;
        for (int b = 0; b < B; ++b) {
            for (int hq = 0; hq < H_Q; ++hq) {
                const int hkv = hq / gqa;
                const float* qv = &h_q[((size_t)b * H_Q + hq) * D];
                std::vector<float> scores(SEQ_LEN);
                float max_s = -1e30f;
                for (int t = 0; t < SEQ_LEN; ++t) {
                    const float* kv = &h_k_f32[((size_t)(b * SEQ_LEN + t) * H_KV + hkv) * D];
                    float s = 0.0f;
                    for (int d = 0; d < D; ++d) s += qv[d] * kv[d];
                    s *= scale;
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
                const float* got = &h_out[((size_t)b * H_Q + hq) * D];
                for (int d = 0; d < D; ++d) {
                    dot += (double)got[d] * (double)ref[d];
                    ng += (double)got[d] * (double)got[d];
                    nr += (double)ref[d] * (double)ref[d];
                    double diff = std::abs((double)got[d] - (double)ref[d]);
                    sum_abs += diff;
                    if (diff > parity.max_abs) parity.max_abs = diff;
                }
            }
        }
        parity.cosine = dot / (std::sqrt(ng) * std::sqrt(nr));
        parity.mean_abs = sum_abs / (double)h_out.size();
    }

    // Memory stats
    const auto stats = adapter.memory_stats(TOTAL_TOKENS);

    // Benchmark full ggml-cuda bridge decode (FP32 Q -> WHT -> tkv_attn_decode -> iWHT -> FP32 Out)
    constexpr int WARMUP = 50;
    constexpr int ITERS = 300;
    for (int i = 0; i < WARMUP; ++i) {
        CHECK_TKV(adapter.decode(
            d_q, tkv_llamacpp::Dtype::F32,
            d_out, tkv_llamacpp::Dtype::F32,
            table, scale, stream));
    }
    CHECK_CUDA(cudaStreamSynchronize(stream));

    cudaEvent_t ev0, ev1;
    CHECK_CUDA(cudaEventCreate(&ev0));
    CHECK_CUDA(cudaEventCreate(&ev1));

    auto t0 = std::chrono::high_resolution_clock::now();
    CHECK_CUDA(cudaEventRecord(ev0, stream));
    for (int i = 0; i < ITERS; ++i) {
        CHECK_TKV(adapter.decode(
            d_q, tkv_llamacpp::Dtype::F32,
            d_out, tkv_llamacpp::Dtype::F32,
            table, scale, stream));
    }
    auto t1 = std::chrono::high_resolution_clock::now();
    CHECK_CUDA(cudaEventRecord(ev1, stream));
    CHECK_CUDA(cudaStreamSynchronize(stream));

    float gpu_ms = 0.0f;
    CHECK_CUDA(cudaEventElapsedTime(&gpu_ms, ev0, ev1));
    const double host_us = std::chrono::duration<double, std::micro>(t1 - t0).count() / ITERS;
    const double gpu_us = (gpu_ms * 1000.0) / ITERS;

    // Also measure effective KV bandwidth (bytes of compressed KV read / gpu_s)
    const double kv_gb_s = ((double)stats.tkv_kv_bytes / 1e9) / (gpu_us / 1e6);

    std::printf(
        "[llamacpp-tkv] B=%d L=%4d (%s) | KV: FP16=%.2f MB -> K4V4=%.2f MB (%.2fx, raw=%.2fx) | "
        "host=%.2f us, gpu=%.2f us (%.1f GB/s eff)",
        B, SEQ_LEN, use_external_wrap ? "wrap" : "own ",
        stats.fp16_kv_bytes / (1024.0 * 1024.0),
        stats.tkv_kv_bytes / (1024.0 * 1024.0),
        stats.compression_ratio,
        stats.raw_code_compression_ratio,
        host_us, gpu_us, kv_gb_s);
    if (verify_parity) {
        std::printf(" | cos=%.6f max_abs=%.5f", parity.cosine, parity.max_abs);
    }
    std::printf("\n");

    CHECK_CUDA(cudaEventDestroy(ev0));
    CHECK_CUDA(cudaEventDestroy(ev1));
    cudaFree(d_q); cudaFree(d_out); cudaFree(d_k); cudaFree(d_v);
    cudaFree(d_slots); cudaFree(d_pidx); cudaFree(d_pind); cudaFree(d_lpl);
    adapter.destroy();
    if (ext_buf) cudaFree(ext_buf);

    return parity;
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

    cudaDeviceProp prop{};
    CHECK_CUDA(cudaGetDeviceProperties(&prop, 0));
    std::printf("[llamacpp-tkv] GPU: %s (SM %d.%d, %d SMs)\n",
                prop.name, prop.major, prop.minor, prop.multiProcessorCount);

    cudaStream_t stream = nullptr;
    CHECK_CUDA(cudaStreamCreate(&stream));

    // 1. Parity checks (both owned cache and zero-copy external ggml_backend_buffer wrap)
    const auto p_own = run_case(cs_fatbin, dec_fatbin, 1, 256, /*wrap=*/false, /*parity=*/true, stream);
    const auto p_wrap = run_case(cs_fatbin, dec_fatbin, 4, 256, /*wrap=*/true, /*parity=*/true, stream);

    if (p_own.cosine < 0.995) {
        std::fprintf(stderr, "FAIL: owned-cache cosine %.6f < 0.995\n", p_own.cosine);
        return 1;
    }
    if (p_wrap.cosine < 0.995) {
        std::fprintf(stderr, "FAIL: wrapped-cache cosine %.6f < 0.995\n", p_wrap.cosine);
        return 1;
    }

    // 2. Long-context RTX 4090 latency & compression sweep (Llama-3-8B GQA 32/8 D=128)
    run_case(cs_fatbin, dec_fatbin, 1, 2048, /*wrap=*/true, /*parity=*/false, stream);
    run_case(cs_fatbin, dec_fatbin, 1, 8192, /*wrap=*/true, /*parity=*/false, stream);
    run_case(cs_fatbin, dec_fatbin, 4, 2048, /*wrap=*/true, /*parity=*/false, stream);
    run_case(cs_fatbin, dec_fatbin, 4, 8192, /*wrap=*/true, /*parity=*/false, stream);

    CHECK_CUDA(cudaStreamDestroy(stream));
    std::printf("[llamacpp-tkv] ALL CHECKS PASSED (zero Python, zero PyTorch)\n");
    return 0;
}
