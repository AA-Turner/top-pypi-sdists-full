// SPDX-License-Identifier: Apache-2.0
// Pure-C++ / CUDA C-ABI argument struct for Mamba-2 SSD decode & verify scan.
// Included by both the torch-free CUDA TU (_cuda_mamba2_decode.cu) and the
// host PyTorch shim (decode.py) so nvcc never parses <torch/extension.h>.
#pragma once

#include <cuda_runtime_api.h>

#include <cstdint>

enum TkvMamba2ScalarTag : int {
    TKV_M2_TAG_F32 = 0,
    TKV_M2_TAG_F16 = 1,
    TKV_M2_TAG_BF16 = 2,
};

struct TkvMamba2DecodeArgs {
    void* state;
    const void* x;
    const void* dt;
    const void* A;
    const void* B;
    const void* C;
    const void* D;
    const void* z;
    const void* dt_bias;
    const void* state_batch_indices;
    void* out;

    int batch;
    int steps;
    int nheads;
    int dim;
    int dstate;
    int ngroups;

    int64_t ss_b, ss_h, ss_m, ss_n;
    int64_t sx_t, sx_h, sx_m;
    int64_t sdt_t, sdt_h, sdt_m;
    int64_t sA_h, sA_m, sA_n;
    int64_t sB_t, sB_g, sB_n;
    int64_t sC_t, sC_g, sC_n;
    int64_t sD_h, sD_m;
    int64_t sz_t, sz_h, sz_m;
    int64_t sdb_h, sdb_m;
    int64_t so_t, so_h, so_m;

    int state_tag;
    int in_tag;
    int dt_tag;
    int A_tag;
    int D_tag;
    int dt_bias_tag;
    bool idx_is_i64;
    bool dt_softplus;
    bool round_state_between_steps;
    bool tie_hdim;

    cudaStream_t stream;
};

extern "C" int tkv_mamba2_ssd_update_launch(const TkvMamba2DecodeArgs* a);
