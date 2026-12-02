// SPDX-License-Identifier: Apache-2.0
#pragma once

/*!
 * \brief TQ inline decompress helpers for attention kernels.
 *
 * Framework-agnostic: used by FlashInfer, standalone CuTe, and any
 * future attention backend that reads from TQ-compressed paged KV cache.
 *
 * Provides:
 *   - TkvOffsetInfo: cache access struct (page/token/head addressing)
 *   - load_tq_to_smem: per-thread decompress to shared memory
 */

#include <tkv/tq_unpack.cuh>
#include <tkv/tq_norm.cuh>

namespace tkv {
namespace tq_inline {

/*!
 * \brief Load vec_size TQ-compressed elements into shared memory.
 *
 * Replaces cp_async::pred_load for one thread's worth of data.
 * Synchronous — no async pipeline (TQ decompress requires compute).
 *
 * \tparam DTypeKV Output type in shared memory (half or __nv_bfloat16)
 * \tparam BIT_WIDTH TQ bit width (2, 3, or 4)
 * \tparam NORM_BF16 Whether norms are bf16
 * \tparam vec_size Elements per thread (typically 4 or 8)
 *
 * \param smem_dst Shared memory destination (thread's slice)
 * \param packed_data Pointer to packed bytes for this token-head
 * \param norm_val Pre-loaded norm value for this token-head
 * \param centroids Centroid table
 * \param dim_start Starting dimension for this thread (tx * vec_size)
 * \param pred Whether this load is valid (within chunk bounds)
 * \param padded_dim Total padded dimension
 */
template <typename DTypeKV, int BIT_WIDTH, int vec_size>
__device__ __forceinline__ void load_tq_to_smem(
    DTypeKV* smem_dst,
    const uint8_t* packed_data,
    float norm_val,
    const float* centroids,
    uint32_t dim_start,
    bool pred,
    uint32_t padded_dim
) {
    if (!pred) {
        // Fill with zero if not valid (matches SharedMemFillMode::kFillZero for V)
        #pragma unroll
        for (int i = 0; i < vec_size; ++i) {
            smem_dst[i] = DTypeKV(0);
        }
        return;
    }

    #pragma unroll
    for (int i = 0; i < vec_size; ++i) {
        uint32_t d = dim_start + i;
        if (d < padded_dim) {
            int idx = tkv::tq_unpack<BIT_WIDTH>(packed_data, d);
            float val = centroids[idx] * norm_val;
            smem_dst[i] = static_cast<DTypeKV>(val);
        } else {
            smem_dst[i] = DTypeKV(0);
        }
    }
}

/*!
 * \brief TQ cache access info — reads directly from flat cache layout.
 *
 * The flat cache is (num_pages, page_size, total_bytes_per_token) uint8.
 * Each token row stores
 *   [K_packed(H*k_pd) | K_norms(H*norm_bytes) |
 *    V_packed(H*v_pd) | V_norms(H*norm_bytes)]
 *
 * Stores the base pointer + byte offsets + row stride so the kernel
 * reads from the correct locations without any copies or views.
 */
template <bool NORM_BF16>
struct TkvOffsetInfo {
    const uint8_t* cache_base;   // Base pointer of flat cache
    uint32_t packed_byte_offset; // Byte offset of this component's packed data (0 for K, v_packed_off for V)
    uint32_t norm_byte_offset;   // Byte offset of this component's norms (k_end for K, v_end for V)
    uint32_t num_heads;
    uint32_t packed_dim;         // Bytes per head's packed data
    uint32_t padded_dim;

    // Flat cache strides (in bytes)
    size_t stride_page;    // page_size * total_bytes_per_token (bytes between pages)
    size_t stride_token;   // total_bytes_per_token (bytes between tokens in same page)

    __device__ __forceinline__ const uint8_t* get_packed_ptr(
        uint32_t page_idx, uint32_t head_idx, uint32_t entry_idx
    ) const {
        return cache_base
            + page_idx * stride_page
            + entry_idx * stride_token
            + packed_byte_offset
            + head_idx * packed_dim;
    }

    __device__ __forceinline__ float get_norm(
        uint32_t page_idx, uint32_t head_idx, uint32_t entry_idx
    ) const {
        size_t byte_off = page_idx * stride_page
                        + entry_idx * stride_token
                        + norm_byte_offset
                        + head_idx * (NORM_BF16 ? 2 : 4);
        return tkv::load_norm<NORM_BF16>(
            cache_base + byte_off, 0);
    }
};

}  // namespace tq_inline
}  // namespace tkv
