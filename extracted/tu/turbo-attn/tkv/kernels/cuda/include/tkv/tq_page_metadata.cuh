// SPDX-License-Identifier: Apache-2.0
//
// Compute paged-KV ``indptr`` + ``last_page_len`` from ``seq_lens`` and
// ``block_table`` and pack the ``block_table`` entries into a contiguous
// ``indices`` array. Single-thread kernel that writes into pre-allocated
// persistent buffers (CUDAGraph FULL-safe; no host allocations or
// pointer changes).
#pragma once

namespace flashinfer {
namespace tq_meta {

template <typename IdType>
__global__ void compute_page_metadata_kernel(
    const int64_t* __restrict__ seq_lens,  // (padded_batch_size,)
    const IdType* __restrict__ block_table, // (padded_batch_size, max_blk)
    IdType* __restrict__ indptr,           // (padded_batch_size + 1,)
    IdType* __restrict__ indices,          // (max_total_pages,)
    IdType* __restrict__ lpl,              // (padded_batch_size,)
    uint32_t batch_size,                   // actual sequences
    uint32_t padded_batch_size,
    uint32_t max_blk,
    uint32_t page_size
) {
    // Single thread — fast for small batch sizes (decode: 1-64 seqs)
    if (threadIdx.x != 0 || blockIdx.x != 0) return;

    uint32_t write_pos = 0;
    indptr[0] = 0;

    for (uint32_t i = 0; i < padded_batch_size; ++i) {
        if (i < batch_size) {
            int32_t sl = static_cast<int32_t>(seq_lens[i]);
            int32_t nb = (sl + page_size - 1) / page_size;

            // Pack indices
            for (int32_t j = 0; j < nb; ++j) {
                indices[write_pos + j] = block_table[i * max_blk + j];
            }
            write_pos += nb;
            indptr[i + 1] = static_cast<IdType>(write_pos);

            // last_page_len
            int32_t rem = sl % page_size;
            lpl[i] = (rem == 0 && sl > 0) ? page_size : rem;
        } else {
            // Padding: zero pages
            indptr[i + 1] = static_cast<IdType>(write_pos);
            lpl[i] = 0;
        }
    }
}

template <typename IdType>
void compute_page_metadata(
    const int64_t* seq_lens,
    const IdType* block_table,
    IdType* indptr,
    IdType* indices,
    IdType* lpl,
    uint32_t batch_size,
    uint32_t padded_batch_size,
    uint32_t max_blk,
    uint32_t page_size,
    cudaStream_t stream
) {
    compute_page_metadata_kernel<<<1, 1, 0, stream>>>(
        seq_lens, block_table, indptr, indices, lpl,
        batch_size, padded_batch_size, max_blk, page_size);
}

}  // namespace tq_meta
}  // namespace flashinfer
