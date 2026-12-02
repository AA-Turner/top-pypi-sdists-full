// SPDX-License-Identifier: Apache-2.0
// Turbo Attention dequantization kernels. Framework-agnostic.
//
// Two modes:
//   Raw:  unpack → gather centroids → multiply norm. O(D). No rotation.
//         Use with pre-rotated Q for attention.
//   Full: unpack → gather → WHT inverse rotation → multiply norm. O(D√D).
//         For standalone decompress without pre-rotation.
//
// Include this header in any attention framework (FlashInfer, flash-attn, etc.)
// to add native TQ dequantization support.
#pragma once

#include "tq_unpack.cuh"
#include "tq_norm.cuh"
#include "tq_wht.cuh"

namespace tkv {

// ── Raw dequant kernel ──────────────────────────────────────────────────────

template <typename T, int BIT_WIDTH, bool NORM_BF16 = false>
__global__ void TqDequantRawKernel(
    const uint8_t* __restrict__ packed_in,   // (M, packed_dim_bytes)
    const void* __restrict__ norms_in,       // (M,) fp32 or bf16
    const float* __restrict__ centroids,     // (num_centroids,)
    T* __restrict__ output,                  // (M, padded_dim)
    int M, int padded_dim, int packed_dim_bytes
) {
    int vec_id = blockIdx.x;
    if (vec_id >= M) return;
    int tid = threadIdx.x;
    if (tid >= padded_dim) return;

    int idx = tq_unpack<BIT_WIDTH>(packed_in + vec_id * packed_dim_bytes, tid);
    float val = centroids[idx] * load_norm<NORM_BF16>(norms_in, vec_id);
    output[vec_id * padded_dim + tid] = static_cast<T>(val);
}

template <typename T, int BIT_WIDTH, bool NORM_BF16 = false>
cudaError_t TqDequantRawLauncher(
    const uint8_t* packed_in, const void* norms_in, const float* centroids,
    T* output, int M, int padded_dim, int packed_dim_bytes,
    cudaStream_t stream = nullptr
) {
    if (M == 0) return cudaSuccess;
    int threads = min(((padded_dim + 31) / 32) * 32, 256);
    TqDequantRawKernel<T, BIT_WIDTH, NORM_BF16>
        <<<M, threads, 0, stream>>>(
            packed_in, norms_in, centroids, output,
            M, padded_dim, packed_dim_bytes);
    return cudaGetLastError();
}

// ── Full dequant kernel (with WHT inverse rotation) ─────────────────────────

template <typename T, int BIT_WIDTH, bool NORM_BF16 = false>
__global__ void TqDequantFullKernel(
    const uint8_t* __restrict__ packed_in,
    const void* __restrict__ norms_in,
    const float* __restrict__ signs1,
    const float* __restrict__ signs2,
    const float* __restrict__ centroids,
    T* __restrict__ output,
    int M, int head_dim, int padded_dim, int packed_dim_bytes
) {
    int vec_id = blockIdx.x;
    if (vec_id >= M) return;
    int tid = threadIdx.x;

    extern __shared__ float smem[];

    // Unpack + centroid gather into shared memory
    if (tid < padded_dim) {
        int idx = tq_unpack<BIT_WIDTH>(
            packed_in + vec_id * packed_dim_bytes, tid);
        smem[tid] = centroids[idx];
    } else {
        smem[tid] = 0.0f;
    }
    __syncthreads();

    // Inverse rotation: signs2 → WHT → signs1
    if (tid < padded_dim) smem[tid] *= signs2[tid];
    __syncthreads();
    tq_wht_inplace(smem, padded_dim, tid);
    if (tid < padded_dim) smem[tid] *= signs1[tid];
    __syncthreads();

    // Scale by norm
    float norm = load_norm<NORM_BF16>(norms_in, vec_id);
    if (tid < padded_dim) smem[tid] *= norm;
    __syncthreads();

    // Write output (only head_dim elements)
    if (tid < head_dim) {
        output[vec_id * head_dim + tid] = static_cast<T>(smem[tid]);
    }
}

template <typename T, int BIT_WIDTH, bool NORM_BF16 = false>
cudaError_t TqDequantFullLauncher(
    const uint8_t* packed_in, const void* norms_in,
    const float* signs1, const float* signs2, const float* centroids,
    T* output, int M, int head_dim, int padded_dim, int packed_dim_bytes,
    cudaStream_t stream = nullptr
) {
    if (M == 0) return cudaSuccess;
    int threads = min(((padded_dim + 31) / 32) * 32, 256);
    int smem = padded_dim * sizeof(float);
    TqDequantFullKernel<T, BIT_WIDTH, NORM_BF16>
        <<<M, threads, smem, stream>>>(
            packed_in, norms_in, signs1, signs2, centroids, output,
            M, head_dim, padded_dim, packed_dim_bytes);
    return cudaGetLastError();
}

// ── Encode kernel (compress) ────────────────────────────────────────────────

__device__ __forceinline__
float tq_reduce_norm(const float* data, int n, int tid, float* scratch) {
    float sq = (tid < n) ? data[tid] * data[tid] : 0.0f;
    scratch[tid] = sq;
    __syncthreads();
    for (int s = blockDim.x >> 1; s > 0; s >>= 1) {
        if (tid < s) scratch[tid] += scratch[tid + s];
        __syncthreads();
    }
    return sqrtf(scratch[0]);
}

__device__ __forceinline__
float tq_polar_forward(
    float* data, float* scratch,
    const float* signs1, const float* signs2,
    int padded_dim, int tid
) {
    float norm = tq_reduce_norm(data, padded_dim, tid, scratch);
    float inv = (norm > 1e-10f) ? 1.0f / norm : 0.0f;
    if (tid < padded_dim) data[tid] *= inv;
    __syncthreads();
    if (tid < padded_dim) data[tid] *= signs1[tid];
    __syncthreads();
    tq_wht_inplace(data, padded_dim, tid);
    if (tid < padded_dim) data[tid] *= signs2[tid];
    __syncthreads();
    return norm;
}

#define TQ_MAX_CENTROIDS 16

__device__ __forceinline__
int tq_searchsorted(float val, const float* boundaries, int num_boundaries) {
    int idx = 0;
    #pragma unroll
    for (int b = 0; b < TQ_MAX_CENTROIDS - 1; b++) {
        if (b < num_boundaries && val > boundaries[b]) idx = b + 1;
    }
    return idx;
}

// Pack helpers
__device__ __forceinline__
void tq_pack_4bit(float* data, uint8_t* out, const float* boundaries,
                  int num_b, int padded_dim, int tid) {
    if (tid < padded_dim / 2) {
        uint8_t lo = (uint8_t)tq_searchsorted(data[tid*2], boundaries, num_b);
        uint8_t hi = (uint8_t)tq_searchsorted(data[tid*2+1], boundaries, num_b);
        out[tid] = lo | (hi << 4);
    }
}

__device__ __forceinline__
void tq_pack_2bit(float* data, uint8_t* out, const float* boundaries,
                  int num_b, int padded_dim, int tid) {
    if (tid < padded_dim / 4) {
        uint8_t p = 0;
        for (int i = 0; i < 4; i++)
            p |= (uint8_t)tq_searchsorted(data[tid*4+i], boundaries, num_b) << (i*2);
        out[tid] = p;
    }
}

__device__ __forceinline__
void tq_pack_3bit(float* data, uint8_t* out, const float* boundaries,
                  int num_b, int padded_dim, int tid) {
    int idx = 0;
    if (tid < padded_dim)
        idx = tq_searchsorted(data[tid], boundaries, num_b);
    __syncthreads();
    int packed_bytes = (padded_dim * 3 + 7) / 8;
    if (tid == 0)
        for (int i = 0; i < packed_bytes; i++) out[i] = 0;
    __syncthreads();
    if (tid < padded_dim) {
        int base_bit = tid * 3;
        for (int b = 0; b < 3; b++) {
            int bit_pos = base_bit + b;
            int byte_idx = bit_pos / 8;
            int bit_idx = bit_pos % 8;
            if ((idx >> b) & 1)
                atomicOr(reinterpret_cast<unsigned int*>(out + (byte_idx & ~3)),
                         1u << (bit_idx + (byte_idx & 3) * 8));
        }
    }
}

}  // namespace tkv
