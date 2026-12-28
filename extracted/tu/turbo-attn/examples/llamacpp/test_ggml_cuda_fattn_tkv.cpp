// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Real llama.cpp (ggml-cuda) graph-level verification harness.
// Builds a real ggml compute graph with GGML_OP_FLASH_ATTN_EXT and executes it on RTX 4090:
//   1. GGML_CUDA_TKV=0 -> upstream ggml-cuda FP16 FlashAttention
//   2. GGML_CUDA_TKV=1 -> turbo-attn libtkv.so K4V4 compressed KV decode hook
// Verifies numerical parity (cosine >= 0.995) directly against upstream ggml-cuda!

#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "ggml-cuda.h"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace {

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

}  // namespace

int main()
{
    ggml_backend_t backend = ggml_backend_cuda_init(0);
    if (!backend) {
        std::fprintf(stderr, "FAIL: ggml_backend_cuda_init(0) returned null\n");
        return 1;
    }

    constexpr int64_t D = 128;
    constexpr int64_t H_Q = 32;
    constexpr int64_t H_KV = 8;
    constexpr int64_t N_Q = 1;
    constexpr int64_t L = 256;
    constexpr int64_t B = 4;
    const float scale = 1.0f / std::sqrt((float)D);

    ggml_init_params in_params{};
    in_params.mem_size = ggml_tensor_overhead() * 8;
    in_params.mem_buffer = nullptr;
    in_params.no_alloc = true;
    ggml_context* ctx_in = ggml_init(in_params);

    // ggml column-major shapes:
    //   Q: [D, N_Q, H_Q, B]   (F32)
    //   K: [D, L, H_KV, B]    (F16)
    //   V: [D, L, H_KV, B]    (F16)
    ggml_tensor* Q = ggml_new_tensor_4d(ctx_in, GGML_TYPE_F32, D, N_Q, H_Q, B);
    ggml_tensor* K = ggml_new_tensor_4d(ctx_in, GGML_TYPE_F16, D, L, H_KV, B);
    ggml_tensor* V = ggml_new_tensor_4d(ctx_in, GGML_TYPE_F16, D, L, H_KV, B);
    ggml_backend_buffer_t in_buf = ggml_backend_alloc_ctx_tensors(ctx_in, backend);

    ggml_init_params params{};
    params.mem_size = ggml_tensor_overhead() * 8 + ggml_graph_overhead();
    params.mem_buffer = nullptr;
    params.no_alloc = true;
    ggml_context* ctx = ggml_init(params);
    ggml_tensor* dst = ggml_flash_attn_ext(ctx, Q, K, V, nullptr, scale, 0.0f, 0.0f);

    ggml_cgraph* gf = ggml_new_graph(ctx);
    ggml_build_forward_expand(gf, dst);

    ggml_gallocr_t galloc = ggml_gallocr_new(ggml_backend_get_default_buffer_type(backend));
    if (!ggml_gallocr_alloc_graph(galloc, gf)) {
        std::fprintf(stderr, "FAIL: ggml_gallocr_alloc_graph failed\n");
        return 1;
    }

    std::vector<float> h_q((size_t)ggml_nelements(Q));
    std::vector<ggml_fp16_t> h_k((size_t)ggml_nelements(K));
    std::vector<ggml_fp16_t> h_v((size_t)ggml_nelements(V));
    for (size_t i = 0; i < h_q.size(); ++i) h_q[i] = det_val(1000 + i);
    for (size_t i = 0; i < h_k.size(); ++i) {
        h_k[i] = ggml_fp32_to_fp16(det_val(100000 + i));
        h_v[i] = ggml_fp32_to_fp16(det_val(500000 + i));
    }
    ggml_backend_tensor_set(Q, h_q.data(), 0, ggml_nbytes(Q));
    ggml_backend_tensor_set(K, h_k.data(), 0, ggml_nbytes(K));
    ggml_backend_tensor_set(V, h_v.data(), 0, ggml_nbytes(V));

    std::vector<float> out_ref((size_t)ggml_nelements(dst));
    std::vector<float> out_tkv((size_t)ggml_nelements(dst));

    // 1. Run upstream ggml-cuda FP16 FlashAttention
    setenv("GGML_CUDA_TKV", "0", 1);
    ggml_backend_graph_compute(backend, gf);
    ggml_backend_tensor_get(dst, out_ref.data(), 0, ggml_nbytes(dst));

    // 2. Run libtkv.so K4V4 compressed KV decode hook
    setenv("GGML_CUDA_TKV", "1", 1);
    ggml_backend_graph_compute(backend, gf);
    ggml_backend_tensor_get(dst, out_tkv.data(), 0, ggml_nbytes(dst));

    double dot = 0.0, ng = 0.0, nr = 0.0, max_abs = 0.0;
    for (size_t i = 0; i < out_ref.size(); ++i) {
        dot += (double)out_tkv[i] * (double)out_ref[i];
        ng += (double)out_tkv[i] * (double)out_tkv[i];
        nr += (double)out_ref[i] * (double)out_ref[i];
        double diff = std::abs((double)out_tkv[i] - (double)out_ref[i]);
        if (diff > max_abs) max_abs = diff;
    }
    const double cosine = dot / (std::sqrt(ng) * std::sqrt(nr));
    std::printf(
        "[ggml-cuda+libtkv] GGML_OP_FLASH_ATTN_EXT (B=%lld, L=%lld, Hq=%lld, Hkv=%lld, D=%lld): "
        "K4V4 vs upstream ggml-cuda FP16 -> cosine=%.6f max_abs=%.5f\n",
        (long long)B, (long long)L, (long long)H_Q, (long long)H_KV, (long long)D,
        cosine, max_abs);

    ggml_gallocr_free(galloc);
    ggml_free(ctx);
    ggml_backend_buffer_free(in_buf);
    ggml_free(ctx_in);
    ggml_backend_free(backend);

    if (cosine < 0.995) {
        std::fprintf(stderr, "FAIL: cosine %.6f < 0.995\n", cosine);
        return 1;
    }
    std::printf("[ggml-cuda+libtkv] PASS\n");
    return 0;
}
