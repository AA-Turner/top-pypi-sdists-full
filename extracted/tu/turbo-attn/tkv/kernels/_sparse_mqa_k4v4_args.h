// SPDX-License-Identifier: Apache-2.0
// Pure-C++ / CUDA C-ABI argument struct for sparse MQA k4v4 INT8 attention.
// Shared between the torch-free CUDA TU (_cuda_sparse_mqa_k4v4.cu) and the
// host PyTorch shim (sparse_mqa.py) so nvcc never parses <torch/extension.h>.
#pragma once

#include <cuda_runtime_api.h>

#include <cstdint>

struct SparseMqaK4V4Args {
    const void* q;
    const uint8_t* kv;
    const float* k_cb;
    const float* v_cb;
    const int32_t* indices;
    const int32_t* topk_len;  // nullable
    void* out;                // [T, H, 256] bf16/fp16 (splits == 1) or [T, S, H, 256] fp32 (splits > 1)
    float* lse_out;           // nullable when splits == 1; [T, S, H] fp32 when splits > 1
    int64_t q_s0;
    int64_t q_s1;
    int64_t kv_s0;
    int64_t idx_s0;
    int64_t o_s0;
    int64_t o_s1;
    int64_t o_s2;
    int64_t lse_s0;
    int64_t lse_s1;
    float sm_scale_log2;
    int num_heads;
    int topk;
    int num_kv_rows;
    int num_splits;
    int write_lse;
};

extern "C" int tkv_sparse_mqa_k4v4_launch(const SparseMqaK4V4Args* a, int T, int is_bf16,
                                          cudaStream_t stream);
