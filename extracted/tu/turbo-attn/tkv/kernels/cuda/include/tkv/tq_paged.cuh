// SPDX-License-Identifier: Apache-2.0
// Turbo Attention paged KV cache structure. Framework-agnostic.
//
// Stores compressed KV in pages. Each token-head stores:
//   [packed_indices (packed_dim bytes)] [norm (2 or 4 bytes)]
//
// Provides decompress_to_smem() for inline decompression during attention.
// Include this in any attention framework to add native TQ paged KV support.
#pragma once

#include "tq_unpack.cuh"
#include "tq_norm.cuh"
#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <cuda_bf16.h>

namespace tkv {

/// Compute packed_dim from bit_width and padded_dim.
/// Matches Python tkv.core::packed_dim for bit_width in [2, 8]:
///   - Byte-aligned (2, 4, 8): integer division.
///   - Bitstream (3, 5, 6, 7): ceil(padded_dim * bw / 8).
__host__ __device__ __forceinline__
uint32_t tq_packed_dim(int bit_width, uint32_t padded_dim) {
    if (bit_width == 8) return padded_dim;
    if (bit_width == 4) return padded_dim / 2;
    if (bit_width == 2) return padded_dim / 4;
    // 3, 5, 6, 7: bitstream packing.
    return (padded_dim * bit_width + 7) / 8;
}

/*!
 * \brief TQ paged KV cache. Framework-agnostic.
 *
 * \tparam DTypeOut Output dtype (half or __nv_bfloat16)
 * \tparam IdType Page table index type (int32_t)
 * \tparam BIT_WIDTH 2, 3, or 4
 * \tparam NORM_BF16 true for bf16 norms, false for fp32
 */
template <typename DTypeOut, typename IdType, int BIT_WIDTH,
          bool NORM_BF16 = false>
struct paged_kv_tq {
    uint32_t page_size;
    uint32_t num_heads;
    uint32_t padded_dim;
    uint32_t batch_size;
    uint32_t packed_dim;

    const uint8_t* k_packed;
    const uint8_t* v_packed;
    const void* k_norms;
    const void* v_norms;
    const float* k_centroids;
    const float* v_centroids;
    const IdType* indices;
    const IdType* indptr;
    const IdType* last_page_len;

    // NHD strides for packed data
    uint32_t stride_page_packed;
    uint32_t stride_n_packed;
    uint32_t stride_h_packed;
    uint32_t stride_page_norm;
    uint32_t stride_n_norm;

    __host__ __forceinline__ paged_kv_tq(
        uint32_t num_heads, uint32_t page_size, uint32_t padded_dim,
        uint32_t batch_size,
        const uint8_t* k_packed, const uint8_t* v_packed,
        const void* k_norms, const void* v_norms,
        const float* k_centroids, const float* v_centroids,
        const IdType* indices, const IdType* indptr,
        const IdType* last_page_len)
        : num_heads(num_heads), page_size(page_size),
          padded_dim(padded_dim), batch_size(batch_size),
          k_packed(k_packed), v_packed(v_packed),
          k_norms(k_norms), v_norms(v_norms),
          k_centroids(k_centroids), v_centroids(v_centroids),
          indices(indices), indptr(indptr), last_page_len(last_page_len) {

        packed_dim = tq_packed_dim(BIT_WIDTH, padded_dim);
        stride_h_packed = packed_dim;
        stride_n_packed = num_heads * packed_dim;
        stride_page_packed = page_size * stride_n_packed;
        stride_n_norm = num_heads;
        stride_page_norm = page_size * num_heads;
    }

    __device__ __forceinline__ size_t get_packed_offset(
        IdType page_iter, uint32_t head_idx, uint32_t entry_idx) const {
        IdType page_idx = (page_iter < indptr[batch_size])
            ? __ldg(indices + page_iter) : 0;
        return page_idx * stride_page_packed
            + entry_idx * stride_n_packed
            + head_idx * stride_h_packed;
    }

    __device__ __forceinline__ size_t get_norm_offset(
        IdType page_iter, uint32_t head_idx, uint32_t entry_idx) const {
        IdType page_idx = (page_iter < indptr[batch_size])
            ? __ldg(indices + page_iter) : 0;
        return page_idx * stride_page_norm
            + entry_idx * stride_n_norm
            + head_idx;
    }

    /// Decompress one dimension of one KV vector into shared memory.
    __device__ __forceinline__ void decompress_to_smem(
        bool is_key, IdType page_iter, uint32_t head_idx,
        uint32_t entry_idx, uint32_t dim_idx, DTypeOut* smem_out) const {

        if (dim_idx >= padded_dim) return;

        const uint8_t* packed = is_key ? k_packed : v_packed;
        const void* norms = is_key ? k_norms : v_norms;
        const float* centroids = is_key ? k_centroids : v_centroids;

        size_t p_off = get_packed_offset(page_iter, head_idx, entry_idx);
        size_t n_off = get_norm_offset(page_iter, head_idx, entry_idx);

        int idx = tq_unpack<BIT_WIDTH>(packed + p_off, dim_idx);
        float val = centroids[idx] * load_norm<NORM_BF16>(norms, n_off);
        smem_out[dim_idx] = static_cast<DTypeOut>(val);
    }
};

}  // namespace tkv
