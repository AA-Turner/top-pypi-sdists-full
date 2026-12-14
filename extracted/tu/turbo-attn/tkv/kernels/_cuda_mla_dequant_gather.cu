// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Fused TQ-MLA gather-and-dequant kernel.
//
// One CTA per token. Each CTA reads its compressed slot directly and
// writes:
//
//   nope_rot_out[token, d] = centroids[idx_d] * norm   (fp32, rotated)
//   rope_out[token, d]     = rope_tail[d]              (bf16, bit-copy)
//
// The R_inv rotation, per-channel scale, and bf16 cast are applied in
// a Python tail using cuBLAS, which keeps the kernel scope purely
// bandwidth-bound (no MMA, no large smem). The combined output is
// bit-identical to ``codec.decompress_shared_kv`` at fp16 rounding
// tolerance.
//
// Slot layout:
//   bytes [0                 .. K_PACKED_DIM)     packed NoPE indices
//   bytes [K_PACKED_DIM      .. +2)               NoPE norm (bf16)
//   bytes [K_PACKED_DIM+2    .. +ROPE_HEAD_DIM*2) RoPE tail (bf16)
//
// Compile-time constants (mirror _turbo_attn_decode.cu, compiled by
// turbo_attn_decode_mla.py for the decode-side MLA path):
//   TQ_NOPE_HEAD_DIM   power-of-two NoPE dim.
//   TQ_ROPE_HEAD_DIM   RoPE dim, any positive value.
//   TQ_K_BIT_WIDTH     codec width (default 4).
//   TQ_SLOT_BYTES      K_PACKED_DIM + 2 + ROPE*2 (Python computes).
//   TQ_K_PACKED_DIM    packed bytes for NoPE indices.
//
// Grid (num_tokens,); block (BDX=32, BDY=4, 1) = 128 threads. Threads
// fan out over the NoPE dim and the first warp also covers RoPE.
//
// Built two ways (tkv/kernels/_devmod.py): device-only (-DTQ_DEVICE_ONLY, no
// torch) into a fatbin the once-per-torch launch pipeline (_tkv_aux_host.h,
// _tkv_aux_adapter.cpp) loads, and in process, where the same pipeline
// launches this kernel's host stub as the device-only build's reference
// (tests/kernels/test_aux_devmod_sass.py).
#ifndef TQ_DEVICE_ONLY
#include <torch/extension.h>
#include <c10/cuda/CUDAStream.h>
#endif
#include <cuda_bf16.h>
#include <cuda_runtime.h>
#include "_tkv_pdl.cuh"

#include "_tkv_aux_meta.h"

#ifndef TQ_NOPE_HEAD_DIM
#define TQ_NOPE_HEAD_DIM 512
#endif
#ifndef TQ_ROPE_HEAD_DIM
#define TQ_ROPE_HEAD_DIM 64
#endif
#ifndef TQ_K_BIT_WIDTH
#define TQ_K_BIT_WIDTH 4
#endif
#ifndef TQ_SLOT_BYTES
#define TQ_SLOT_BYTES 386
#endif
#ifndef TQ_K_PACKED_DIM
#define TQ_K_PACKED_DIM 256
#endif

static constexpr int BDX = 32;
static constexpr int BDY = 4;
static constexpr int BLOCK_SIZE_THREADS = BDX * BDY;  // 128 threads
static constexpr int NOPE_HEAD_DIM = TQ_NOPE_HEAD_DIM;
static constexpr int ROPE_HEAD_DIM = TQ_ROPE_HEAD_DIM;
static constexpr int K_BIT_WIDTH = TQ_K_BIT_WIDTH;
static constexpr int N_K_CENT = 1 << K_BIT_WIDTH;
static constexpr int SLOT_BYTES = TQ_SLOT_BYTES;
static constexpr int K_PACKED_DIM = TQ_K_PACKED_DIM;
static constexpr int NORM_OFFSET = K_PACKED_DIM;       // bf16 @ +K_PD
static constexpr int ROPE_OFFSET = NORM_OFFSET + 2;    // bf16 rope tail

// Each thread covers NOPE_PER_THREAD nope dims and ROPE_PER_THREAD rope dims.
// ROPE_PER_THREAD rounds UP: at ROPE_HEAD_DIM % BDX != 0 the last lanes own a
// partial slice and the copy loop below drops the elements past the tail.
static constexpr int NOPE_PER_THREAD = NOPE_HEAD_DIM / BLOCK_SIZE_THREADS;
static constexpr int ROPE_PER_THREAD = (ROPE_HEAD_DIM + BDX - 1) / BDX;
static constexpr bool ROPE_LANE_EXACT = (ROPE_HEAD_DIM % BDX == 0);

static_assert(NOPE_HEAD_DIM % BLOCK_SIZE_THREADS == 0,
              "NOPE_HEAD_DIM must be divisible by BLOCK_SIZE_THREADS");
static_assert(ROPE_HEAD_DIM > 0, "ROPE_HEAD_DIM must be positive");

// ────────────────────────────────────────────────────────────────────
// Template TQ unpack. Single canonical impl lives in
// ``cuda/include/tkv/tq_unpack.cuh::tkv::tq_unpack<BW>`` — same
// byte-wise indexing the MLA slot needs (slot_bytes may be 2-aligned,
// e.g. 386 for V2-Lite TQ4). Re-exported unqualified for the existing
// ``tq_unpack<K_BIT_WIDTH>(slot_base, d)`` call site below.
// ────────────────────────────────────────────────────────────────────
#include "cuda/include/tkv/tq_unpack.cuh"
using tkv::tq_unpack;


// ────────────────────────────────────────────────────────────────────
// Kernel: tq_gather_and_dequant_mla_kernel
//
// Each CTA writes one output row (one token).
//   tid = ty * BDX + tx, 0 <= tid < 128
// Thread tid handles:
//   nope dims [tid * NOPE_PER_THREAD, (tid+1) * NOPE_PER_THREAD)
//   rope dims [tx  * ROPE_PER_THREAD, (tx+1)  * ROPE_PER_THREAD)  (if ty == 0)
// ────────────────────────────────────────────────────────────────────
__global__ void tq_gather_and_dequant_mla_kernel(
    const uint8_t* __restrict__  src_cache,         // [n_blocks, block_size, SLOT_BYTES]
    const int32_t* __restrict__  block_table,       // [batch, max_blocks]
    const int32_t* __restrict__  cu_seq_lens,       // [batch+1]
    const int32_t* __restrict__  token_to_seq,      // [num_tokens]
    const int32_t* __restrict__  seq_starts,        // [batch] or nullptr
    const float*   __restrict__  k_centroids,       // [N_K_CENT]
    float*         __restrict__  nope_rot_out,      // [num_tokens, NOPE_HEAD_DIM] fp32
    __nv_bfloat16* __restrict__  rope_out,          // [num_tokens, ROPE_HEAD_DIM] bf16
    int num_tokens,
    int block_size,
    int block_table_stride)  // row stride of block_table in int32 elements
{
    const int token_id = blockIdx.x;
    if (token_id >= num_tokens) return;

    const int tx = threadIdx.x;
    const int ty = threadIdx.y;
    const int tid = ty * BDX + tx;

    // Smem: centroid table (broadcast to all threads). When BLOCK_SIZE <
    // N_K_CENT (e.g. k_bw=8 → 256 centroids, 128 threads), loop in tile
    // widths of BLOCK_SIZE so every entry is loaded.
    __shared__ float cent_smem[N_K_CENT];
    #pragma unroll
    for (int i = tid; i < N_K_CENT; i += BLOCK_SIZE_THREADS) {
        cent_smem[i] = k_centroids[i];
    }
    __syncthreads();
    tkv_pdl_wait();

    // ── Resolve (block_id, slot_id) for this token ───────────────────
    // Mirrors vllm-fork/csrc/cache_kernels.cu:957–974 + our Python
    // reference in tkv/runtime/mla/prefill_ref.py.
    const int batch_id    = token_to_seq[token_id];
    const int batch_start = cu_seq_lens[batch_id];
    int batch_offset = token_id - batch_start;
    if (seq_starts != nullptr) {
        batch_offset += seq_starts[batch_id];
    }
    const int block_table_id = batch_offset / block_size;
    const int slot_id        = batch_offset % block_size;
    const int block_id       = block_table[batch_id * block_table_stride + block_table_id];

    const uint8_t* slot_base = src_cache
        + (size_t)block_id * block_size * SLOT_BYTES
        + (size_t)slot_id  * SLOT_BYTES;

    // ── Load norm (bf16) → fp32 ───────────────────────────────────────
    // Slot stride 386 ⇒ base is 2-aligned, so a bf16 load at +NORM_OFFSET
    // is safe. Broadcast via smem so every thread sees the same value
    // (avoids 128 distinct LDGs).
    __shared__ float norm_smem;
    if (tid == 0) {
        __nv_bfloat16 nm_bf = *reinterpret_cast<const __nv_bfloat16*>(
            slot_base + NORM_OFFSET);
        norm_smem = __bfloat162float(nm_bf);
    }
    __syncthreads();
    const float norm = norm_smem;

    // ── Dequant NoPE — each thread does NOPE_PER_THREAD dims ─────────
    // Output layout: nope_rot_out[token_id, d] for d in
    // [tid*NOPE_PER_THREAD, (tid+1)*NOPE_PER_THREAD).
    float* out_row_nope = nope_rot_out + (size_t)token_id * NOPE_HEAD_DIM;
    #pragma unroll
    for (int i = 0; i < NOPE_PER_THREAD; ++i) {
        const int d = tid * NOPE_PER_THREAD + i;
        const int idx = tq_unpack<K_BIT_WIDTH>(slot_base, d);
        out_row_nope[d] = cent_smem[idx] * norm;
    }

    // ── Copy RoPE tail (bf16 → bf16) ──────────────────────────────────
    // Only the first warp (ty == 0) participates; each lane copies up to
    // ROPE_PER_THREAD bf16 elements. Source is at slot_base + ROPE_OFFSET,
    // which is 4-byte aligned (NORM_OFFSET + 2 = K_PACKED_DIM + 2).
    // The bound keeps the last lanes' partial slice off the end of the
    // slot's ROPE_HEAD_DIM*2-byte tail region.
    if (ty == 0) {
        const __nv_bfloat16* rope_src =
            reinterpret_cast<const __nv_bfloat16*>(slot_base + ROPE_OFFSET);
        __nv_bfloat16* rope_dst = rope_out + (size_t)token_id * ROPE_HEAD_DIM;
        #pragma unroll
        for (int i = 0; i < ROPE_PER_THREAD; ++i) {
            const int d = tx * ROPE_PER_THREAD + i;
            if constexpr (ROPE_LANE_EXACT) {
                rope_dst[d] = rope_src[d];
            } else {
                if (d < ROPE_HEAD_DIM) rope_dst[d] = rope_src[d];
            }
        }
    }
    tkv_pdl_launch_dependents();
}


// ════════════════════════════════════════════════════════════════════
// Host launcher.
// ════════════════════════════════════════════════════════════════════

#ifdef TQ_DEVICE_ONLY
// The constants ride in the fatbin as the template arguments of this empty,
// never-launched kernel; the host reads them off its name.
template <int... V>
__global__ void tkv_mla_gather_meta_kernel() {}
constexpr TkvMlaGatherMeta kTkvMlaGatherMeta{TKV_AUX_META_ABI, NOPE_HEAD_DIM, ROPE_HEAD_DIM, N_K_CENT, SLOT_BYTES, BDX, BDY};
#define TKV_AUX_META_ARG(name) kTkvMlaGatherMeta.name,
template __global__ void tkv_mla_gather_meta_kernel<TKV_MLA_GATHER_META_FIELDS(TKV_AUX_META_ARG) TKV_AUX_META_END>();
#undef TKV_AUX_META_ARG

// Taking the kernel's address instantiates it, as the in-process launch does.
[[maybe_unused]] static const void* const tkv_mla_gather_kernel_table[] = {(const void*)tq_gather_and_dequant_mla_kernel};
#else
#include "_tkv_aux_host.h"

std::vector<torch::Tensor> tq_gather_and_dequant_mla(
    torch::Tensor src_cache,                  // [n_blocks, block_size, SLOT_BYTES] uint8
    torch::Tensor block_table,                // [batch, max_blocks] int32
    torch::Tensor cu_seq_lens,                // [batch+1] int32
    torch::Tensor token_to_seq,               // [num_tokens] int32
    c10::optional<torch::Tensor> seq_starts,  // [batch] int32 or None
    torch::Tensor k_centroids,                // [N_K_CENT] fp32
    int64_t num_tokens,
    int64_t block_size)
{
    static const tkv_aux::MlaGatherVariant* v = [] {
        auto* g = new tkv_aux::MlaGatherVariant;
        g->k[0] = (const void*)tq_gather_and_dequant_mla_kernel;
        g->stubs = true;
        g->m = TkvMlaGatherMeta{TKV_AUX_META_ABI, NOPE_HEAD_DIM, ROPE_HEAD_DIM, N_K_CENT,
                                SLOT_BYTES, BDX, BDY};
        g->file = "tkv_mla_dequant_gather (in process)";
        return g;
    }();
    return tkv_aux::gather_and_dequant_mla(*v, src_cache, block_table, cu_seq_lens,
                                           token_to_seq, seq_starts, k_centroids, num_tokens,
                                           block_size);
}
#endif
