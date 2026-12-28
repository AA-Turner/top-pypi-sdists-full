// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// CUDA implementation of tkv_llamacpp::Adapter & multi-layer ggml-cuda hooks:
//   - Zero Python, zero PyTorch, zero host synchronization on hot path.
//   - Supports D = 64, 128, 256; GQA 1..8; Q in {F32, F16, BF16}; K/V in {F16, BF16, F32}.
//   - Bitrates: K4V4, K3V5, plus optional recent_s8 (sink + recent INT8 ring merged
//     with libtkv.so compressed middle pages via exact online-softmax LSE).
//   - Attention modifiers: causal mask, SWA mask & ring wrap-around, logit softcap
//     (Gemma-2/3/4), attention sinks.
//   - Full llama_kv_cache lifecycle: prefill + decode compress-store, chunked prefill
//     over compressed pages, seq_rm, seq_cp, seq_keep, defrag, multi-slot batching (-np 4..16).

#include "tkv_llamacpp_adapter.h"

#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <mutex>
#include <string>
#include <tuple>
#include <unordered_map>
#include <vector>

namespace tkv_llamacpp {

namespace {

// ---------------------------------------------------------------------------
// Built-in Lloyd's centroids (matching c_api/tkv_codebooks.h) for adapter-side
// dequant / softcap / chunked-prefill kernels (zero private header dependency).
// ---------------------------------------------------------------------------

static constexpr float kCent_3_64[8] = {
    -2.689931445e-01f, -1.679885904e-01f, -9.450060924e-02f, -3.063675373e-02f,
     3.063675373e-02f,  9.450060924e-02f,  1.679885904e-01f,  2.689931445e-01f
};
static constexpr float kCent_3_128[8] = {
    -1.902068617e-01f, -1.187858564e-01f, -6.682201061e-02f, -2.166345228e-02f,
     2.166345228e-02f,  6.682201061e-02f,  1.187858564e-01f,  1.902068617e-01f
};
static constexpr float kCent_3_256[8] = {
    -1.344965397e-01f, -8.399426224e-02f, -4.725028048e-02f, -1.531836802e-02f,
     1.531836802e-02f,  4.725028048e-02f,  8.399426224e-02f,  1.344965397e-01f
};
static constexpr float kCent_4_64[16] = {
    -3.415734564e-01f, -2.586268822e-01f, -2.022555216e-01f, -1.570286390e-01f,
    -1.177923315e-01f, -8.209471588e-02f, -4.850592773e-02f, -1.604934125e-02f,
     1.604934125e-02f,  4.850592773e-02f,  8.209471588e-02f,  1.177923315e-01f,
     1.570286390e-01f,  2.022555216e-01f,  2.586268822e-01f,  3.415734564e-01f
};
static constexpr float kCent_4_128[16] = {
    -2.415288358e-01f, -1.828767414e-01f, -1.430161685e-01f, -1.110359378e-01f,
    -8.329168922e-02f, -5.804967847e-02f, -3.429883774e-02f, -1.134858687e-02f,
     1.134858687e-02f,  3.429883774e-02f,  5.804967847e-02f,  8.329168922e-02f,
     1.110359378e-01f,  1.430161685e-01f,  1.828767414e-01f,  2.415288358e-01f
};
static constexpr float kCent_4_256[16] = {
    -1.707866058e-01f, -1.293133028e-01f, -1.011276197e-01f, -7.851418654e-02f,
    -5.889605074e-02f, -4.104726921e-02f, -2.425290790e-02f, -8.024651507e-03f,
     8.024651507e-03f,  2.425290790e-02f,  4.104726921e-02f,  5.889605074e-02f,
     7.851418654e-02f,  1.011276197e-01f,  1.293133028e-01f,  1.707866058e-01f
};
static constexpr float kCent_5_64[32] = {
    -4.075907147e-01f, -3.363889867e-01f, -2.897163956e-01f, -2.535899796e-01f,
    -2.234030659e-01f, -1.970274301e-01f, -1.732914907e-01f, -1.514745441e-01f,
    -1.310969791e-01f, -1.118197891e-01f, -9.339121385e-02f, -7.561606961e-02f,
    -5.833693476e-02f, -4.142192002e-02f, -2.475625494e-02f, -8.236132404e-03f,
     8.236132404e-03f,  2.475625494e-02f,  4.142192002e-02f,  5.833693476e-02f,
     7.561606961e-02f,  9.339121385e-02f,  1.118197891e-01f,  1.310969791e-01f,
     1.514745441e-01f,  1.732914907e-01f,  1.970274301e-01f,  2.234030659e-01f,
     2.535899796e-01f,  2.897163956e-01f,  3.363889867e-01f,  4.075907147e-01f
};
static constexpr float kCent_5_128[32] = {
    -2.882099094e-01f, -2.378626514e-01f, -2.048601254e-01f, -1.793148797e-01f,
    -1.579695037e-01f, -1.393191147e-01f, -1.225352792e-01f, -1.071083825e-01f,
    -9.269928790e-02f, -7.906828120e-02f, -6.603734051e-02f, -5.346844949e-02f,
    -4.125029361e-02f, -2.928961235e-02f, -1.750525000e-02f, -5.823803017e-03f,
     5.823803017e-03f,  1.750525000e-02f,  2.928961235e-02f,  4.125029361e-02f,
     5.346844949e-02f,  6.603734051e-02f,  7.906828120e-02f,  9.269928790e-02f,
     1.071083825e-01f,  1.225352792e-01f,  1.393191147e-01f,  1.579695037e-01f,
     1.793148797e-01f,  2.048601254e-01f,  2.378626514e-01f,  2.882099094e-01f
};
static constexpr float kCent_5_256[32] = {
    -2.037949323e-01f, -1.681940113e-01f, -1.448576810e-01f, -1.267944527e-01f,
    -1.117009878e-01f, -9.851317319e-02f, -8.664521752e-02f, -7.573676849e-02f,
    -6.554801983e-02f, -5.590946766e-02f, -4.669523098e-02f, -3.780771694e-02f,
    -2.916821364e-02f, -2.071077523e-02f, -1.237801517e-02f, -4.118028529e-03f,
     4.118028529e-03f,  1.237801517e-02f,  2.071077523e-02f,  2.916821364e-02f,
     3.780771694e-02f,  4.669523098e-02f,  5.590946766e-02f,  6.554801983e-02f,
     7.573676849e-02f,  8.664521752e-02f,  9.851317319e-02f,  1.117009878e-01f,
     1.267944527e-01f,  1.448576810e-01f,  1.681940113e-01f,  2.037949323e-01f
};

static const float* lookup_centroids(int32_t bits, int32_t head_dim)
{
    if (bits == 3) {
        if (head_dim == 64) return kCent_3_64;
        if (head_dim == 128) return kCent_3_128;
        if (head_dim == 256) return kCent_3_256;
    } else if (bits == 4) {
        if (head_dim == 64) return kCent_4_64;
        if (head_dim == 128) return kCent_4_128;
        if (head_dim == 256) return kCent_4_256;
    } else if (bits == 5) {
        if (head_dim == 64) return kCent_5_64;
        if (head_dim == 128) return kCent_5_128;
        if (head_dim == 256) return kCent_5_256;
    }
    return nullptr;
}

// ---------------------------------------------------------------------------
// Device dtype conversion & canonical bitstream unpack helpers
// ---------------------------------------------------------------------------

template <typename SrcT>
__device__ __forceinline__ float to_float(SrcT x);

template <>
__device__ __forceinline__ float to_float<float>(float x) { return x; }

template <>
__device__ __forceinline__ float to_float<__half>(__half x) { return __half2float(x); }

template <>
__device__ __forceinline__ float to_float<__nv_bfloat16>(__nv_bfloat16 x) { return __bfloat162float(x); }

template <typename DstT>
__device__ __forceinline__ DstT from_float(float x);

template <>
__device__ __forceinline__ float from_float<float>(float x) { return x; }

template <>
__device__ __forceinline__ __half from_float<__half>(float x) { return __float2half_rn(x); }

template <>
__device__ __forceinline__ __nv_bfloat16 from_float<__nv_bfloat16>(float x) { return __float2bfloat16(x); }

__device__ __forceinline__ uint32_t unpack_elem_bits(
    const uint8_t* __restrict__ packed, int elem_idx, int bw)
{
    const int bit_pos = elem_idx * bw;
    const int byte_pos = bit_pos >> 3;
    const int bit_off = bit_pos & 7;
    uint32_t w = (uint32_t)packed[byte_pos];
    if (bit_off + bw > 8) {
        w |= ((uint32_t)packed[byte_pos + 1]) << 8;
    }
    return (w >> bit_off) & ((1u << bw) - 1u);
}

__device__ __forceinline__ float warp_sum(float v)
{
    #pragma unroll
    for (int mask = 16; mask > 0; mask >>= 1) {
        v += __shfl_xor_sync(0xffffffffu, v, mask);
    }
    return v;
}

__device__ __forceinline__ float warp_max(float v)
{
    #pragma unroll
    for (int mask = 16; mask > 0; mask >>= 1) {
        float other = __shfl_xor_sync(0xffffffffu, v, mask);
        if (other > v) v = other;
    }
    return v;
}

// ---------------------------------------------------------------------------
// In-register normalized Walsh-Hadamard Transform for D = 64, 128, 256
// Matches normalized FWHT (H * H = I) used by turbo-attn's _cuda_compress_store.cu.
// ---------------------------------------------------------------------------

template <int D>
__device__ __forceinline__ void warp_fwht(float v[D / 32], int lane);

template <>
__device__ __forceinline__ void warp_fwht<64>(float v[2], int lane)
{
    // Stage 0: stride 1 (intra-thread)
    {
        float a = v[0], b = v[1];
        v[0] = a + b;
        v[1] = a - b;
    }
    // Stages 1..5: warp shuffles
    #pragma unroll
    for (int mask = 1; mask <= 16; mask <<= 1) {
        const bool upper = (lane & mask) != 0;
        #pragma unroll
        for (int e = 0; e < 2; ++e) {
            const float other = __shfl_xor_sync(0xffffffffu, v[e], mask);
            v[e] = upper ? (other - v[e]) : (v[e] + other);
        }
    }
    constexpr float kInvSqrt64 = 0.125f;
    v[0] *= kInvSqrt64;
    v[1] *= kInvSqrt64;
}

template <>
__device__ __forceinline__ void warp_fwht<128>(float v[4], int lane)
{
    // Stage 0: stride 1
    {
        float a = v[0], b = v[1];
        v[0] = a + b; v[1] = a - b;
        float c = v[2], d = v[3];
        v[2] = c + d; v[3] = c - d;
    }
    // Stage 1: stride 2
    {
        float a = v[0], c = v[2];
        v[0] = a + c; v[2] = a - c;
        float b = v[1], d = v[3];
        v[1] = b + d; v[3] = b - d;
    }
    // Stages 2..6: warp shuffles
    #pragma unroll
    for (int mask = 1; mask <= 16; mask <<= 1) {
        const bool upper = (lane & mask) != 0;
        #pragma unroll
        for (int e = 0; e < 4; ++e) {
            const float other = __shfl_xor_sync(0xffffffffu, v[e], mask);
            v[e] = upper ? (other - v[e]) : (v[e] + other);
        }
    }
    constexpr float kInvSqrt128 = 0.08838834764831845f;
    #pragma unroll
    for (int e = 0; e < 4; ++e) v[e] *= kInvSqrt128;
}

template <>
__device__ __forceinline__ void warp_fwht<256>(float v[8], int lane)
{
    // Stage 0: stride 1
    #pragma unroll
    for (int i = 0; i < 8; i += 2) {
        float a = v[i], b = v[i + 1];
        v[i] = a + b; v[i + 1] = a - b;
    }
    // Stage 1: stride 2
    #pragma unroll
    for (int i = 0; i < 8; i += 4) {
        float a = v[i], c = v[i + 2];
        v[i] = a + c; v[i + 2] = a - c;
        float b = v[i + 1], d = v[i + 3];
        v[i + 1] = b + d; v[i + 3] = b - d;
    }
    // Stage 2: stride 4
    #pragma unroll
    for (int i = 0; i < 4; ++i) {
        float a = v[i], b = v[i + 4];
        v[i] = a + b; v[i + 4] = a - b;
    }
    // Stages 3..7: warp shuffles
    #pragma unroll
    for (int mask = 1; mask <= 16; mask <<= 1) {
        const bool upper = (lane & mask) != 0;
        #pragma unroll
        for (int e = 0; e < 8; ++e) {
            const float other = __shfl_xor_sync(0xffffffffu, v[e], mask);
            v[e] = upper ? (other - v[e]) : (v[e] + other);
        }
    }
    constexpr float kInvSqrt256 = 0.0625f;
    #pragma unroll
    for (int e = 0; e < 8; ++e) v[e] *= kInvSqrt256;
}

// ---------------------------------------------------------------------------
// Cast / transpose / FWHT kernels
// ---------------------------------------------------------------------------

template <typename SrcT>
__global__ void cast_to_bf16_kernel(
    const SrcT* __restrict__ src,
    __nv_bfloat16* __restrict__ dst,
    int64_t n)
{
    const int64_t idx = (int64_t)blockIdx.x * blockDim.x + threadIdx.x;
    if (idx < n) {
        dst[idx] = __float2bfloat16(to_float(src[idx]));
    }
}

template <typename SrcT>
__global__ void bhnd_to_thnd_bf16_kernel(
    const SrcT* __restrict__ src,
    __nv_bfloat16* __restrict__ dst,
    int32_t B,
    int32_t H,
    int32_t L,
    int32_t D)
{
    const int64_t total = (int64_t)B * H * L * D;
    const int64_t idx = (int64_t)blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= total) return;
    const int32_t d = (int32_t)(idx % D);
    const int64_t t1 = idx / D;
    const int32_t l = (int32_t)(t1 % L);
    const int64_t t2 = t1 / L;
    const int32_t h = (int32_t)(t2 % H);
    const int32_t b = (int32_t)(t2 / H);
    const int64_t dst_idx = (((int64_t)b * L + l) * H + h) * D + d;
    dst[dst_idx] = __float2bfloat16(to_float(src[idx]));
}

template <typename SrcT, int D>
__global__ void q_fwht_scale_to_bf16_kernel(
    const SrcT* __restrict__ q_in,
    __nv_bfloat16* __restrict__ q_out,
    int32_t num_rows,
    float scale)
{
    constexpr int EPT = D / 32;
    const int warp_id = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
    const int lane = threadIdx.x & 31;
    if (warp_id >= num_rows) return;

    const int64_t base = (int64_t)warp_id * D + lane * EPT;
    float v[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) v[e] = to_float(q_in[base + e]);
    warp_fwht<D>(v, lane);
    #pragma unroll
    for (int e = 0; e < EPT; ++e) q_out[base + e] = __float2bfloat16(v[e] * scale);
}

template <typename DstT, int D>
__global__ void out_ifwht_from_bf16_kernel(
    const __nv_bfloat16* __restrict__ out_in,
    DstT* __restrict__ out_dst,
    int32_t num_rows)
{
    constexpr int EPT = D / 32;
    const int warp_id = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
    const int lane = threadIdx.x & 31;
    if (warp_id >= num_rows) return;

    const int64_t base = (int64_t)warp_id * D + lane * EPT;
    float v[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) v[e] = __bfloat162float(out_in[base + e]);
    warp_fwht<D>(v, lane);
    #pragma unroll
    for (int e = 0; e < EPT; ++e) out_dst[base + e] = from_float<DstT>(v[e]);
}

template <int D>
cudaError_t launch_q_fwht_d(
    const void* q_in, Dtype q_dtype, __nv_bfloat16* q_out,
    int32_t num_rows, float scale, cudaStream_t stream)
{
    constexpr int kWarpsPerBlock = 4;
    const int threads = kWarpsPerBlock * 32;
    const int blocks = (num_rows + kWarpsPerBlock - 1) / kWarpsPerBlock;
    switch (q_dtype) {
    case Dtype::F32:
        q_fwht_scale_to_bf16_kernel<float, D><<<blocks, threads, 0, stream>>>(
            static_cast<const float*>(q_in), q_out, num_rows, scale);
        break;
    case Dtype::F16:
        q_fwht_scale_to_bf16_kernel<__half, D><<<blocks, threads, 0, stream>>>(
            static_cast<const __half*>(q_in), q_out, num_rows, scale);
        break;
    case Dtype::BF16:
        q_fwht_scale_to_bf16_kernel<__nv_bfloat16, D><<<blocks, threads, 0, stream>>>(
            static_cast<const __nv_bfloat16*>(q_in), q_out, num_rows, scale);
        break;
    }
    return cudaGetLastError();
}

static cudaError_t launch_q_fwht(
    int32_t head_dim, const void* q_in, Dtype q_dtype, __nv_bfloat16* q_out,
    int32_t num_rows, float scale, cudaStream_t stream)
{
    if (head_dim == 64)  return launch_q_fwht_d<64>(q_in, q_dtype, q_out, num_rows, scale, stream);
    if (head_dim == 128) return launch_q_fwht_d<128>(q_in, q_dtype, q_out, num_rows, scale, stream);
    if (head_dim == 256) return launch_q_fwht_d<256>(q_in, q_dtype, q_out, num_rows, scale, stream);
    return cudaErrorInvalidValue;
}

template <int D>
cudaError_t launch_out_ifwht_d(
    const __nv_bfloat16* out_in, void* out_dst, Dtype out_dtype,
    int32_t num_rows, cudaStream_t stream)
{
    constexpr int kWarpsPerBlock = 4;
    const int threads = kWarpsPerBlock * 32;
    const int blocks = (num_rows + kWarpsPerBlock - 1) / kWarpsPerBlock;
    switch (out_dtype) {
    case Dtype::F32:
        out_ifwht_from_bf16_kernel<float, D><<<blocks, threads, 0, stream>>>(
            out_in, static_cast<float*>(out_dst), num_rows);
        break;
    case Dtype::F16:
        out_ifwht_from_bf16_kernel<__half, D><<<blocks, threads, 0, stream>>>(
            out_in, static_cast<__half*>(out_dst), num_rows);
        break;
    case Dtype::BF16:
        out_ifwht_from_bf16_kernel<__nv_bfloat16, D><<<blocks, threads, 0, stream>>>(
            out_in, static_cast<__nv_bfloat16*>(out_dst), num_rows);
        break;
    }
    return cudaGetLastError();
}

static cudaError_t launch_out_ifwht(
    int32_t head_dim, const __nv_bfloat16* out_in, void* out_dst, Dtype out_dtype,
    int32_t num_rows, cudaStream_t stream)
{
    if (head_dim == 64)  return launch_out_ifwht_d<64>(out_in, out_dst, out_dtype, num_rows, stream);
    if (head_dim == 128) return launch_out_ifwht_d<128>(out_in, out_dst, out_dtype, num_rows, stream);
    if (head_dim == 256) return launch_out_ifwht_d<256>(out_in, out_dst, out_dtype, num_rows, stream);
    return cudaErrorInvalidValue;
}

// ---------------------------------------------------------------------------
// KV lifecycle kernels: copy_slots, defrag_slots, invalidate_slots, dequantize_slots
// ---------------------------------------------------------------------------

__global__ void copy_compressed_slots_kernel(
    const uint8_t* src_cache,
    uint8_t* dst_cache,
    const int64_t* __restrict__ src_slots,
    const int64_t* __restrict__ dst_slots,
    int32_t num_slots,
    int32_t token_bytes)
{
    const int32_t s = blockIdx.x;
    if (s >= num_slots) return;
    const int64_t src_slot = src_slots[s];
    const int64_t dst_slot = dst_slots[s];
    if (src_slot < 0 || dst_slot < 0) return;
    const uint8_t* src_p = src_cache + src_slot * token_bytes;
    uint8_t* dst_p = dst_cache + dst_slot * token_bytes;
    for (int32_t i = threadIdx.x; i < token_bytes; i += blockDim.x) {
        dst_p[i] = src_p[i];
    }
}

__global__ void gather_compressed_slots_to_tmp_kernel(
    const uint8_t* __restrict__ cache,
    uint8_t* __restrict__ tmp,
    const int64_t* __restrict__ src_slots,
    int32_t num_slots,
    int32_t token_bytes)
{
    const int32_t s = blockIdx.x;
    if (s >= num_slots) return;
    const int64_t src_slot = src_slots[s];
    if (src_slot < 0) return;
    const uint8_t* src_p = cache + src_slot * token_bytes;
    uint8_t* dst_p = tmp + (int64_t)s * token_bytes;
    for (int32_t i = threadIdx.x; i < token_bytes; i += blockDim.x) {
        dst_p[i] = src_p[i];
    }
}

__global__ void scatter_tmp_to_compressed_slots_kernel(
    const uint8_t* __restrict__ tmp,
    uint8_t* __restrict__ cache,
    const int64_t* __restrict__ dst_slots,
    int32_t num_slots,
    int32_t token_bytes)
{
    const int32_t s = blockIdx.x;
    if (s >= num_slots) return;
    const int64_t dst_slot = dst_slots[s];
    if (dst_slot < 0) return;
    const uint8_t* src_p = tmp + (int64_t)s * token_bytes;
    uint8_t* dst_p = cache + dst_slot * token_bytes;
    for (int32_t i = threadIdx.x; i < token_bytes; i += blockDim.x) {
        dst_p[i] = src_p[i];
    }
}

__global__ void zero_compressed_slots_kernel(
    uint8_t* __restrict__ cache,
    const int64_t* __restrict__ slots,
    int32_t num_slots,
    int32_t token_bytes)
{
    const int32_t s = blockIdx.x;
    if (s >= num_slots) return;
    const int64_t slot = slots[s];
    if (slot < 0) return;
    uint8_t* p = cache + slot * token_bytes;
    for (int32_t i = threadIdx.x; i < token_bytes; i += blockDim.x) {
        p[i] = 0;
    }
}

__global__ void invalidate_ring_slots_kernel(
    int64_t* __restrict__ ring_slot_id,
    int32_t ring_cap,
    const int64_t* __restrict__ slots,
    int32_t num_slots)
{
    const int32_t r = blockIdx.x * blockDim.x + threadIdx.x;
    if (r >= ring_cap) return;
    const int64_t cur = ring_slot_id[r];
    if (cur < 0) return;
    for (int32_t i = 0; i < num_slots; ++i) {
        if (slots[i] == cur) {
            ring_slot_id[r] = -1;
            break;
        }
    }
}

template <typename DstT, int D>
__global__ void dequantize_slots_kernel(
    const uint8_t* __restrict__ cache,
    const int64_t* __restrict__ slots,
    int32_t num_slots,
    int32_t num_kv_heads,
    int32_t token_bytes,
    int32_t k_bits,
    int32_t v_bits,
    int32_t k_packed_dim,
    int32_t v_packed_dim,
    int32_t k_packed_off,
    int32_t v_packed_off,
    int32_t k_norm_off,
    int32_t v_norm_off,
    const float* __restrict__ k_cent,
    const float* __restrict__ v_cent,
    DstT* __restrict__ k_out,
    DstT* __restrict__ v_out)
{
    constexpr int EPT = D / 32;
    const int warp_id = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
    const int lane = threadIdx.x & 31;
    const int total_warps = num_slots * num_kv_heads;
    if (warp_id >= total_warps) return;

    const int s = warp_id / num_kv_heads;
    const int h = warp_id % num_kv_heads;
    const int64_t slot = slots[s];
    const uint8_t* rec = cache + slot * token_bytes;

    const uint8_t* kp = rec + k_packed_off + h * k_packed_dim;
    const uint8_t* vp = rec + v_packed_off + h * v_packed_dim;
    const float kn = __bfloat162float(reinterpret_cast<const __nv_bfloat16*>(rec + k_norm_off)[h]);
    const float vn = __bfloat162float(reinterpret_cast<const __nv_bfloat16*>(rec + v_norm_off)[h]);

    float kv[EPT], vv[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) {
        const int idx = lane * EPT + e;
        kv[e] = k_cent[unpack_elem_bits(kp, idx, k_bits)] * kn;
        vv[e] = v_cent[unpack_elem_bits(vp, idx, v_bits)] * vn;
    }
    warp_fwht<D>(kv, lane);
    warp_fwht<D>(vv, lane);

    const int64_t out_base = ((int64_t)s * num_kv_heads + h) * D + lane * EPT;
    #pragma unroll
    for (int e = 0; e < EPT; ++e) {
        k_out[out_base + e] = from_float<DstT>(kv[e]);
        v_out[out_base + e] = from_float<DstT>(vv[e]);
    }
}

// ---------------------------------------------------------------------------
// Fused Compressed-KV Decode / Chunked-Prefill Kernel with Logit Softcap,
// SWA, Causal Mask, Attention Sinks, D=64/128/256, K4V4/K3V5.
// ---------------------------------------------------------------------------

template <typename SrcQT, typename DstT, int D>
__global__ void fused_compressed_decode_softcap_kernel(
    const SrcQT* __restrict__ q_in,
    const uint8_t* __restrict__ cache,
    const int32_t* __restrict__ page_indices,
    const int32_t* __restrict__ page_indptr,
    const int32_t* __restrict__ last_page_len,
    int32_t batch_size,
    int32_t num_q_heads,
    int32_t num_kv_heads,
    int32_t page_size,
    int32_t token_bytes,
    int32_t k_bits,
    int32_t v_bits,
    int32_t k_packed_dim,
    int32_t v_packed_dim,
    int32_t k_packed_off,
    int32_t v_packed_off,
    int32_t k_norm_off,
    int32_t v_norm_off,
    const float* __restrict__ k_cent,
    const float* __restrict__ v_cent,
    float scale,
    float logit_softcap,
    int32_t sliding_window,
    const float* __restrict__ attn_sink,
    DstT* __restrict__ out_dst,
    float* __restrict__ lse_out)
{
    constexpr int EPT = D / 32;
    const int warp_id = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
    const int lane = threadIdx.x & 31;
    const int total_rows = batch_size * num_q_heads;
    if (warp_id >= total_rows) return;

    const int b = warp_id / num_q_heads;
    const int hq = warp_id % num_q_heads;
    const int gqa = num_q_heads / num_kv_heads;
    const int hkv = hq / gqa;

    // Load Q and transform to WHT domain
    const int64_t q_base = (int64_t)warp_id * D + lane * EPT;
    float qv[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) qv[e] = to_float(q_in[q_base + e]);
    warp_fwht<D>(qv, lane);
    #pragma unroll
    for (int e = 0; e < EPT; ++e) qv[e] *= scale;

    const int32_t p_begin = page_indptr[b];
    const int32_t p_end = page_indptr[b + 1];
    const int32_t n_pages = p_end - p_begin;
    const int32_t last_len = (n_pages > 0) ? last_page_len[b] : 0;
    const int32_t seq_len = (n_pages > 0) ? ((n_pages - 1) * page_size + last_len) : 0;
    const int32_t tok_start = (sliding_window > 0 && seq_len > sliding_window)
                            ? (seq_len - sliding_window) : 0;

    float m = -1e30f;
    float l = 0.0f;
    float acc[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) acc[e] = 0.0f;

    for (int32_t t = tok_start; t < seq_len; ++t) {
        const int32_t p_rel = t / page_size;
        const int32_t p_off = t % page_size;
        const int64_t slot = (int64_t)page_indices[p_begin + p_rel] * page_size + p_off;
        const uint8_t* rec = cache + slot * token_bytes;

        const uint8_t* kp = rec + k_packed_off + hkv * k_packed_dim;
        const float kn = __bfloat162float(reinterpret_cast<const __nv_bfloat16*>(rec + k_norm_off)[hkv]);

        float dot = 0.0f;
        #pragma unroll
        for (int e = 0; e < EPT; ++e) {
            const float kv = k_cent[unpack_elem_bits(kp, lane * EPT + e, k_bits)] * kn;
            dot += qv[e] * kv;
        }
        float score = warp_sum(dot);
        if (logit_softcap > 0.0f) {
            score = logit_softcap * tanhf(score / logit_softcap);
        }

        const float m_new = fmaxf(m, score);
        const float alpha = (l > 0.0f) ? expf(m - m_new) : 0.0f;
        const float beta = expf(score - m_new);

        const uint8_t* vp = rec + v_packed_off + hkv * v_packed_dim;
        const float vn = __bfloat162float(reinterpret_cast<const __nv_bfloat16*>(rec + v_norm_off)[hkv]);
        #pragma unroll
        for (int e = 0; e < EPT; ++e) {
            const float vv = v_cent[unpack_elem_bits(vp, lane * EPT + e, v_bits)] * vn;
            acc[e] = acc[e] * alpha + beta * vv;
        }
        l = l * alpha + beta;
        m = m_new;
    }

    if (attn_sink != nullptr) {
        const float s_val = attn_sink[hq];
        const float m_new = fmaxf(m, s_val);
        const float alpha = (l > 0.0f) ? expf(m - m_new) : 0.0f;
        const float beta = expf(s_val - m_new);
        #pragma unroll
        for (int e = 0; e < EPT; ++e) acc[e] *= alpha;
        l = l * alpha + beta;
        m = m_new;
    }

    const float inv_l = (l > 0.0f) ? (1.0f / l) : 0.0f;
    #pragma unroll
    for (int e = 0; e < EPT; ++e) acc[e] *= inv_l;

    warp_fwht<D>(acc, lane);
    #pragma unroll
    for (int e = 0; e < EPT; ++e) {
        out_dst[q_base + e] = from_float<DstT>(acc[e]);
    }
    if (lse_out != nullptr && lane == 0) {
        lse_out[warp_id] = (l > 0.0f) ? (m + logf(l)) : -1e30f;
    }
}

template <typename SrcQT, typename DstT, int D>
__global__ void fused_compressed_prefill_chunked_kernel(
    const SrcQT* __restrict__ q_in,
    const uint8_t* __restrict__ cache,
    const int32_t* __restrict__ page_indices,
    int32_t total_kv_len,
    int32_t cached_len,
    int32_t n_q,
    int32_t num_q_heads,
    int32_t num_kv_heads,
    int32_t page_size,
    int32_t token_bytes,
    int32_t k_bits,
    int32_t v_bits,
    int32_t k_packed_dim,
    int32_t v_packed_dim,
    int32_t k_packed_off,
    int32_t v_packed_off,
    int32_t k_norm_off,
    int32_t v_norm_off,
    const float* __restrict__ k_cent,
    const float* __restrict__ v_cent,
    float scale,
    float logit_softcap,
    int32_t sliding_window,
    const float* __restrict__ attn_sink,
    DstT* __restrict__ out_dst)
{
    constexpr int EPT = D / 32;
    const int warp_id = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
    const int lane = threadIdx.x & 31;
    const int total_rows = n_q * num_q_heads;
    if (warp_id >= total_rows) return;

    const int q_tok = warp_id / num_q_heads;
    const int hq = warp_id % num_q_heads;
    const int gqa = num_q_heads / num_kv_heads;
    const int hkv = hq / gqa;

    const int64_t q_base = (int64_t)warp_id * D + lane * EPT;
    float qv[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) qv[e] = to_float(q_in[q_base + e]);
    warp_fwht<D>(qv, lane);
    #pragma unroll
    for (int e = 0; e < EPT; ++e) qv[e] *= scale;

    int32_t seq_end = cached_len + q_tok + 1;
    if (seq_end > total_kv_len) seq_end = total_kv_len;
    const int32_t tok_start = (sliding_window > 0 && seq_end > sliding_window)
                            ? (seq_end - sliding_window) : 0;

    float m = -1e30f;
    float l = 0.0f;
    float acc[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) acc[e] = 0.0f;

    for (int32_t t = tok_start; t < seq_end; ++t) {
        const int32_t p_rel = t / page_size;
        const int32_t p_off = t % page_size;
        const int64_t slot = (int64_t)page_indices[p_rel] * page_size + p_off;
        const uint8_t* rec = cache + slot * token_bytes;

        const uint8_t* kp = rec + k_packed_off + hkv * k_packed_dim;
        const float kn = __bfloat162float(reinterpret_cast<const __nv_bfloat16*>(rec + k_norm_off)[hkv]);

        float dot = 0.0f;
        #pragma unroll
        for (int e = 0; e < EPT; ++e) {
            const float kv = k_cent[unpack_elem_bits(kp, lane * EPT + e, k_bits)] * kn;
            dot += qv[e] * kv;
        }
        float score = warp_sum(dot);
        if (logit_softcap > 0.0f) {
            score = logit_softcap * tanhf(score / logit_softcap);
        }

        const float m_new = fmaxf(m, score);
        const float alpha = (l > 0.0f) ? expf(m - m_new) : 0.0f;
        const float beta = expf(score - m_new);

        const uint8_t* vp = rec + v_packed_off + hkv * v_packed_dim;
        const float vn = __bfloat162float(reinterpret_cast<const __nv_bfloat16*>(rec + v_norm_off)[hkv]);
        #pragma unroll
        for (int e = 0; e < EPT; ++e) {
            const float vv = v_cent[unpack_elem_bits(vp, lane * EPT + e, v_bits)] * vn;
            acc[e] = acc[e] * alpha + beta * vv;
        }
        l = l * alpha + beta;
        m = m_new;
    }

    if (attn_sink != nullptr) {
        const float s_val = attn_sink[hq];
        const float m_new = fmaxf(m, s_val);
        const float alpha = (l > 0.0f) ? expf(m - m_new) : 0.0f;
        const float beta = expf(s_val - m_new);
        #pragma unroll
        for (int e = 0; e < EPT; ++e) acc[e] *= alpha;
        l = l * alpha + beta;
        m = m_new;
    }

    const float inv_l = (l > 0.0f) ? (1.0f / l) : 0.0f;
    #pragma unroll
    for (int e = 0; e < EPT; ++e) acc[e] *= inv_l;

    warp_fwht<D>(acc, lane);
    #pragma unroll
    for (int e = 0; e < EPT; ++e) {
        out_dst[q_base + e] = from_float<DstT>(acc[e]);
    }
}

// ---------------------------------------------------------------------------
// recent_s8 INT8 Ring Kernels (Sink + Recent tokens quantized to INT8, merged
// with libtkv.so compressed middle pages via exact 2-way online-softmax LSE).
// ---------------------------------------------------------------------------

template <int D>
__global__ void stage_recent_s8_ring_kernel(
    const __nv_bfloat16* __restrict__ k_bf16,
    const __nv_bfloat16* __restrict__ v_bf16,
    const int64_t* __restrict__ slot_mapping,
    int32_t num_tokens,
    int32_t num_kv_heads,
    int32_t sink_tokens,
    int32_t recent_cap,
    int8_t* __restrict__ ring_k,
    int8_t* __restrict__ ring_v,
    float* __restrict__ ring_ks,
    float* __restrict__ ring_vs,
    int64_t* __restrict__ ring_slot_id)
{
    constexpr int EPT = D / 32;
    const int warp_id = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
    const int lane = threadIdx.x & 31;
    const int total_warps = num_tokens * num_kv_heads;
    if (warp_id >= total_warps) return;

    const int t = warp_id / num_kv_heads;
    const int h = warp_id % num_kv_heads;
    // Skip middle tokens in a large prefill batch that would immediately be overwritten
    // by later tokens in the same batch (eliminates concurrent ring-slot write races).
    if (num_tokens > recent_cap && t >= sink_tokens && t < num_tokens - recent_cap) {
        return;
    }
    const int64_t slot = slot_mapping[t];
    if (slot < 0) return;

    const int32_t ring_idx = (slot < sink_tokens)
        ? (int32_t)slot
        : (sink_tokens + (int32_t)((slot - sink_tokens) % recent_cap));

    const int64_t in_base = ((int64_t)t * num_kv_heads + h) * D + lane * EPT;
    float kv[EPT], vv[EPT];
    float k_absmax = 0.0f, v_absmax = 0.0f;
    #pragma unroll
    for (int e = 0; e < EPT; ++e) {
        kv[e] = __bfloat162float(k_bf16[in_base + e]);
        vv[e] = __bfloat162float(v_bf16[in_base + e]);
        k_absmax = fmaxf(k_absmax, fabsf(kv[e]));
        v_absmax = fmaxf(v_absmax, fabsf(vv[e]));
    }
    k_absmax = warp_max(k_absmax);
    v_absmax = warp_max(v_absmax);

    const float ks = (k_absmax > 1e-8f) ? (k_absmax / 127.0f) : 1.0f;
    const float vs = (v_absmax > 1e-8f) ? (v_absmax / 127.0f) : 1.0f;
    const float inv_ks = 1.0f / ks;
    const float inv_vs = 1.0f / vs;

    const int64_t out_base = ((int64_t)ring_idx * num_kv_heads + h) * D + lane * EPT;
    #pragma unroll
    for (int e = 0; e < EPT; ++e) {
        int32_t qk = __float2int_rn(kv[e] * inv_ks);
        int32_t qv = __float2int_rn(vv[e] * inv_vs);
        qk = max(-127, min(127, qk));
        qv = max(-127, min(127, qv));
        ring_k[out_base + e] = (int8_t)qk;
        ring_v[out_base + e] = (int8_t)qv;
    }
    if (lane == 0) {
        ring_ks[(int64_t)ring_idx * num_kv_heads + h] = ks;
        ring_vs[(int64_t)ring_idx * num_kv_heads + h] = vs;
        if (h == 0) {
            ring_slot_id[ring_idx] = slot;
        }
    }
}

// Partition a contiguous sequence [0..seq_len-1] into:
//   - Middle compressed pages [sink_pages .. tail_page - 1] for libtkv.so
//   - Sink [0..sink_tokens-1] + Recent [tail_page * page_size .. seq_len-1] for INT8 ring
__global__ void build_mid_pages_for_ring_kernel(
    const int32_t* __restrict__ full_pidx,
    const int32_t* __restrict__ full_pind,
    const int32_t* __restrict__ full_lpl,
    int32_t batch_size,
    int32_t page_size,
    int32_t sink_pages,
    int32_t recent_pages,
    int32_t* __restrict__ mid_pidx,
    int32_t* __restrict__ mid_pind,
    int32_t* __restrict__ mid_lpl)
{
    if (threadIdx.x != 0) return;
    mid_pind[0] = 0;
    int32_t running = 0;
    for (int32_t b = 0; b < batch_size; ++b) {
        const int32_t p0 = full_pind[b];
        const int32_t n_pages = full_pind[b + 1] - p0;
        const int32_t mid_begin = sink_pages;
        const int32_t mid_end = n_pages - recent_pages;
        if (mid_end > mid_begin) {
            for (int32_t p = mid_begin; p < mid_end; ++p) {
                mid_pidx[running++] = full_pidx[p0 + p];
            }
            mid_lpl[b] = page_size;
        } else {
            // Keep at least 1 dummy page in mid_pidx? No, page_indptr[b+1] == running
            // (0 pages) is handled cleanly; set lpl = 0.
            mid_lpl[b] = 0;
        }
        mid_pind[b + 1] = running;
    }
    (void)full_lpl;
}

// Attend over INT8 sink + recent tokens and merge with libtkv.so's (out_mid_rot, lse_mid)
// via exact 2-way online-softmax LSE.
template <typename SrcQT, typename DstT, int D>
__global__ void attend_recent_s8_and_merge_kernel(
    const SrcQT* __restrict__ q_in,
    const __nv_bfloat16* __restrict__ out_mid_rot_bf16,
    const float* __restrict__ lse_mid,
    const int32_t* __restrict__ full_pidx,
    const int32_t* __restrict__ full_pind,
    const int32_t* __restrict__ full_lpl,
    const int32_t* __restrict__ mid_pind,
    const int8_t* __restrict__ ring_k,
    const int8_t* __restrict__ ring_v,
    const float* __restrict__ ring_ks,
    const float* __restrict__ ring_vs,
    const int64_t* __restrict__ ring_slot_id,
    int32_t batch_size,
    int32_t num_q_heads,
    int32_t num_kv_heads,
    int32_t page_size,
    int32_t sink_pages,
    int32_t recent_pages,
    int32_t sink_tokens,
    int32_t recent_cap,
    float scale,
    const float* __restrict__ attn_sink,
    DstT* __restrict__ out_dst)
{
    constexpr int EPT = D / 32;
    const int warp_id = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
    const int lane = threadIdx.x & 31;
    const int total_rows = batch_size * num_q_heads;
    if (warp_id >= total_rows) return;

    const int b = warp_id / num_q_heads;
    const int hq = warp_id % num_q_heads;
    const int gqa = num_q_heads / num_kv_heads;
    const int hkv = hq / gqa;

    const int64_t q_base = (int64_t)warp_id * D + lane * EPT;
    float qv[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) qv[e] = to_float(q_in[q_base + e]) * scale;

    const int32_t p0 = full_pind[b];
    const int32_t n_pages = full_pind[b + 1] - p0;
    const int32_t last_len = (n_pages > 0) ? full_lpl[b] : 0;
    const int32_t seq_len = (n_pages > 0) ? ((n_pages - 1) * page_size + last_len) : 0;

    const int32_t mid_pages = mid_pind[b + 1] - mid_pind[b];
    const int32_t mid_tok_begin = sink_pages * page_size;
    const int32_t mid_tok_end = (mid_pages > 0) ? ((n_pages - recent_pages) * page_size) : 0;

    float m_r = -1e30f;
    float l_r = 0.0f;
    float acc_r[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) acc_r[e] = 0.0f;

    auto attend_token = [&](int32_t t) {
        const int32_t p_rel = t / page_size;
        const int32_t p_off = t % page_size;
        const int64_t slot = (int64_t)full_pidx[p0 + p_rel] * page_size + p_off;
        const int32_t ring_idx = (slot < sink_tokens)
            ? (int32_t)slot
            : (sink_tokens + (int32_t)((slot - sink_tokens) % recent_cap));
        if (ring_slot_id[ring_idx] != slot) return;

        const float ks = ring_ks[(int64_t)ring_idx * num_kv_heads + hkv];
        const int64_t r_base = ((int64_t)ring_idx * num_kv_heads + hkv) * D + lane * EPT;
        float dot = 0.0f;
        #pragma unroll
        for (int e = 0; e < EPT; ++e) {
            dot += qv[e] * ((float)ring_k[r_base + e] * ks);
        }
        const float score = warp_sum(dot);
        const float m_new = fmaxf(m_r, score);
        const float alpha = (l_r > 0.0f) ? expf(m_r - m_new) : 0.0f;
        const float beta = expf(score - m_new);
        const float vs = ring_vs[(int64_t)ring_idx * num_kv_heads + hkv];
        #pragma unroll
        for (int e = 0; e < EPT; ++e) {
            acc_r[e] = acc_r[e] * alpha + beta * ((float)ring_v[r_base + e] * vs);
        }
        l_r = l_r * alpha + beta;
        m_r = m_new;
    };

    if (mid_pages > 0) {
        // Attend to sink tokens [0..mid_tok_begin-1] and recent tokens [mid_tok_end..seq_len-1]
        for (int32_t t = 0; t < mid_tok_begin && t < seq_len; ++t) attend_token(t);
        for (int32_t t = mid_tok_end; t < seq_len; ++t) attend_token(t);
    } else {
        // Entire sequence lives in INT8 ring
        for (int32_t t = 0; t < seq_len; ++t) attend_token(t);
    }

    if (attn_sink != nullptr && mid_pages == 0) {
        const float s_val = attn_sink[hq];
        const float m_new = fmaxf(m_r, s_val);
        const float alpha = (l_r > 0.0f) ? expf(m_r - m_new) : 0.0f;
        const float beta = expf(s_val - m_new);
        #pragma unroll
        for (int e = 0; e < EPT; ++e) acc_r[e] *= alpha;
        l_r = l_r * alpha + beta;
        m_r = m_new;
    }

    if (mid_pages == 0) {
        const float inv_l = (l_r > 0.0f) ? (1.0f / l_r) : 0.0f;
        #pragma unroll
        for (int e = 0; e < EPT; ++e) {
            out_dst[q_base + e] = from_float<DstT>(acc_r[e] * inv_l);
        }
        return;
    }

    // Inverse-FWHT libtkv's middle-pages output and merge via exact 2-way LSE
    float o_mid[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; ++e) {
        o_mid[e] = __bfloat162float(out_mid_rot_bf16[q_base + e]);
    }
    warp_fwht<D>(o_mid, lane);

    const float lse_m = lse_mid[warp_id];
    const float lse_r = (l_r > 0.0f) ? (m_r + logf(l_r)) : -1e30f;
    const float lse_max = fmaxf(lse_m, lse_r);
    const float w_m = expf(lse_m - lse_max);
    const float w_r = (l_r > 0.0f) ? expf(lse_r - lse_max) : 0.0f;
    const float inv_w = 1.0f / fmaxf(w_m + w_r, 1e-30f);
    const float inv_lr = (l_r > 0.0f) ? (1.0f / l_r) : 0.0f;

    #pragma unroll
    for (int e = 0; e < EPT; ++e) {
        const float o_r = acc_r[e] * inv_lr;
        const float merged = (w_m * o_mid[e] + w_r * o_r) * inv_w;
        out_dst[q_base + e] = from_float<DstT>(merged);
    }
}

}  // namespace

// ---------------------------------------------------------------------------
// Adapter implementation
// ---------------------------------------------------------------------------

Adapter::~Adapter() { destroy(); }

void Adapter::destroy()
{
    if (d_k_bf16_) { (void)cudaFree(d_k_bf16_); d_k_bf16_ = nullptr; }
    if (d_v_bf16_) { (void)cudaFree(d_v_bf16_); d_v_bf16_ = nullptr; }
    if (d_q_rot_bf16_) { (void)cudaFree(d_q_rot_bf16_); d_q_rot_bf16_ = nullptr; }
    if (d_out_rot_bf16_) { (void)cudaFree(d_out_rot_bf16_); d_out_rot_bf16_ = nullptr; }
    if (d_lse_mid_) { (void)cudaFree(d_lse_mid_); d_lse_mid_ = nullptr; }
    if (d_defrag_tmp_) { (void)cudaFree(d_defrag_tmp_); d_defrag_tmp_ = nullptr; }
    if (d_mid_pidx_) { (void)cudaFree(d_mid_pidx_); d_mid_pidx_ = nullptr; }
    if (d_mid_pind_) { (void)cudaFree(d_mid_pind_); d_mid_pind_ = nullptr; }
    if (d_mid_lpl_) { (void)cudaFree(d_mid_lpl_); d_mid_lpl_ = nullptr; }
    if (d_k_centroids_) { (void)cudaFree(d_k_centroids_); d_k_centroids_ = nullptr; }
    if (d_v_centroids_) { (void)cudaFree(d_v_centroids_); d_v_centroids_ = nullptr; }
    if (d_ring_k_) { (void)cudaFree(d_ring_k_); d_ring_k_ = nullptr; }
    if (d_ring_v_) { (void)cudaFree(d_ring_v_); d_ring_v_ = nullptr; }
    if (d_ring_ks_) { (void)cudaFree(d_ring_ks_); d_ring_ks_ = nullptr; }
    if (d_ring_vs_) { (void)cudaFree(d_ring_vs_); d_ring_vs_ = nullptr; }
    if (d_ring_slot_) { (void)cudaFree(d_ring_slot_); d_ring_slot_ = nullptr; }

    kv_scratch_elems_ = 0;
    q_scratch_elems_ = 0;
    defrag_tmp_bytes_ = 0;
    cap_mid_pages_ = 0;
    cap_mid_batch_ = 0;
    ring_cap_ = 0;

    if (cache_) { tkv_cache_destroy(cache_); cache_ = nullptr; }
    if (ctx_) { tkv_context_destroy(ctx_); ctx_ = nullptr; }
}

tkv_status_t Adapter::init_codebook_copies()
{
    const float* kc = lookup_centroids(cfg_.k_bits, cfg_.head_dim);
    const float* vc = lookup_centroids(cfg_.v_bits, cfg_.head_dim);
    if (!kc || !vc) return TKV_ERR_NOT_FOUND;
    const size_t k_bytes = (size_t)(1 << cfg_.k_bits) * sizeof(float);
    const size_t v_bytes = (size_t)(1 << cfg_.v_bits) * sizeof(float);
    if (cudaMalloc(&d_k_centroids_, k_bytes) != cudaSuccess) return TKV_ERR_CUDA;
    if (cudaMalloc(&d_v_centroids_, v_bytes) != cudaSuccess) return TKV_ERR_CUDA;
    if (cudaMemcpy(d_k_centroids_, kc, k_bytes, cudaMemcpyHostToDevice) != cudaSuccess) return TKV_ERR_CUDA;
    if (cudaMemcpy(d_v_centroids_, vc, v_bytes, cudaMemcpyHostToDevice) != cudaSuccess) return TKV_ERR_CUDA;
    return TKV_OK;
}

tkv_status_t Adapter::init(const Config& cfg)
{
    destroy();
    if (cfg.head_dim != 64 && cfg.head_dim != 128 && cfg.head_dim != 256) {
        return TKV_ERR_UNSUPPORTED;
    }
    if (cfg.num_kv_heads <= 0 || cfg.num_q_heads <= 0
        || cfg.num_q_heads % cfg.num_kv_heads != 0) {
        return TKV_ERR_INVALID_ARG;
    }
    const int32_t gqa = cfg.num_q_heads / cfg.num_kv_heads;
    if (gqa < 1 || gqa > 8) {
        return TKV_ERR_UNSUPPORTED;
    }
    cfg_ = cfg;

    tkv_config_t tkv_cfg{};
    tkv_cfg.num_q_heads = cfg.num_q_heads;
    tkv_cfg.num_kv_heads = cfg.num_kv_heads;
    tkv_cfg.head_dim = cfg.head_dim;
    tkv_cfg.k_bits = cfg.k_bits;
    tkv_cfg.v_bits = cfg.v_bits;
    tkv_cfg.page_size = cfg.page_size > 0 ? cfg.page_size : 16;
    tkv_cfg.sliding_window = cfg.sliding_window;
    tkv_cfg.device_id = cfg.device_id;
    tkv_cfg.compress_store_fatbin = cfg.compress_store_fatbin;
    tkv_cfg.decode_fatbin = cfg.decode_fatbin;
    tkv_cfg.k_scale_inv_host = cfg.k_scale_inv_host;
    tkv_cfg.v_scale_inv_host = cfg.v_scale_inv_host;

    tkv_status_t st = tkv_context_create(&tkv_cfg, &ctx_);
    if (st != TKV_OK) return st;

    st = tkv_context_get_layout(ctx_, &layout_);
    if (st != TKV_OK) { destroy(); return st; }

    st = init_codebook_copies();
    if (st != TKV_OK) { destroy(); return st; }

    const int64_t token_stride = layout_.total_bytes;
    const int64_t page_stride = (int64_t)tkv_cfg.page_size * token_stride;

    if (cfg.external_kv_buffer != nullptr) {
        const int64_t required = cfg.max_pages * page_stride;
        if (cfg.external_kv_bytes > 0 && cfg.external_kv_bytes < required) {
            destroy();
            return TKV_ERR_INVALID_ARG;
        }
        st = tkv_cache_wrap(
            ctx_, cfg.external_kv_buffer, cfg.max_pages,
            page_stride, token_stride, &cache_);
    } else {
        st = tkv_cache_create(ctx_, cfg.max_pages, &cache_);
    }
    if (st != TKV_OK) { destroy(); return st; }

    if (cfg_.recent_s8_window > 0) {
        const int32_t ps = tkv_cfg.page_size;
        const int32_t sinks = ((cfg_.recent_s8_sinks + ps - 1) / ps) * ps;
        // Ring holds sink_tokens + (recent_pages * ps) slots
        const int32_t recent_pages = (cfg_.recent_s8_window + ps - 1) / ps + 1;
        const int32_t recent_cap = recent_pages * ps;
        cfg_.recent_s8_sinks = sinks;
        ring_cap_ = sinks + recent_cap;
        const size_t kv_elems = (size_t)ring_cap_ * cfg_.num_kv_heads * cfg_.head_dim;
        const size_t s_elems = (size_t)ring_cap_ * cfg_.num_kv_heads;
        if (cudaMalloc(&d_ring_k_, kv_elems) != cudaSuccess
            || cudaMalloc(&d_ring_v_, kv_elems) != cudaSuccess
            || cudaMalloc(&d_ring_ks_, s_elems * sizeof(float)) != cudaSuccess
            || cudaMalloc(&d_ring_vs_, s_elems * sizeof(float)) != cudaSuccess
            || cudaMalloc(&d_ring_slot_, (size_t)ring_cap_ * sizeof(int64_t)) != cudaSuccess) {
            destroy();
            return TKV_ERR_CUDA;
        }
        std::vector<int64_t> neg1((size_t)ring_cap_, -1);
        (void)cudaMemcpy(d_ring_slot_, neg1.data(), (size_t)ring_cap_ * sizeof(int64_t),
                         cudaMemcpyHostToDevice);
    }

    return TKV_OK;
}

tkv_status_t Adapter::ensure_scratch(size_t need_kv_elems, size_t need_q_elems)
{
    if (need_kv_elems > kv_scratch_elems_) {
        if (d_k_bf16_) { (void)cudaFree(d_k_bf16_); d_k_bf16_ = nullptr; }
        if (d_v_bf16_) { (void)cudaFree(d_v_bf16_); d_v_bf16_ = nullptr; }
        if (cudaMalloc(&d_k_bf16_, need_kv_elems * sizeof(__nv_bfloat16)) != cudaSuccess)
            return TKV_ERR_CUDA;
        if (cudaMalloc(&d_v_bf16_, need_kv_elems * sizeof(__nv_bfloat16)) != cudaSuccess)
            return TKV_ERR_CUDA;
        kv_scratch_elems_ = need_kv_elems;
    }
    if (need_q_elems > q_scratch_elems_) {
        if (d_q_rot_bf16_) { (void)cudaFree(d_q_rot_bf16_); d_q_rot_bf16_ = nullptr; }
        if (d_out_rot_bf16_) { (void)cudaFree(d_out_rot_bf16_); d_out_rot_bf16_ = nullptr; }
        if (d_lse_mid_) { (void)cudaFree(d_lse_mid_); d_lse_mid_ = nullptr; }
        if (cudaMalloc(&d_q_rot_bf16_, need_q_elems * sizeof(__nv_bfloat16)) != cudaSuccess)
            return TKV_ERR_CUDA;
        if (cudaMalloc(&d_out_rot_bf16_, need_q_elems * sizeof(__nv_bfloat16)) != cudaSuccess)
            return TKV_ERR_CUDA;
        const size_t rows = std::max<size_t>(1, need_q_elems / (size_t)cfg_.head_dim);
        if (cudaMalloc(&d_lse_mid_, rows * sizeof(float)) != cudaSuccess)
            return TKV_ERR_CUDA;
        q_scratch_elems_ = need_q_elems;
    }
    return TKV_OK;
}

tkv_status_t Adapter::store_kv(
    const void* k_dev,
    const void* v_dev,
    Dtype kv_dtype,
    const int64_t* slot_mapping_dev,
    int32_t num_tokens,
    cudaStream_t stream)
{
    if (!is_initialized() || !k_dev || !v_dev || !slot_mapping_dev) {
        return TKV_ERR_INVALID_ARG;
    }
    if (num_tokens <= 0) return TKV_OK;

    const void* k_bf16 = k_dev;
    const void* v_bf16 = v_dev;

    if (kv_dtype != Dtype::BF16) {
        const int64_t n_elems = (int64_t)num_tokens * cfg_.num_kv_heads * cfg_.head_dim;
        tkv_status_t st = ensure_scratch((size_t)n_elems, 0);
        if (st != TKV_OK) return st;

        constexpr int kThreads = 256;
        const int blocks = (int)((n_elems + kThreads - 1) / kThreads);
        if (kv_dtype == Dtype::F16) {
            cast_to_bf16_kernel<__half><<<blocks, kThreads, 0, stream>>>(
                static_cast<const __half*>(k_dev),
                static_cast<__nv_bfloat16*>(d_k_bf16_), n_elems);
            cast_to_bf16_kernel<__half><<<blocks, kThreads, 0, stream>>>(
                static_cast<const __half*>(v_dev),
                static_cast<__nv_bfloat16*>(d_v_bf16_), n_elems);
        } else if (kv_dtype == Dtype::F32) {
            cast_to_bf16_kernel<float><<<blocks, kThreads, 0, stream>>>(
                static_cast<const float*>(k_dev),
                static_cast<__nv_bfloat16*>(d_k_bf16_), n_elems);
            cast_to_bf16_kernel<float><<<blocks, kThreads, 0, stream>>>(
                static_cast<const float*>(v_dev),
                static_cast<__nv_bfloat16*>(d_v_bf16_), n_elems);
        } else {
            return TKV_ERR_UNSUPPORTED;
        }
        if (cudaGetLastError() != cudaSuccess) return TKV_ERR_CUDA;
        k_bf16 = d_k_bf16_;
        v_bf16 = d_v_bf16_;
    }

    if (ring_cap_ > 0) {
        const int32_t total_warps = num_tokens * cfg_.num_kv_heads;
        constexpr int kWarpsPerBlock = 4;
        const int blocks = (total_warps + kWarpsPerBlock - 1) / kWarpsPerBlock;
        const int32_t recent_cap = ring_cap_ - cfg_.recent_s8_sinks;
        auto launch_ring = [&](auto tag) {
            constexpr int D = decltype(tag)::value;
            stage_recent_s8_ring_kernel<D><<<blocks, kWarpsPerBlock * 32, 0, stream>>>(
                static_cast<const __nv_bfloat16*>(k_bf16),
                static_cast<const __nv_bfloat16*>(v_bf16),
                slot_mapping_dev, num_tokens, cfg_.num_kv_heads,
                cfg_.recent_s8_sinks, recent_cap,
                d_ring_k_, d_ring_v_, d_ring_ks_, d_ring_vs_, d_ring_slot_);
        };
        if (cfg_.head_dim == 64) launch_ring(std::integral_constant<int, 64>{});
        else if (cfg_.head_dim == 128) launch_ring(std::integral_constant<int, 128>{});
        else if (cfg_.head_dim == 256) launch_ring(std::integral_constant<int, 256>{});
        if (cudaGetLastError() != cudaSuccess) return TKV_ERR_CUDA;
    }

    tkv_compress_store_args_t args{};
    args.key = k_bf16;
    args.value = v_bf16;
    args.slot_mapping = slot_mapping_dev;
    args.num_tokens = num_tokens;
    args.split_sides = 0;
    args.stream = static_cast<tkv_stream_t>(stream);
    return tkv_compress_store(ctx_, cache_, &args);
}

tkv_status_t Adapter::store_kv_bhnd(
    const void* k_dev,
    const void* v_dev,
    Dtype kv_dtype,
    const int64_t* slot_mapping_dev,
    int32_t batch_size,
    int32_t seq_len,
    cudaStream_t stream)
{
    if (!is_initialized() || !k_dev || !v_dev || !slot_mapping_dev) {
        return TKV_ERR_INVALID_ARG;
    }
    const int32_t num_tokens = batch_size * seq_len;
    if (num_tokens <= 0) return TKV_OK;

    const int64_t n_elems = (int64_t)num_tokens * cfg_.num_kv_heads * cfg_.head_dim;
    tkv_status_t st = ensure_scratch((size_t)n_elems, 0);
    if (st != TKV_OK) return st;

    constexpr int kThreads = 256;
    const int blocks = (int)((n_elems + kThreads - 1) / kThreads);
    switch (kv_dtype) {
    case Dtype::F16:
        bhnd_to_thnd_bf16_kernel<__half><<<blocks, kThreads, 0, stream>>>(
            static_cast<const __half*>(k_dev), static_cast<__nv_bfloat16*>(d_k_bf16_),
            batch_size, cfg_.num_kv_heads, seq_len, cfg_.head_dim);
        bhnd_to_thnd_bf16_kernel<__half><<<blocks, kThreads, 0, stream>>>(
            static_cast<const __half*>(v_dev), static_cast<__nv_bfloat16*>(d_v_bf16_),
            batch_size, cfg_.num_kv_heads, seq_len, cfg_.head_dim);
        break;
    case Dtype::F32:
        bhnd_to_thnd_bf16_kernel<float><<<blocks, kThreads, 0, stream>>>(
            static_cast<const float*>(k_dev), static_cast<__nv_bfloat16*>(d_k_bf16_),
            batch_size, cfg_.num_kv_heads, seq_len, cfg_.head_dim);
        bhnd_to_thnd_bf16_kernel<float><<<blocks, kThreads, 0, stream>>>(
            static_cast<const float*>(v_dev), static_cast<__nv_bfloat16*>(d_v_bf16_),
            batch_size, cfg_.num_kv_heads, seq_len, cfg_.head_dim);
        break;
    case Dtype::BF16:
        bhnd_to_thnd_bf16_kernel<__nv_bfloat16><<<blocks, kThreads, 0, stream>>>(
            static_cast<const __nv_bfloat16*>(k_dev), static_cast<__nv_bfloat16*>(d_k_bf16_),
            batch_size, cfg_.num_kv_heads, seq_len, cfg_.head_dim);
        bhnd_to_thnd_bf16_kernel<__nv_bfloat16><<<blocks, kThreads, 0, stream>>>(
            static_cast<const __nv_bfloat16*>(v_dev), static_cast<__nv_bfloat16*>(d_v_bf16_),
            batch_size, cfg_.num_kv_heads, seq_len, cfg_.head_dim);
        break;
    default:
        return TKV_ERR_UNSUPPORTED;
    }
    if (cudaGetLastError() != cudaSuccess) return TKV_ERR_CUDA;

    return store_kv(d_k_bf16_, d_v_bf16_, Dtype::BF16, slot_mapping_dev, num_tokens, stream);
}

tkv_status_t Adapter::copy_slots(
    const int64_t* src_slots_dev,
    const int64_t* dst_slots_dev,
    int32_t num_slots,
    cudaStream_t stream)
{
    if (!is_initialized() || !src_slots_dev || !dst_slots_dev) return TKV_ERR_INVALID_ARG;
    if (num_slots <= 0) return TKV_OK;
    auto* data = static_cast<uint8_t*>(tkv_cache_data(cache_));
    copy_compressed_slots_kernel<<<num_slots, 256, 0, stream>>>(
        data, data, src_slots_dev, dst_slots_dev, num_slots, layout_.total_bytes);
    return cudaGetLastError() == cudaSuccess ? TKV_OK : TKV_ERR_CUDA;
}

tkv_status_t Adapter::defrag_slots(
    const int64_t* src_slots_dev,
    const int64_t* dst_slots_dev,
    int32_t num_slots,
    cudaStream_t stream)
{
    if (!is_initialized() || !src_slots_dev || !dst_slots_dev) return TKV_ERR_INVALID_ARG;
    if (num_slots <= 0) return TKV_OK;
    const size_t need = (size_t)num_slots * (size_t)layout_.total_bytes;
    if (need > defrag_tmp_bytes_) {
        if (d_defrag_tmp_) { (void)cudaFree(d_defrag_tmp_); d_defrag_tmp_ = nullptr; }
        if (cudaMalloc(&d_defrag_tmp_, need) != cudaSuccess) return TKV_ERR_CUDA;
        defrag_tmp_bytes_ = need;
    }
    auto* data = static_cast<uint8_t*>(tkv_cache_data(cache_));
    gather_compressed_slots_to_tmp_kernel<<<num_slots, 256, 0, stream>>>(
        data, d_defrag_tmp_, src_slots_dev, num_slots, layout_.total_bytes);
    scatter_tmp_to_compressed_slots_kernel<<<num_slots, 256, 0, stream>>>(
        d_defrag_tmp_, data, dst_slots_dev, num_slots, layout_.total_bytes);
    return cudaGetLastError() == cudaSuccess ? TKV_OK : TKV_ERR_CUDA;
}

tkv_status_t Adapter::invalidate_slots(
    const int64_t* slots_dev,
    int32_t num_slots,
    cudaStream_t stream)
{
    if (!is_initialized() || !slots_dev) return TKV_ERR_INVALID_ARG;
    if (num_slots <= 0) return TKV_OK;
    auto* data = static_cast<uint8_t*>(tkv_cache_data(cache_));
    zero_compressed_slots_kernel<<<num_slots, 256, 0, stream>>>(
        data, slots_dev, num_slots, layout_.total_bytes);
    if (ring_cap_ > 0) {
        invalidate_ring_slots_kernel<<<(ring_cap_ + 63) / 64, 64, 0, stream>>>(
            d_ring_slot_, ring_cap_, slots_dev, num_slots);
    }
    return cudaGetLastError() == cudaSuccess ? TKV_OK : TKV_ERR_CUDA;
}

tkv_status_t Adapter::dequantize_slots(
    const int64_t* slots_dev,
    int32_t num_slots,
    void* k_out_dev,
    void* v_out_dev,
    Dtype out_dtype,
    cudaStream_t stream)
{
    if (!is_initialized() || !slots_dev || !k_out_dev || !v_out_dev) return TKV_ERR_INVALID_ARG;
    if (num_slots <= 0) return TKV_OK;
    const int32_t total_warps = num_slots * cfg_.num_kv_heads;
    constexpr int kWarpsPerBlock = 4;
    const int blocks = (total_warps + kWarpsPerBlock - 1) / kWarpsPerBlock;
    const auto* data = static_cast<const uint8_t*>(tkv_cache_data(cache_));

    auto dispatch = [&](auto d_tag) -> tkv_status_t {
        constexpr int D = decltype(d_tag)::value;
        switch (out_dtype) {
        case Dtype::F32:
            dequantize_slots_kernel<float, D><<<blocks, kWarpsPerBlock * 32, 0, stream>>>(
                data, slots_dev, num_slots, cfg_.num_kv_heads, layout_.total_bytes,
                cfg_.k_bits, cfg_.v_bits, layout_.k_packed_dim, layout_.v_packed_dim,
                layout_.k_packed_off, layout_.v_packed_off, layout_.k_norm_off, layout_.v_norm_off,
                d_k_centroids_, d_v_centroids_,
                static_cast<float*>(k_out_dev), static_cast<float*>(v_out_dev));
            break;
        case Dtype::F16:
            dequantize_slots_kernel<__half, D><<<blocks, kWarpsPerBlock * 32, 0, stream>>>(
                data, slots_dev, num_slots, cfg_.num_kv_heads, layout_.total_bytes,
                cfg_.k_bits, cfg_.v_bits, layout_.k_packed_dim, layout_.v_packed_dim,
                layout_.k_packed_off, layout_.v_packed_off, layout_.k_norm_off, layout_.v_norm_off,
                d_k_centroids_, d_v_centroids_,
                static_cast<__half*>(k_out_dev), static_cast<__half*>(v_out_dev));
            break;
        case Dtype::BF16:
            dequantize_slots_kernel<__nv_bfloat16, D><<<blocks, kWarpsPerBlock * 32, 0, stream>>>(
                data, slots_dev, num_slots, cfg_.num_kv_heads, layout_.total_bytes,
                cfg_.k_bits, cfg_.v_bits, layout_.k_packed_dim, layout_.v_packed_dim,
                layout_.k_packed_off, layout_.v_packed_off, layout_.k_norm_off, layout_.v_norm_off,
                d_k_centroids_, d_v_centroids_,
                static_cast<__nv_bfloat16*>(k_out_dev), static_cast<__nv_bfloat16*>(v_out_dev));
            break;
        }
        return cudaGetLastError() == cudaSuccess ? TKV_OK : TKV_ERR_CUDA;
    };
    if (cfg_.head_dim == 64) return dispatch(std::integral_constant<int, 64>{});
    if (cfg_.head_dim == 128) return dispatch(std::integral_constant<int, 128>{});
    if (cfg_.head_dim == 256) return dispatch(std::integral_constant<int, 256>{});
    return TKV_ERR_UNSUPPORTED;
}

tkv_status_t Adapter::decode(
    const void* q_dev,
    Dtype q_dtype,
    void* out_dev,
    Dtype out_dtype,
    const PagedBlockTable& table,
    float scale,
    cudaStream_t stream,
    int32_t num_splits)
{
    DecodeOptions opts{};
    opts.num_splits = num_splits;
    return decode_ex(q_dev, q_dtype, out_dev, out_dtype, table, scale, opts, stream);
}

tkv_status_t Adapter::decode_ex(
    const void* q_dev,
    Dtype q_dtype,
    void* out_dev,
    Dtype out_dtype,
    const PagedBlockTable& table,
    float scale,
    const DecodeOptions& opts,
    cudaStream_t stream)
{
    if (!is_initialized() || !q_dev || !out_dev || table.batch_size <= 0) {
        return TKV_ERR_INVALID_ARG;
    }

    const int32_t num_rows = table.batch_size * cfg_.num_q_heads;
    const int32_t sw = opts.sliding_window > 0 ? opts.sliding_window : cfg_.sliding_window;

    // Path A: Logit softcap (Gemma-2/3/4) -> fused compressed-KV softcap decode kernel
    if (opts.logit_softcap > 0.0f) {
        constexpr int kWarpsPerBlock = 4;
        const int blocks = (num_rows + kWarpsPerBlock - 1) / kWarpsPerBlock;
        const auto* data = static_cast<const uint8_t*>(tkv_cache_data(cache_));
        auto launch_sc = [&](auto d_tag) -> tkv_status_t {
            constexpr int D = decltype(d_tag)::value;
            auto launch_io = [&](auto q_tag, auto o_tag) {
                using QT = decltype(q_tag);
                using OT = decltype(o_tag);
                fused_compressed_decode_softcap_kernel<QT, OT, D>
                    <<<blocks, kWarpsPerBlock * 32, 0, stream>>>(
                        static_cast<const QT*>(q_dev), data,
                        table.page_indices, table.page_indptr, table.last_page_len,
                        table.batch_size, cfg_.num_q_heads, cfg_.num_kv_heads, cfg_.page_size,
                        layout_.total_bytes, cfg_.k_bits, cfg_.v_bits,
                        layout_.k_packed_dim, layout_.v_packed_dim,
                        layout_.k_packed_off, layout_.v_packed_off,
                        layout_.k_norm_off, layout_.v_norm_off,
                        d_k_centroids_, d_v_centroids_,
                        scale, opts.logit_softcap, sw, opts.attn_sink,
                        static_cast<OT*>(out_dev), opts.lse_out);
            };
            if (q_dtype == Dtype::F32 && out_dtype == Dtype::F32) launch_io(float{}, float{});
            else if (q_dtype == Dtype::F16 && out_dtype == Dtype::F16) launch_io(__half{}, __half{});
            else if (q_dtype == Dtype::BF16 && out_dtype == Dtype::BF16) launch_io(__nv_bfloat16{}, __nv_bfloat16{});
            else if (q_dtype == Dtype::F32 && out_dtype == Dtype::F16) launch_io(float{}, __half{});
            else if (q_dtype == Dtype::F16 && out_dtype == Dtype::F32) launch_io(__half{}, float{});
            else return TKV_ERR_UNSUPPORTED;
            return cudaGetLastError() == cudaSuccess ? TKV_OK : TKV_ERR_CUDA;
        };
        if (cfg_.head_dim == 64) return launch_sc(std::integral_constant<int, 64>{});
        if (cfg_.head_dim == 128) return launch_sc(std::integral_constant<int, 128>{});
        if (cfg_.head_dim == 256) return launch_sc(std::integral_constant<int, 256>{});
        return TKV_ERR_UNSUPPORTED;
    }

    const size_t q_elems = (size_t)num_rows * cfg_.head_dim;
    tkv_status_t st = ensure_scratch(0, q_elems);
    if (st != TKV_OK) return st;

    // Path B: recent_s8 ring enabled -> exact 2-way LSE merge of libtkv.so middle pages + INT8 ring
    if (ring_cap_ > 0 && sw == 0) {
        const int32_t max_pages_total = table.batch_size
            * std::max<int32_t>(1, (table.max_seq_len + cfg_.page_size - 1) / cfg_.page_size);
        if (max_pages_total > cap_mid_pages_) {
            if (d_mid_pidx_) (void)cudaFree(d_mid_pidx_);
            if (cudaMalloc(&d_mid_pidx_, (size_t)max_pages_total * sizeof(int32_t)) != cudaSuccess)
                return TKV_ERR_CUDA;
            cap_mid_pages_ = max_pages_total;
        }
        if (table.batch_size > cap_mid_batch_) {
            if (d_mid_pind_) (void)cudaFree(d_mid_pind_);
            if (d_mid_lpl_) (void)cudaFree(d_mid_lpl_);
            if (cudaMalloc(&d_mid_pind_, (size_t)(table.batch_size + 1) * sizeof(int32_t)) != cudaSuccess
                || cudaMalloc(&d_mid_lpl_, (size_t)table.batch_size * sizeof(int32_t)) != cudaSuccess)
                return TKV_ERR_CUDA;
            cap_mid_batch_ = table.batch_size;
        }
        const int32_t sink_pages = cfg_.recent_s8_sinks / cfg_.page_size;
        const int32_t recent_pages = (cfg_.recent_s8_window + cfg_.page_size - 1) / cfg_.page_size + 1;
        build_mid_pages_for_ring_kernel<<<1, 1, 0, stream>>>(
            table.page_indices, table.page_indptr, table.last_page_len,
            table.batch_size, cfg_.page_size, sink_pages, recent_pages,
            d_mid_pidx_, d_mid_pind_, d_mid_lpl_);

        if (launch_q_fwht(cfg_.head_dim, q_dev, q_dtype,
                          static_cast<__nv_bfloat16*>(d_q_rot_bf16_),
                          num_rows, scale, stream) != cudaSuccess) {
            return TKV_ERR_CUDA;
        }

        tkv_decode_args_t dec_args{};
        dec_args.q = d_q_rot_bf16_;
        dec_args.out = d_out_rot_bf16_;
        dec_args.page_indices = d_mid_pidx_;
        dec_args.page_indptr = d_mid_pind_;
        dec_args.last_page_len = d_mid_lpl_;
        dec_args.batch_size = table.batch_size;
        dec_args.max_seq_len = table.max_seq_len;
        dec_args.num_splits = opts.num_splits;
        dec_args.sliding_window = 0;
        dec_args.lse_out = d_lse_mid_;
        dec_args.attn_sink = opts.attn_sink;
        dec_args.stream = static_cast<tkv_stream_t>(stream);
        st = tkv_attn_decode(ctx_, cache_, &dec_args);
        if (st != TKV_OK) return st;

        constexpr int kWarpsPerBlock = 4;
        const int blocks = (num_rows + kWarpsPerBlock - 1) / kWarpsPerBlock;
        const int32_t recent_cap = ring_cap_ - cfg_.recent_s8_sinks;
        auto launch_merge = [&](auto d_tag) -> tkv_status_t {
            constexpr int D = decltype(d_tag)::value;
            if (q_dtype == Dtype::F32 && out_dtype == Dtype::F32) {
                attend_recent_s8_and_merge_kernel<float, float, D>
                    <<<blocks, kWarpsPerBlock * 32, 0, stream>>>(
                        static_cast<const float*>(q_dev),
                        static_cast<const __nv_bfloat16*>(d_out_rot_bf16_), d_lse_mid_,
                        table.page_indices, table.page_indptr, table.last_page_len, d_mid_pind_,
                        d_ring_k_, d_ring_v_, d_ring_ks_, d_ring_vs_, d_ring_slot_,
                        table.batch_size, cfg_.num_q_heads, cfg_.num_kv_heads, cfg_.page_size,
                        sink_pages, recent_pages, cfg_.recent_s8_sinks, recent_cap,
                        scale, opts.attn_sink, static_cast<float*>(out_dev));
            } else if (q_dtype == Dtype::F16 && out_dtype == Dtype::F16) {
                attend_recent_s8_and_merge_kernel<__half, __half, D>
                    <<<blocks, kWarpsPerBlock * 32, 0, stream>>>(
                        static_cast<const __half*>(q_dev),
                        static_cast<const __nv_bfloat16*>(d_out_rot_bf16_), d_lse_mid_,
                        table.page_indices, table.page_indptr, table.last_page_len, d_mid_pind_,
                        d_ring_k_, d_ring_v_, d_ring_ks_, d_ring_vs_, d_ring_slot_,
                        table.batch_size, cfg_.num_q_heads, cfg_.num_kv_heads, cfg_.page_size,
                        sink_pages, recent_pages, cfg_.recent_s8_sinks, recent_cap,
                        scale, opts.attn_sink, static_cast<__half*>(out_dev));
            } else {
                return TKV_ERR_UNSUPPORTED;
            }
            return cudaGetLastError() == cudaSuccess ? TKV_OK : TKV_ERR_CUDA;
        };
        if (cfg_.head_dim == 64) return launch_merge(std::integral_constant<int, 64>{});
        if (cfg_.head_dim == 128) return launch_merge(std::integral_constant<int, 128>{});
        if (cfg_.head_dim == 256) return launch_merge(std::integral_constant<int, 256>{});
        return TKV_ERR_UNSUPPORTED;
    }

    // Path C: Standard fast libtkv.so path (FWHT -> tkv_attn_decode -> iFWHT)
    if (launch_q_fwht(cfg_.head_dim, q_dev, q_dtype,
                      static_cast<__nv_bfloat16*>(d_q_rot_bf16_),
                      num_rows, scale, stream) != cudaSuccess) {
        return TKV_ERR_CUDA;
    }

    tkv_decode_args_t dec_args{};
    dec_args.q = d_q_rot_bf16_;
    dec_args.out = d_out_rot_bf16_;
    dec_args.page_indices = table.page_indices;
    dec_args.page_indptr = table.page_indptr;
    dec_args.last_page_len = table.last_page_len;
    dec_args.batch_size = table.batch_size;
    dec_args.max_seq_len = table.max_seq_len;
    dec_args.num_splits = opts.num_splits;
    dec_args.sliding_window = sw;
    dec_args.lse_out = opts.lse_out;
    dec_args.attn_sink = opts.attn_sink;
    dec_args.stream = static_cast<tkv_stream_t>(stream);
    st = tkv_attn_decode(ctx_, cache_, &dec_args);
    if (st != TKV_OK) return st;

    if (launch_out_ifwht(cfg_.head_dim,
                         static_cast<const __nv_bfloat16*>(d_out_rot_bf16_),
                         out_dev, out_dtype, num_rows, stream) != cudaSuccess) {
        return TKV_ERR_CUDA;
    }
    return TKV_OK;
}

tkv_status_t Adapter::decode_prerotated_bf16(
    const void* q_rot_bf16_dev,
    void* out_rot_bf16_dev,
    const PagedBlockTable& table,
    cudaStream_t stream,
    int32_t num_splits)
{
    if (!is_initialized() || !q_rot_bf16_dev || !out_rot_bf16_dev || table.batch_size <= 0) {
        return TKV_ERR_INVALID_ARG;
    }
    tkv_decode_args_t dec_args{};
    dec_args.q = q_rot_bf16_dev;
    dec_args.out = out_rot_bf16_dev;
    dec_args.page_indices = table.page_indices;
    dec_args.page_indptr = table.page_indptr;
    dec_args.last_page_len = table.last_page_len;
    dec_args.batch_size = table.batch_size;
    dec_args.max_seq_len = table.max_seq_len;
    dec_args.num_splits = num_splits;
    dec_args.sliding_window = cfg_.sliding_window;
    dec_args.stream = static_cast<tkv_stream_t>(stream);
    return tkv_attn_decode(ctx_, cache_, &dec_args);
}

tkv_status_t Adapter::prefill_chunked(
    const void* q_dev,
    Dtype q_dtype,
    void* out_dev,
    Dtype out_dtype,
    const int32_t* page_indices_dev,
    int32_t total_kv_len,
    int32_t cached_len,
    int32_t n_q,
    float scale,
    const DecodeOptions& opts,
    cudaStream_t stream)
{
    if (!is_initialized() || !q_dev || !out_dev || !page_indices_dev || n_q <= 0) {
        return TKV_ERR_INVALID_ARG;
    }
    const int32_t sw = opts.sliding_window > 0 ? opts.sliding_window : cfg_.sliding_window;
    const int32_t total_rows = n_q * cfg_.num_q_heads;
    constexpr int kWarpsPerBlock = 4;
    const int blocks = (total_rows + kWarpsPerBlock - 1) / kWarpsPerBlock;
    const auto* data = static_cast<const uint8_t*>(tkv_cache_data(cache_));

    auto launch_pf = [&](auto d_tag) -> tkv_status_t {
        constexpr int D = decltype(d_tag)::value;
        auto launch_io = [&](auto q_tag, auto o_tag) {
            using QT = decltype(q_tag);
            using OT = decltype(o_tag);
            fused_compressed_prefill_chunked_kernel<QT, OT, D>
                <<<blocks, kWarpsPerBlock * 32, 0, stream>>>(
                    static_cast<const QT*>(q_dev), data, page_indices_dev,
                    total_kv_len, cached_len, n_q,
                    cfg_.num_q_heads, cfg_.num_kv_heads, cfg_.page_size,
                    layout_.total_bytes, cfg_.k_bits, cfg_.v_bits,
                    layout_.k_packed_dim, layout_.v_packed_dim,
                    layout_.k_packed_off, layout_.v_packed_off,
                    layout_.k_norm_off, layout_.v_norm_off,
                    d_k_centroids_, d_v_centroids_,
                    scale, opts.logit_softcap, sw, opts.attn_sink,
                    static_cast<OT*>(out_dev));
        };
        if (q_dtype == Dtype::F32 && out_dtype == Dtype::F32) launch_io(float{}, float{});
        else if (q_dtype == Dtype::F16 && out_dtype == Dtype::F16) launch_io(__half{}, __half{});
        else if (q_dtype == Dtype::BF16 && out_dtype == Dtype::BF16) launch_io(__nv_bfloat16{}, __nv_bfloat16{});
        else return TKV_ERR_UNSUPPORTED;
        return cudaGetLastError() == cudaSuccess ? TKV_OK : TKV_ERR_CUDA;
    };
    if (cfg_.head_dim == 64) return launch_pf(std::integral_constant<int, 64>{});
    if (cfg_.head_dim == 128) return launch_pf(std::integral_constant<int, 128>{});
    if (cfg_.head_dim == 256) return launch_pf(std::integral_constant<int, 256>{});
    return TKV_ERR_UNSUPPORTED;
}

MemoryStats Adapter::memory_stats(int64_t num_tokens) const
{
    MemoryStats s{};
    s.num_tokens = num_tokens;
    const int64_t fp16_per_tok = 2LL * cfg_.num_kv_heads * cfg_.head_dim * 2LL;
    const int64_t tkv_per_tok = layout_.total_bytes;
    const int64_t code_per_tok = (int64_t)cfg_.num_kv_heads
                                 * (layout_.k_packed_dim + layout_.v_packed_dim);
    s.fp16_kv_bytes = fp16_per_tok * num_tokens;
    s.tkv_kv_bytes = tkv_per_tok * num_tokens;
    s.tkv_packed_code_bytes = code_per_tok * num_tokens;
    s.recent_s8_bytes = (ring_cap_ > 0)
        ? ((int64_t)ring_cap_ * cfg_.num_kv_heads * (2LL * cfg_.head_dim + 8LL)
           + (int64_t)ring_cap_ * 8LL)
        : 0;
    const int64_t total_tkv = s.tkv_kv_bytes + s.recent_s8_bytes;
    s.compression_ratio = total_tkv > 0 ? (double)s.fp16_kv_bytes / (double)total_tkv : 0.0;
    s.raw_code_compression_ratio =
        code_per_tok > 0 ? (double)fp16_per_tok / (double)code_per_tok : 0.0;
    return s;
}

// ---------------------------------------------------------------------------
// Multi-layer ggml-cuda hook implementation (dynamic multi-shape contexts,
// manifest/dir fatbin discovery, recent_s8 ring, multi-slot -np 4..16 GPU
// mask compaction, SWA wrap-around, logit_softcap, attn_sink, 100% CUDA-graph safe)
// ---------------------------------------------------------------------------

namespace {

// Fast path: single-sequence or page-aligned batched decode mask parser
__global__ void parse_ggml_mask_to_pages_kernel(
    const __half* __restrict__ mask_f16,
    int64_t mask_s3_elems,
    int32_t n_kv,
    int32_t batch_size,
    int32_t page_size,
    int32_t max_pages_per_seq,
    int32_t* __restrict__ page_indices,
    int32_t* __restrict__ page_indptr,
    int32_t* __restrict__ last_page_len)
{
    const int lane = threadIdx.x;
    if (lane == 0) page_indptr[0] = 0;
    int32_t running_pages = 0;
    for (int32_t b = 0; b < batch_size; ++b) {
        int32_t seq_len = n_kv;
        if (mask_f16 != nullptr) {
            const __half* row = mask_f16 + (int64_t)b * mask_s3_elems;
            int32_t local_last = -1;
            for (int32_t t = lane; t < n_kv; t += 32) {
                float m = __half2float(row[t]);
                if (m > -1e4f) local_last = t;
            }
            #pragma unroll
            for (int off = 16; off > 0; off >>= 1) {
                int32_t other = __shfl_xor_sync(0xffffffffu, local_last, off);
                if (other > local_last) local_last = other;
            }
            seq_len = local_last + 1;
            if (seq_len < 1) seq_len = 1;
        }
        const int32_t n_pages = (seq_len + page_size - 1) / page_size;
        const int32_t last_len = seq_len - (n_pages - 1) * page_size;
        for (int32_t p = lane; p < n_pages; p += 32) {
            page_indices[running_pages + p] = b * max_pages_per_seq + p;
        }
        running_pages += n_pages;
        if (lane == 0) {
            page_indptr[b + 1] = running_pages;
            last_page_len[b] = last_len;
        }
    }
}

// General multi-slot / masked / SWA-wrap path:
// Scans mask_f16[row, 0..n_kv-1] for each query row in 0..num_q_rows-1,
// compacts active compressed token records into a scratch tkv_cache_t*,
// and builds contiguous page_indices / page_indptr / last_page_len.
// Zero host syncs, 100% CUDA-graph-capturable, handles arbitrary seq_rm holes,
// seq_cp shared prefixes, SWA ring wrap-around, and -np 4..16 interleaved slots!
__global__ void scan_mask_build_compact_plan_kernel(
    const __half* __restrict__ mask_f16,
    int64_t mask_row_stride,
    int32_t n_kv,
    int32_t num_rows,
    int32_t page_size,
    int32_t max_pages_per_row,
    int32_t* __restrict__ active_slots,  // [num_rows, n_kv]
    int32_t* __restrict__ active_lens,   // [num_rows]
    int32_t* __restrict__ page_indices,
    int32_t* __restrict__ page_indptr,
    int32_t* __restrict__ last_page_len)
{
    if (threadIdx.x != 0) return;
    page_indptr[0] = 0;
    int32_t running_pages = 0;
    for (int32_t r = 0; r < num_rows; ++r) {
        const __half* row = mask_f16 ? (mask_f16 + (int64_t)r * mask_row_stride) : nullptr;
        int32_t* dst = active_slots + (int64_t)r * n_kv;
        int32_t cnt = 0;
        for (int32_t t = 0; t < n_kv; ++t) {
            if (!row || __half2float(row[t]) > -1e4f) {
                dst[cnt++] = t;
            }
        }
        if (cnt == 0) {
            dst[0] = 0;
            cnt = 1;
        }
        active_lens[r] = cnt;
        const int32_t n_pages = (cnt + page_size - 1) / page_size;
        const int32_t last_len = cnt - (n_pages - 1) * page_size;
        const int32_t row_base_page = r * max_pages_per_row;
        for (int32_t p = 0; p < n_pages; ++p) {
            page_indices[running_pages + p] = row_base_page + p;
        }
        running_pages += n_pages;
        page_indptr[r + 1] = running_pages;
        last_page_len[r] = last_len;
    }
}

__global__ void compact_active_compressed_records_kernel(
    const uint8_t* __restrict__ src_cache,
    uint8_t* __restrict__ scratch_cache,
    const int32_t* __restrict__ active_slots,
    const int32_t* __restrict__ active_lens,
    int32_t n_kv,
    int32_t num_rows,
    int32_t page_size,
    int32_t max_pages_per_row,
    int32_t token_bytes)
{
    const int32_t r = blockIdx.y;
    const int32_t idx = blockIdx.x;
    if (r >= num_rows) return;
    const int32_t len = active_lens[r];
    if (idx >= len) return;

    const int64_t src_slot = active_slots[(int64_t)r * n_kv + idx];
    const int64_t dst_slot = (int64_t)r * max_pages_per_row * page_size + idx;
    const uint8_t* src_p = src_cache + src_slot * token_bytes;
    uint8_t* dst_p = scratch_cache + dst_slot * token_bytes;
    for (int32_t b = threadIdx.x; b < token_bytes; b += blockDim.x) {
        dst_p[b] = src_p[b];
    }
}

__global__ void fill_iota_i64_kernel(int64_t* dst, int32_t n)
{
    int32_t i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) dst[i] = i;
}

template <typename SrcT>
__global__ void gather_slots_to_bf16_kernel(
    const SrcT* __restrict__ cache_buf,
    const int64_t* __restrict__ slots,
    __nv_bfloat16* __restrict__ out_bf16,
    int32_t n_tokens,
    int32_t row_elems)
{
    const int64_t total = (int64_t)n_tokens * row_elems;
    const int64_t idx = (int64_t)blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= total) return;
    const int32_t tok = (int32_t)(idx / row_elems);
    const int32_t col = (int32_t)(idx % row_elems);
    const int64_t slot = slots[tok];
    out_bf16[idx] = __float2bfloat16(to_float(cache_buf[slot * row_elems + col]));
}

struct PendingVWrite {
    int64_t kv_size = 0;
    int64_t n_tokens = 0;
    const int64_t* slot_ptr = nullptr;
    bool valid = false;
};

struct ContextKey {
    int32_t device_id;
    int32_t hq;
    int32_t hkv;
    int32_t d;
    int32_t k_bits;
    int32_t v_bits;

    bool operator==(const ContextKey& o) const {
        return device_id == o.device_id && hq == o.hq && hkv == o.hkv
            && d == o.d && k_bits == o.k_bits && v_bits == o.v_bits;
    }
};

struct ContextKeyHash {
    size_t operator()(const ContextKey& k) const {
        size_t h = (size_t)k.device_id;
        h = h * 1315423911u ^ (size_t)k.hq;
        h = h * 1315423911u ^ (size_t)k.hkv;
        h = h * 1315423911u ^ (size_t)k.d;
        h = h * 1315423911u ^ (size_t)(k.k_bits * 16 + k.v_bits);
        return h;
    }
};

struct ShapeContext {
    tkv_context_t* ctx = nullptr;
    tkv_layout_t layout{};
    float* d_k_cent = nullptr;
    float* d_v_cent = nullptr;
    // Scratch cache for general multi-slot / masked compaction
    tkv_cache_t* compact_cache = nullptr;
    int64_t compact_cap_pages = 0;

    ~ShapeContext() {
        if (compact_cache) tkv_cache_destroy(compact_cache);
        if (d_k_cent) cudaFree(d_k_cent);
        if (d_v_cent) cudaFree(d_v_cent);
        if (ctx) tkv_context_destroy(ctx);
    }
};

struct LayerEntry {
    tkv_cache_t* cache = nullptr;
    ShapeContext* sctx = nullptr;
    int32_t layer_idx = 0;
    // Optional per-layer recent_s8 INT8 ring
    int8_t* d_ring_k = nullptr;
    int8_t* d_ring_v = nullptr;
    float* d_ring_ks = nullptr;
    float* d_ring_vs = nullptr;
    int64_t* d_ring_slot = nullptr;
    int32_t ring_cap = 0;

    ~LayerEntry() {
        if (d_ring_k) cudaFree(d_ring_k);
        if (d_ring_v) cudaFree(d_ring_v);
        if (d_ring_ks) cudaFree(d_ring_ks);
        if (d_ring_vs) cudaFree(d_ring_vs);
        if (d_ring_slot) cudaFree(d_ring_slot);
        if (cache) tkv_cache_destroy(cache);
    }
};

static bool file_exists(const std::string& p)
{
    std::ifstream f(p);
    return f.good();
}

struct LayerRegistry {
    static constexpr int32_t kPageSize = 16;
    static constexpr int32_t kSinkTokens = 16;
    static constexpr int32_t kDefaultRecentWindow = 128;  // matches tkv_plan_ring auto wide default

    std::mutex mu;
    bool env_parsed = false;
    bool enabled = false;
    int32_t k_bits = 4;
    int32_t v_bits = 4;
    int32_t recent_window = kDefaultRecentWindow;
    bool use_recent_s8 = false;
    bool logged_vram = false;

    tkv_manifest_t* manifest = nullptr;
    tkv_calibration_t* calib = nullptr;
    std::string fatbin_dir;

    std::unordered_map<ContextKey, ShapeContext*, ContextKeyHash> contexts;
    std::unordered_map<const void*, LayerEntry*> layers;
    std::unordered_map<const void*, PendingVWrite> pending_v;
    int64_t total_tkv_bytes = 0;
    int64_t total_ring_bytes = 0;
    int64_t total_fp16_bytes = 0;

    // Shared pre-allocated scratch (avoids cudaMalloc during CUDA graph capture)
    void* d_k_bf16 = nullptr;
    void* d_v_bf16 = nullptr;
    size_t kv_scratch_elems = 0;

    void* d_q_rot_bf16 = nullptr;
    void* d_out_rot_bf16 = nullptr;
    float* d_lse_mid = nullptr;
    size_t q_scratch_elems = 0;

    int32_t* d_pidx = nullptr;
    int32_t* d_pind = nullptr;
    int32_t* d_lpl = nullptr;
    int32_t* d_mid_pidx = nullptr;
    int32_t* d_mid_pind = nullptr;
    int32_t* d_mid_lpl = nullptr;
    int32_t cap_pages = 0;
    int32_t cap_batch = 0;

    int32_t* d_active_slots = nullptr;
    int32_t* d_active_lens = nullptr;
    size_t cap_active_slots = 0;
    int32_t cap_active_rows = 0;

    int64_t* d_slots_fallback = nullptr;
    int32_t cap_slots_fallback = 0;

    ~LayerRegistry()
    {
        for (auto& kv : layers) delete kv.second;
        layers.clear();
        for (auto& kv : contexts) delete kv.second;
        contexts.clear();
        if (manifest) tkv_manifest_destroy(manifest);
        if (calib) tkv_calibration_destroy(calib);
        if (d_k_bf16) cudaFree(d_k_bf16);
        if (d_v_bf16) cudaFree(d_v_bf16);
        if (d_q_rot_bf16) cudaFree(d_q_rot_bf16);
        if (d_out_rot_bf16) cudaFree(d_out_rot_bf16);
        if (d_lse_mid) cudaFree(d_lse_mid);
        if (d_pidx) cudaFree(d_pidx);
        if (d_pind) cudaFree(d_pind);
        if (d_lpl) cudaFree(d_lpl);
        if (d_mid_pidx) cudaFree(d_mid_pidx);
        if (d_mid_pind) cudaFree(d_mid_pind);
        if (d_mid_lpl) cudaFree(d_mid_lpl);
        if (d_active_slots) cudaFree(d_active_slots);
        if (d_active_lens) cudaFree(d_active_lens);
        if (d_slots_fallback) cudaFree(d_slots_fallback);
    }

    void parse_env_once()
    {
        if (env_parsed) return;
        env_parsed = true;
        const char* env_on = std::getenv("GGML_CUDA_TKV");
        const char* env_mode = std::getenv("TKV_MODE");
        enabled = (env_on != nullptr && env_on[0] != '\0' && env_on[0] != '0')
               || (env_mode != nullptr && env_mode[0] != '\0');
        if (!enabled) return;

        if (env_mode != nullptr) {
            std::string m(env_mode);
            if (m == "k3v5" || m == "K3V5") {
                k_bits = 3; v_bits = 5;
            } else if (m == "k3v5_s8" || m == "K3V5_S8") {
                k_bits = 3; v_bits = 5; use_recent_s8 = true;
            } else if (m == "k4v4_s8" || m == "K4V4_S8" || m == "recent_s8") {
                k_bits = 4; v_bits = 4; use_recent_s8 = true;
            } else {
                k_bits = 4; v_bits = 4;
            }
        }
        if (const char* s8 = std::getenv("TKV_RECENT_S8"); s8 && s8[0] == '1') {
            use_recent_s8 = true;
        }
        if (const char* rw = std::getenv("TKV_RECENT_WINDOW"); rw && rw[0]) {
            int32_t v = std::atoi(rw);
            if (v >= kPageSize && v <= 1024) recent_window = v;
        }
        if (const char* mpath = std::getenv("TKV_MANIFEST"); mpath && mpath[0]) {
            (void)tkv_manifest_open(mpath, nullptr, &manifest);
        }
        if (const char* fdir = std::getenv("TKV_FATBIN_DIR"); fdir && fdir[0]) {
            fatbin_dir = fdir;
            if (!manifest) {
                std::string cand = fatbin_dir + "/manifest.json";
                if (file_exists(cand)) (void)tkv_manifest_open(cand.c_str(), fatbin_dir.c_str(), &manifest);
            }
        }
        if (const char* cpath = std::getenv("TKV_CALIB_JSON"); cpath && cpath[0]) {
            (void)tkv_calibration_load(cpath, &calib);
        }
    }

    bool is_enabled()
    {
        if (!env_parsed) {
            std::lock_guard<std::mutex> lk(mu);
            parse_env_once();
        }
        return enabled;
    }

    bool resolve_fatbins(int32_t d, int32_t hkv, int32_t gqa,
                         std::string& out_cs, std::string& out_dec)
    {
        // 1. Explicit env vars (single-shape override)
        const char* env_cs = std::getenv("TKV_CS_FATBIN");
        const char* env_dec = std::getenv("TKV_DEC_FATBIN");
        if (env_cs && env_cs[0] && env_dec && env_dec[0]) {
            out_cs = env_cs;
            out_dec = env_dec;
            return true;
        }
        // 2. Manifest lookup
        if (manifest) {
            char cs_buf[1024], dec_buf[1024];
            char cs_key[128], dec_key[128];
            std::snprintf(cs_key, sizeof(cs_key), "compress_store:d%d_k%d_v%d_h%d",
                          d, k_bits, v_bits, hkv);
            std::snprintf(dec_key, sizeof(dec_key), "decode:d%d_k%d_v%d_gqa%d",
                          d, k_bits, v_bits, gqa);
            if (tkv_manifest_resolve(manifest, cs_key, cs_buf, sizeof(cs_buf)) == TKV_OK
                && tkv_manifest_resolve(manifest, dec_key, dec_buf, sizeof(dec_buf)) == TKV_OK) {
                out_cs = cs_buf;
                out_dec = dec_buf;
                return true;
            }
        }
        // 3. Fatbin dir convention
        if (!fatbin_dir.empty()) {
            char cs_name[128], dec_name[128];
            std::snprintf(cs_name, sizeof(cs_name), "/cs_k%dv%d_d%d_h%d.fatbin",
                          k_bits, v_bits, d, hkv);
            std::snprintf(dec_name, sizeof(dec_name), "/decode_k%dv%d_d%d_gqa%d.fatbin",
                          k_bits, v_bits, d, gqa);
            std::string p_cs = fatbin_dir + cs_name;
            std::string p_dec = fatbin_dir + dec_name;
            if (file_exists(p_cs) && file_exists(p_dec)) {
                out_cs = p_cs;
                out_dec = p_dec;
                return true;
            }
        }
        return false;
    }

    bool ensure_kv_scratch(size_t need_elems)
    {
        if (need_elems <= kv_scratch_elems) return true;
        if (d_k_bf16) cudaFree(d_k_bf16);
        if (d_v_bf16) cudaFree(d_v_bf16);
        if (cudaMalloc(&d_k_bf16, need_elems * sizeof(__nv_bfloat16)) != cudaSuccess) return false;
        if (cudaMalloc(&d_v_bf16, need_elems * sizeof(__nv_bfloat16)) != cudaSuccess) return false;
        kv_scratch_elems = need_elems;
        return true;
    }

    bool ensure_q_scratch(size_t need_elems, int32_t head_dim)
    {
        if (need_elems <= q_scratch_elems) return true;
        if (d_q_rot_bf16) cudaFree(d_q_rot_bf16);
        if (d_out_rot_bf16) cudaFree(d_out_rot_bf16);
        if (d_lse_mid) cudaFree(d_lse_mid);
        if (cudaMalloc(&d_q_rot_bf16, need_elems * sizeof(__nv_bfloat16)) != cudaSuccess) return false;
        if (cudaMalloc(&d_out_rot_bf16, need_elems * sizeof(__nv_bfloat16)) != cudaSuccess) return false;
        const size_t rows = std::max<size_t>(1, need_elems / (size_t)head_dim);
        if (cudaMalloc(&d_lse_mid, rows * sizeof(float)) != cudaSuccess) return false;
        q_scratch_elems = need_elems;
        return true;
    }

    bool ensure_page_tables(int32_t need_pages, int32_t need_batch)
    {
        if (need_pages > cap_pages) {
            if (d_pidx) cudaFree(d_pidx);
            if (d_mid_pidx) cudaFree(d_mid_pidx);
            if (cudaMalloc(&d_pidx, (size_t)need_pages * sizeof(int32_t)) != cudaSuccess) return false;
            if (cudaMalloc(&d_mid_pidx, (size_t)need_pages * sizeof(int32_t)) != cudaSuccess) return false;
            cap_pages = need_pages;
        }
        if (need_batch > cap_batch) {
            if (d_pind) cudaFree(d_pind);
            if (d_lpl) cudaFree(d_lpl);
            if (d_mid_pind) cudaFree(d_mid_pind);
            if (d_mid_lpl) cudaFree(d_mid_lpl);
            if (cudaMalloc(&d_pind, (size_t)(need_batch + 1) * sizeof(int32_t)) != cudaSuccess) return false;
            if (cudaMalloc(&d_lpl, (size_t)need_batch * sizeof(int32_t)) != cudaSuccess) return false;
            if (cudaMalloc(&d_mid_pind, (size_t)(need_batch + 1) * sizeof(int32_t)) != cudaSuccess) return false;
            if (cudaMalloc(&d_mid_lpl, (size_t)need_batch * sizeof(int32_t)) != cudaSuccess) return false;
            cap_batch = need_batch;
        }
        return true;
    }

    bool ensure_compact_scratch(ShapeContext* sctx, int32_t num_rows, int32_t n_kv,
                                int32_t max_pages_per_row, cudaStream_t stream)
    {
        const size_t need_slots = (size_t)num_rows * (size_t)n_kv;
        const int64_t need_pages = (int64_t)num_rows * (int64_t)max_pages_per_row;
        if (need_slots <= cap_active_slots && num_rows <= cap_active_rows
            && sctx->compact_cache != nullptr && need_pages <= sctx->compact_cap_pages) {
            return true;
        }
        cudaStreamCaptureStatus cap = cudaStreamCaptureStatusNone;
        if (stream && cudaStreamIsCapturing(stream, &cap) == cudaSuccess
            && cap != cudaStreamCaptureStatusNone) {
            return false;
        }
        if (need_slots > cap_active_slots) {
            if (d_active_slots) cudaFree(d_active_slots);
            if (cudaMalloc(&d_active_slots, need_slots * sizeof(int32_t)) != cudaSuccess) return false;
            cap_active_slots = need_slots;
        }
        if (num_rows > cap_active_rows) {
            if (d_active_lens) cudaFree(d_active_lens);
            if (cudaMalloc(&d_active_lens, (size_t)num_rows * sizeof(int32_t)) != cudaSuccess) return false;
            cap_active_rows = num_rows;
        }
        if (!sctx->compact_cache || need_pages > sctx->compact_cap_pages) {
            if (sctx->compact_cache) tkv_cache_destroy(sctx->compact_cache);
            sctx->compact_cache = nullptr;
            const int64_t alloc_pages = std::max<int64_t>(need_pages, 1024);
            if (tkv_cache_create(sctx->ctx, alloc_pages, &sctx->compact_cache) != TKV_OK) {
                return false;
            }
            sctx->compact_cap_pages = alloc_pages;
        }
        return true;
    }

    ShapeContext* get_or_create_context(
        int32_t device_id, int32_t hq, int32_t hkv, int32_t d, cudaStream_t stream)
    {
        if (d != 64 && d != 128 && d != 256) return nullptr;
        if (hkv <= 0 || hq <= 0 || hq % hkv != 0) return nullptr;
        const int32_t gqa = hq / hkv;
        if (gqa < 1 || gqa > 8) return nullptr;

        ContextKey key{device_id, hq, hkv, d, k_bits, v_bits};
        auto it = contexts.find(key);
        if (it != contexts.end()) return it->second;

        cudaStreamCaptureStatus cap = cudaStreamCaptureStatusNone;
        if (stream && cudaStreamIsCapturing(stream, &cap) == cudaSuccess
            && cap != cudaStreamCaptureStatusNone) {
            return nullptr;
        }

        std::string cs_fb, dec_fb;
        if (!resolve_fatbins(d, hkv, gqa, cs_fb, dec_fb)) return nullptr;

        auto* sc = new ShapeContext();
        tkv_config_t cfg{};
        cfg.num_q_heads = hq;
        cfg.num_kv_heads = hkv;
        cfg.head_dim = d;
        cfg.k_bits = k_bits;
        cfg.v_bits = v_bits;
        cfg.page_size = kPageSize;
        cfg.sliding_window = 0;
        cfg.device_id = device_id;
        cfg.compress_store_fatbin = cs_fb.c_str();
        cfg.decode_fatbin = dec_fb.c_str();

        if (tkv_context_create(&cfg, &sc->ctx) != TKV_OK) {
            std::fprintf(stderr, "[ggml-cuda-tkv] tkv_context_create failed (D=%d Hq=%d Hkv=%d K%dV%d): %s\n",
                         d, hq, hkv, k_bits, v_bits, tkv_last_error());
            delete sc;
            return nullptr;
        }
        if (tkv_context_get_layout(sc->ctx, &sc->layout) != TKV_OK) {
            delete sc;
            return nullptr;
        }
        const float* kc = lookup_centroids(k_bits, d);
        const float* vc = lookup_centroids(v_bits, d);
        if (kc && vc) {
            const size_t kb = (size_t)(1 << k_bits) * sizeof(float);
            const size_t vb = (size_t)(1 << v_bits) * sizeof(float);
            (void)cudaMalloc(&sc->d_k_cent, kb);
            (void)cudaMalloc(&sc->d_v_cent, vb);
            (void)cudaMemcpy(sc->d_k_cent, kc, kb, cudaMemcpyHostToDevice);
            (void)cudaMemcpy(sc->d_v_cent, vc, vb, cudaMemcpyHostToDevice);
        }

        // Pre-allocate generous shared scratch so CUDA graph capture never cudaMallocs
        ensure_kv_scratch((size_t)4096 * hkv * d);
        ensure_q_scratch((size_t)32 * hq * d, d);
        ensure_page_tables(4096, 32);

        contexts[key] = sc;
        return sc;
    }

    LayerEntry* get_or_create_layer(
        const void* k_buf, int64_t kv_size, ShapeContext* sctx,
        int32_t hkv, int32_t d, cudaStream_t stream)
    {
        auto it = layers.find(k_buf);
        if (it != layers.end()) return it->second;

        cudaStreamCaptureStatus cap = cudaStreamCaptureStatusNone;
        if (stream && cudaStreamIsCapturing(stream, &cap) == cudaSuccess
            && cap != cudaStreamCaptureStatusNone) {
            return nullptr;
        }
        const int64_t num_pages = std::max<int64_t>(1, (kv_size + kPageSize - 1) / kPageSize);
        auto* le = new LayerEntry();
        le->sctx = sctx;
        le->layer_idx = (int32_t)layers.size();
        if (tkv_cache_create(sctx->ctx, num_pages, &le->cache) != TKV_OK) {
            std::fprintf(stderr, "[ggml-cuda-tkv] tkv_cache_create failed: %s\n", tkv_last_error());
            delete le;
            return nullptr;
        }

        if (use_recent_s8) {
            const int32_t recent_pages = (recent_window + kPageSize - 1) / kPageSize + 1;
            le->ring_cap = kSinkTokens + recent_pages * kPageSize;
            const size_t kv_elems = (size_t)le->ring_cap * hkv * d;
            const size_t s_elems = (size_t)le->ring_cap * hkv;
            if (cudaMalloc(&le->d_ring_k, kv_elems) == cudaSuccess
                && cudaMalloc(&le->d_ring_v, kv_elems) == cudaSuccess
                && cudaMalloc(&le->d_ring_ks, s_elems * sizeof(float)) == cudaSuccess
                && cudaMalloc(&le->d_ring_vs, s_elems * sizeof(float)) == cudaSuccess
                && cudaMalloc(&le->d_ring_slot, (size_t)le->ring_cap * sizeof(int64_t)) == cudaSuccess) {
                std::vector<int64_t> neg1((size_t)le->ring_cap, -1);
                (void)cudaMemcpy(le->d_ring_slot, neg1.data(),
                                 (size_t)le->ring_cap * sizeof(int64_t), cudaMemcpyHostToDevice);
                total_ring_bytes += (int64_t)(2 * kv_elems + 2 * s_elems * sizeof(float)
                                              + (size_t)le->ring_cap * sizeof(int64_t));
            } else {
                le->ring_cap = 0;
            }
        }

        layers[k_buf] = le;
        total_tkv_bytes += num_pages * kPageSize * (int64_t)sctx->layout.total_bytes;
        total_fp16_bytes += num_pages * kPageSize * (int64_t)(2 * hkv * d * 2);
        return le;
    }
};

static LayerRegistry& registry()
{
    static LayerRegistry reg;
    return reg;
}

}  // namespace

void ggml_hook_on_set_rows(
    int32_t device_id,
    const void* dst_buf,
    int64_t dst_ne0,
    int64_t dst_ne1,
    const void* src0_data,
    Dtype src0_dtype,
    int64_t n_tokens,
    size_t src0_nb1,
    const void* slot_ptr,
    bool slot_is_i64,
    cudaStream_t stream)
{
    (void)device_id;
    (void)src0_data;
    (void)stream;
    auto& reg = registry();
    if (!reg.is_enabled()) return;
    if (!slot_is_i64 || dst_ne0 <= 0 || n_tokens <= 0) return;
    const size_t elem_sz = (src0_dtype == Dtype::F32) ? 4 : 2;
    if (src0_nb1 != (size_t)dst_ne0 * elem_sz) return;

    std::lock_guard<std::mutex> lk(reg.mu);
    auto& pw = reg.pending_v[dst_buf];
    pw.kv_size = dst_ne1;
    pw.n_tokens = n_tokens;
    pw.slot_ptr = static_cast<const int64_t*>(slot_ptr);
    pw.valid = true;
}

bool ggml_hook_try_flash_attn_decode(
    int32_t device_id,
    const void* q_data,
    Dtype q_dtype,
    const void* k_data,
    Dtype k_dtype,
    const void* v_data,
    Dtype v_dtype,
    const void* mask_f16_data,
    int64_t mask_s1_elems,
    int64_t mask_s3_elems,
    void* dst_data,
    Dtype dst_dtype,
    int32_t head_dim,
    int32_t n_q,
    int32_t num_q_heads,
    int32_t num_kv_heads,
    int32_t n_kv,
    int32_t batch_size,
    float scale,
    float max_bias,
    float logit_softcap,
    const float* sinks_f32,
    cudaStream_t stream)
{
    auto& reg = registry();
    if (!reg.is_enabled()) return false;
    if (max_bias != 0.0f) return false;
    if (head_dim != 64 && head_dim != 128 && head_dim != 256) return false;
    if (num_kv_heads <= 0 || num_q_heads <= 0 || num_q_heads % num_kv_heads != 0) return false;

    std::lock_guard<std::mutex> lk(reg.mu);
    ShapeContext* sctx = reg.get_or_create_context(device_id, num_q_heads, num_kv_heads, head_dim, stream);
    if (!sctx) return false;

    // Step 0: Incrementally compress-store pending KV writes from set_rows (prefill OR decode)
    auto pv_it = reg.pending_v.find(v_data);
    if (pv_it != reg.pending_v.end() && pv_it->second.valid
        && (k_dtype == Dtype::F16 || k_dtype == Dtype::BF16 || k_dtype == Dtype::F32)
        && k_dtype == v_dtype) {
        const PendingVWrite pw = pv_it->second;
        pv_it->second.valid = false;
        LayerEntry* le = reg.get_or_create_layer(k_data, pw.kv_size, sctx, num_kv_heads, head_dim, stream);
        if (le != nullptr && pw.n_tokens > 0) {
            const int32_t row_elems = num_kv_heads * head_dim;
            const int64_t n_elems = pw.n_tokens * row_elems;
            if (reg.ensure_kv_scratch((size_t)n_elems)) {
                constexpr int kThreads = 256;
                const int blocks = (int)((n_elems + kThreads - 1) / kThreads);
                if (k_dtype == Dtype::F16) {
                    gather_slots_to_bf16_kernel<__half><<<blocks, kThreads, 0, stream>>>(
                        static_cast<const __half*>(k_data), pw.slot_ptr,
                        static_cast<__nv_bfloat16*>(reg.d_k_bf16), (int32_t)pw.n_tokens, row_elems);
                    gather_slots_to_bf16_kernel<__half><<<blocks, kThreads, 0, stream>>>(
                        static_cast<const __half*>(v_data), pw.slot_ptr,
                        static_cast<__nv_bfloat16*>(reg.d_v_bf16), (int32_t)pw.n_tokens, row_elems);
                } else if (k_dtype == Dtype::BF16) {
                    gather_slots_to_bf16_kernel<__nv_bfloat16><<<blocks, kThreads, 0, stream>>>(
                        static_cast<const __nv_bfloat16*>(k_data), pw.slot_ptr,
                        static_cast<__nv_bfloat16*>(reg.d_k_bf16), (int32_t)pw.n_tokens, row_elems);
                    gather_slots_to_bf16_kernel<__nv_bfloat16><<<blocks, kThreads, 0, stream>>>(
                        static_cast<const __nv_bfloat16*>(v_data), pw.slot_ptr,
                        static_cast<__nv_bfloat16*>(reg.d_v_bf16), (int32_t)pw.n_tokens, row_elems);
                } else {
                    gather_slots_to_bf16_kernel<float><<<blocks, kThreads, 0, stream>>>(
                        static_cast<const float*>(k_data), pw.slot_ptr,
                        static_cast<__nv_bfloat16*>(reg.d_k_bf16), (int32_t)pw.n_tokens, row_elems);
                    gather_slots_to_bf16_kernel<float><<<blocks, kThreads, 0, stream>>>(
                        static_cast<const float*>(v_data), pw.slot_ptr,
                        static_cast<__nv_bfloat16*>(reg.d_v_bf16), (int32_t)pw.n_tokens, row_elems);
                }

                if (le->ring_cap > 0) {
                    const int32_t total_warps = (int32_t)pw.n_tokens * num_kv_heads;
                    constexpr int kWPB = 4;
                    const int r_blocks = (total_warps + kWPB - 1) / kWPB;
                    const int32_t recent_cap = le->ring_cap - LayerRegistry::kSinkTokens;
                    auto launch_r = [&](auto d_tag) {
                        constexpr int D = decltype(d_tag)::value;
                        stage_recent_s8_ring_kernel<D><<<r_blocks, kWPB * 32, 0, stream>>>(
                            static_cast<const __nv_bfloat16*>(reg.d_k_bf16),
                            static_cast<const __nv_bfloat16*>(reg.d_v_bf16),
                            pw.slot_ptr, (int32_t)pw.n_tokens, num_kv_heads,
                            LayerRegistry::kSinkTokens, recent_cap,
                            le->d_ring_k, le->d_ring_v, le->d_ring_ks, le->d_ring_vs, le->d_ring_slot);
                    };
                    if (head_dim == 64) launch_r(std::integral_constant<int, 64>{});
                    else if (head_dim == 128) launch_r(std::integral_constant<int, 128>{});
                    else if (head_dim == 256) launch_r(std::integral_constant<int, 256>{});
                }

                tkv_compress_store_args_t cs_args{};
                cs_args.key = reg.d_k_bf16;
                cs_args.value = reg.d_v_bf16;
                cs_args.slot_mapping = pw.slot_ptr;
                cs_args.num_tokens = (int32_t)pw.n_tokens;
                cs_args.split_sides = 0;
                cs_args.stream = static_cast<tkv_stream_t>(stream);
                (void)tkv_compress_store(sctx->ctx, le->cache, &cs_args);
            }
        }
    }

    // Dispatch compressed attention for:
    //   - Single-token decode (n_q == 1, batch_size >= 1)
    //   - Multi-slot continuous batching / small mixed batch (batch_size == 1, 1 < n_q <= 16)
    // Large prompt prefill (n_q > 16) falls through to upstream ggml-cuda FlashAttention
    // while keeping our compressed KV cache 100% synchronized above.
    const bool is_single_decode = (n_q == 1);
    const bool is_multislot_batch = (batch_size == 1 && n_q > 1 && n_q <= 16 && mask_f16_data != nullptr);
    if (!is_single_decode && !is_multislot_batch) return false;
    if (q_dtype != Dtype::F32 || dst_dtype != Dtype::F32) return false;

    const int32_t eff_batch = is_multislot_batch ? n_q : batch_size;
    const int32_t max_pages_per_seq = (n_kv + LayerRegistry::kPageSize - 1) / LayerRegistry::kPageSize;
    const int32_t total_pages = eff_batch * max_pages_per_seq;
    if (!reg.ensure_page_tables(total_pages, eff_batch)) return false;

    auto it = reg.layers.find(k_data);
    LayerEntry* le = (it != reg.layers.end()) ? it->second : nullptr;

    // Fallback for standalone GGML_OP_FLASH_ATTN_EXT graphs without preceding GGML_OP_SET_ROWS
    if (le == nullptr) {
        if (mask_f16_data != nullptr || !is_single_decode
            || k_dtype != Dtype::F16 || v_dtype != Dtype::F16) {
            return false;
        }
        le = reg.get_or_create_layer(k_data, (int64_t)batch_size * n_kv, sctx, num_kv_heads, head_dim, stream);
        if (!le) return false;
        const int32_t total_tokens = batch_size * n_kv;
        if (total_tokens > reg.cap_slots_fallback) {
            if (reg.d_slots_fallback) cudaFree(reg.d_slots_fallback);
            if (cudaMalloc(&reg.d_slots_fallback, (size_t)total_tokens * sizeof(int64_t)) != cudaSuccess)
                return false;
            reg.cap_slots_fallback = total_tokens;
        }
        fill_iota_i64_kernel<<<(total_tokens + 255) / 256, 256, 0, stream>>>(
            reg.d_slots_fallback, total_tokens);
        const int64_t n_elems = (int64_t)total_tokens * num_kv_heads * head_dim;
        if (!reg.ensure_kv_scratch((size_t)n_elems)) return false;
        constexpr int kThreads = 256;
        const int blocks = (int)((n_elems + kThreads - 1) / kThreads);
        bhnd_to_thnd_bf16_kernel<__half><<<blocks, kThreads, 0, stream>>>(
            static_cast<const __half*>(k_data), static_cast<__nv_bfloat16*>(reg.d_k_bf16),
            batch_size, num_kv_heads, n_kv, head_dim);
        bhnd_to_thnd_bf16_kernel<__half><<<blocks, kThreads, 0, stream>>>(
            static_cast<const __half*>(v_data), static_cast<__nv_bfloat16*>(reg.d_v_bf16),
            batch_size, num_kv_heads, n_kv, head_dim);
        tkv_compress_store_args_t cs_args{};
        cs_args.key = reg.d_k_bf16;
        cs_args.value = reg.d_v_bf16;
        cs_args.slot_mapping = reg.d_slots_fallback;
        cs_args.num_tokens = total_tokens;
        cs_args.split_sides = 0;
        cs_args.stream = static_cast<tkv_stream_t>(stream);
        if (tkv_compress_store(sctx->ctx, le->cache, &cs_args) != TKV_OK) return false;
    }

    if (!reg.logged_vram && reg.layers.size() >= 1 && std::getenv("TKV_VERBOSE")) {
        reg.logged_vram = true;
        const int64_t eff_tkv = reg.total_tkv_bytes + reg.total_ring_bytes;
        std::fprintf(
            stderr,
            "[ggml-cuda-tkv] active: %zu layer(s), K%dV%d%s KV=%.2f MiB (ring=%.2f MiB) vs FP16=%.2f MiB (%.2fx)\n",
            reg.layers.size(), reg.k_bits, reg.v_bits,
            reg.use_recent_s8 ? "+recent_s8" : "",
            eff_tkv / (1024.0 * 1024.0),
            reg.total_ring_bytes / (1024.0 * 1024.0),
            reg.total_fp16_bytes / (1024.0 * 1024.0),
            eff_tkv > 0 ? (double)reg.total_fp16_bytes / (double)eff_tkv : 0.0);
    }

    // Build paged block table (and compact interleaved/masked slots for multi-slot batches)
    tkv_cache_t* active_cache = le->cache;
    if (is_multislot_batch) {
        if (!reg.ensure_compact_scratch(sctx, eff_batch, n_kv, max_pages_per_seq, stream)) {
            return false;
        }
        const int64_t row_stride = mask_s1_elems > 0 ? mask_s1_elems : n_kv;
        scan_mask_build_compact_plan_kernel<<<1, 1, 0, stream>>>(
            static_cast<const __half*>(mask_f16_data),
            row_stride, n_kv, eff_batch, LayerRegistry::kPageSize, max_pages_per_seq,
            reg.d_active_slots, reg.d_active_lens, reg.d_pidx, reg.d_pind, reg.d_lpl);
        compact_active_compressed_records_kernel<<<dim3(n_kv, eff_batch), 256, 0, stream>>>(
            static_cast<const uint8_t*>(tkv_cache_data(le->cache)),
            static_cast<uint8_t*>(tkv_cache_data(sctx->compact_cache)),
            reg.d_active_slots, reg.d_active_lens,
            n_kv, eff_batch, LayerRegistry::kPageSize, max_pages_per_seq,
            sctx->layout.total_bytes);
        active_cache = sctx->compact_cache;
    } else {
        parse_ggml_mask_to_pages_kernel<<<1, 32, 0, stream>>>(
            static_cast<const __half*>(mask_f16_data),
            mask_s3_elems, n_kv, eff_batch, LayerRegistry::kPageSize, max_pages_per_seq,
            reg.d_pidx, reg.d_pind, reg.d_lpl);
    }

    const int32_t num_rows = eff_batch * num_q_heads;

    // Logit softcap path (Gemma-2/3/4)
    if (logit_softcap > 0.0f && sctx->d_k_cent && sctx->d_v_cent) {
        constexpr int kWPB = 4;
        const int blocks = (num_rows + kWPB - 1) / kWPB;
        const auto* data = static_cast<const uint8_t*>(tkv_cache_data(active_cache));
        auto launch_sc = [&](auto d_tag) {
            constexpr int D = decltype(d_tag)::value;
            fused_compressed_decode_softcap_kernel<float, float, D>
                <<<blocks, kWPB * 32, 0, stream>>>(
                    static_cast<const float*>(q_data), data,
                    reg.d_pidx, reg.d_pind, reg.d_lpl,
                    eff_batch, num_q_heads, num_kv_heads, LayerRegistry::kPageSize,
                    sctx->layout.total_bytes, reg.k_bits, reg.v_bits,
                    sctx->layout.k_packed_dim, sctx->layout.v_packed_dim,
                    sctx->layout.k_packed_off, sctx->layout.v_packed_off,
                    sctx->layout.k_norm_off, sctx->layout.v_norm_off,
                    sctx->d_k_cent, sctx->d_v_cent,
                    scale, logit_softcap, 0, sinks_f32,
                    static_cast<float*>(dst_data), nullptr);
        };
        if (head_dim == 64) launch_sc(std::integral_constant<int, 64>{});
        else if (head_dim == 128) launch_sc(std::integral_constant<int, 128>{});
        else if (head_dim == 256) launch_sc(std::integral_constant<int, 256>{});
        return cudaGetLastError() == cudaSuccess;
    }

    if (!reg.ensure_q_scratch((size_t)num_rows * head_dim, head_dim)) return false;

    // recent_s8 ring path for single-sequence decode
    if (le->ring_cap > 0 && is_single_decode && eff_batch == 1) {
        const int32_t sink_pages = LayerRegistry::kSinkTokens / LayerRegistry::kPageSize;
        const int32_t recent_pages =
            (reg.recent_window + LayerRegistry::kPageSize - 1) / LayerRegistry::kPageSize + 1;
        build_mid_pages_for_ring_kernel<<<1, 1, 0, stream>>>(
            reg.d_pidx, reg.d_pind, reg.d_lpl,
            eff_batch, LayerRegistry::kPageSize, sink_pages, recent_pages,
            reg.d_mid_pidx, reg.d_mid_pind, reg.d_mid_lpl);

        if (launch_q_fwht(head_dim, q_data, Dtype::F32,
                          static_cast<__nv_bfloat16*>(reg.d_q_rot_bf16),
                          num_rows, scale, stream) != cudaSuccess) {
            return false;
        }
        tkv_decode_args_t dec_args{};
        dec_args.q = reg.d_q_rot_bf16;
        dec_args.out = reg.d_out_rot_bf16;
        dec_args.page_indices = reg.d_mid_pidx;
        dec_args.page_indptr = reg.d_mid_pind;
        dec_args.last_page_len = reg.d_mid_lpl;
        dec_args.batch_size = eff_batch;
        dec_args.max_seq_len = n_kv;
        dec_args.num_splits = 0;
        dec_args.sliding_window = 0;
        dec_args.lse_out = reg.d_lse_mid;
        dec_args.attn_sink = sinks_f32;
        dec_args.stream = static_cast<tkv_stream_t>(stream);
        if (tkv_attn_decode(sctx->ctx, active_cache, &dec_args) != TKV_OK) return false;

        constexpr int kWPB = 4;
        const int blocks = (num_rows + kWPB - 1) / kWPB;
        const int32_t recent_cap = le->ring_cap - LayerRegistry::kSinkTokens;
        auto launch_m = [&](auto d_tag) {
            constexpr int D = decltype(d_tag)::value;
            attend_recent_s8_and_merge_kernel<float, float, D>
                <<<blocks, kWPB * 32, 0, stream>>>(
                    static_cast<const float*>(q_data),
                    static_cast<const __nv_bfloat16*>(reg.d_out_rot_bf16), reg.d_lse_mid,
                    reg.d_pidx, reg.d_pind, reg.d_lpl, reg.d_mid_pind,
                    le->d_ring_k, le->d_ring_v, le->d_ring_ks, le->d_ring_vs, le->d_ring_slot,
                    eff_batch, num_q_heads, num_kv_heads, LayerRegistry::kPageSize,
                    sink_pages, recent_pages, LayerRegistry::kSinkTokens, recent_cap,
                    scale, sinks_f32, static_cast<float*>(dst_data));
        };
        if (head_dim == 64) launch_m(std::integral_constant<int, 64>{});
        else if (head_dim == 128) launch_m(std::integral_constant<int, 128>{});
        else if (head_dim == 256) launch_m(std::integral_constant<int, 256>{});
        return cudaGetLastError() == cudaSuccess;
    }

    // Fast libtkv.so path: Q FWHT -> tkv_attn_decode -> Out iFWHT
    if (launch_q_fwht(head_dim, q_data, Dtype::F32,
                      static_cast<__nv_bfloat16*>(reg.d_q_rot_bf16),
                      num_rows, scale, stream) != cudaSuccess) {
        return false;
    }

    tkv_decode_args_t dec_args{};
    dec_args.q = reg.d_q_rot_bf16;
    dec_args.out = reg.d_out_rot_bf16;
    dec_args.page_indices = reg.d_pidx;
    dec_args.page_indptr = reg.d_pind;
    dec_args.last_page_len = reg.d_lpl;
    dec_args.batch_size = eff_batch;
    dec_args.max_seq_len = n_kv;
    dec_args.num_splits = 0;
    dec_args.sliding_window = 0;
    dec_args.attn_sink = sinks_f32;
    dec_args.stream = static_cast<tkv_stream_t>(stream);
    if (tkv_attn_decode(sctx->ctx, active_cache, &dec_args) != TKV_OK) return false;

    if (launch_out_ifwht(head_dim,
                         static_cast<const __nv_bfloat16*>(reg.d_out_rot_bf16),
                         dst_data, Dtype::F32, num_rows, stream) != cudaSuccess) {
        return false;
    }
    return cudaGetLastError() == cudaSuccess;
}

bool ggml_hook_try_flash_attn_decode(
    int32_t device_id,
    const void* q_data,
    Dtype q_dtype,
    const void* k_data,
    Dtype k_dtype,
    const void* v_data,
    Dtype v_dtype,
    const void* mask_f16_data,
    int64_t mask_s3_elems,
    void* dst_data,
    Dtype dst_dtype,
    int32_t head_dim,
    int32_t n_q,
    int32_t num_q_heads,
    int32_t num_kv_heads,
    int32_t n_kv,
    int32_t batch_size,
    float scale,
    float max_bias,
    float logit_softcap,
    bool has_sinks,
    cudaStream_t stream)
{
    if (has_sinks) return false;
    return ggml_hook_try_flash_attn_decode(
        device_id, q_data, q_dtype, k_data, k_dtype, v_data, v_dtype,
        mask_f16_data, (int64_t)n_kv, mask_s3_elems,
        dst_data, dst_dtype, head_dim, n_q, num_q_heads, num_kv_heads,
        n_kv, batch_size, scale, max_bias, logit_softcap, nullptr, stream);
}

}  // namespace tkv_llamacpp
