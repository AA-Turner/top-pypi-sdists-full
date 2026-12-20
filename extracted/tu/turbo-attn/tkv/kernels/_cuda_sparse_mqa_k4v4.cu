// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Sparse MQA Attention (head_dim=256, calibrated k4v4) on unthrottled INT8
// Tensor Cores with exact INT32 accumulate:
//   * Q.K^T: mma.sync.aligned.m16n8k32.row.col.s32.s8.s8.s32
//   * P.V:   mma.sync.aligned.m16n8k32.row.col.s32.u8.s8.s32
//
// Matches turbo-attn's canonical INT8 attention architecture:
//   * 4-bit centroid decode via register __byte_perm LUT (prmt_lookup4)
//   * Swizzled 16-byte SMEM layout (ch ^ (row & 7)) for 0-bank-conflict
//     128-bit stores and ldmatrix.sync.aligned.m8n8.x4.trans V loads
//   * Per-tile per-row u8 P quantization (full [0..255] dynamic range per tile)
//     carrying per-token v_rms, with FP32 O accumulation across tiles
//   * Fused 256-point normalized Walsh-Hadamard transform on Q (prologue) and
//     O (epilogue when splits == 1)

#ifndef TQ_DEVICE_ONLY
#include <torch/extension.h>
#include <c10/cuda/CUDAException.h>
#include <c10/cuda/CUDAStream.h>
#endif
#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>

#include <cstdint>

namespace {

constexpr int kHeadDim = 256;
constexpr int kRowBytes = 264;  // 128B K nibbles + 128B V nibbles + 4B k_rms + 4B v_rms
constexpr int kTileH = 16;
constexpr int kTileN = 64;
constexpr int kThreads = 128;   // 4 warps
constexpr int kWarps = 4;
constexpr int kPStride = 68;    // 64 + 4 bytes: bank-conflict-free for (gid, t4)
constexpr float kLogE2 = 0.6931471805599453f;
constexpr float kLog2E = 1.4426950408889634f;

__device__ __forceinline__ uint32_t smem_u32(const void* p) {
    return static_cast<uint32_t>(__cvta_generic_to_shared(p));
}

__device__ __forceinline__ void mma_s8(int32_t (&c)[4], const uint32_t (&a)[4], uint32_t b0,
                                       uint32_t b1) {
    asm volatile(
        "mma.sync.aligned.m16n8k32.row.col.s32.s8.s8.s32 {%0,%1,%2,%3}, {%4,%5,%6,%7}, {%8,%9}, "
        "{%0,%1,%2,%3};\n"
        : "+r"(c[0]), "+r"(c[1]), "+r"(c[2]), "+r"(c[3])
        : "r"(a[0]), "r"(a[1]), "r"(a[2]), "r"(a[3]), "r"(b0), "r"(b1));
}

__device__ __forceinline__ void mma_u8s8(int32_t (&c)[4], const uint32_t (&a)[4], uint32_t b0,
                                         uint32_t b1) {
    asm volatile(
        "mma.sync.aligned.m16n8k32.row.col.s32.u8.s8.s32 {%0,%1,%2,%3}, {%4,%5,%6,%7}, {%8,%9}, "
        "{%0,%1,%2,%3};\n"
        : "+r"(c[0]), "+r"(c[1]), "+r"(c[2]), "+r"(c[3])
        : "r"(a[0]), "r"(a[1]), "r"(a[2]), "r"(a[3]), "r"(b0), "r"(b1));
}

__device__ __forceinline__ void ldsm_x4_trans(uint32_t (&r)[4], uint32_t addr) {
    asm volatile("ldmatrix.sync.aligned.m8n8.x4.trans.shared.b16 {%0,%1,%2,%3}, [%4];\n"
                 : "=r"(r[0]), "=r"(r[1]), "=r"(r[2]), "=r"(r[3])
                 : "r"(addr));
}

// 4-bit register LUT decode: 4 nibbles in low 16 bits of x -> 4 int8 bytes.
__device__ __forceinline__ uint32_t prmt_lookup4(const uint32_t (&tab)[4], uint32_t x) {
    const uint32_t sel = x & 0x7777u;
    const uint32_t a = __byte_perm(tab[0], tab[1], sel);
    const uint32_t b = __byte_perm(tab[2], tab[3], sel);
    const uint32_t m = __byte_perm(0x0000FF00u, 0u, (x >> 3) & 0x1111u);
    return (b & m) | (a & ~m);
}

// Quantize 16 fp32 centroids to int8 in [-127, 127], packed into 4 uint32 words.
__device__ __forceinline__ float build_cb_lut(const float* cb_ptr, uint32_t (&tab)[4]) {
    float c[16];
    float amax = 0.f;
#pragma unroll
    for (int i = 0; i < 16; ++i) {
        c[i] = __ldg(cb_ptr + i);
        amax = fmaxf(amax, fabsf(c[i]));
    }
    const float inv = amax > 0.f ? (127.f / amax) : 0.f;
#pragma unroll
    for (int w = 0; w < 4; ++w) {
        uint32_t packed = 0u;
#pragma unroll
        for (int j = 0; j < 4; ++j) {
            int q = __float2int_rn(c[4 * w + j] * inv);
            q = q > 127 ? 127 : (q < -127 ? -127 : q);
            packed |= (static_cast<uint32_t>(q & 0xFF)) << (8 * j);
        }
        tab[w] = packed;
    }
    return amax * (1.f / 127.f);
}

// Normalized 256-point Sylvester Walsh-Hadamard transform across one warp.
// Lane l holds 8 contiguous elements [8*l .. 8*l + 7].
__device__ __forceinline__ void wht256_warp(float (&x)[8], int lane) {
    // Local XOR 1
#pragma unroll
    for (int i = 0; i < 8; i += 2) {
        const float a = x[i];
        const float b = x[i + 1];
        x[i] = a + b;
        x[i + 1] = a - b;
    }
    // Local XOR 2
#pragma unroll
    for (int i = 0; i < 8; i += 4) {
        const float a0 = x[i], a1 = x[i + 1];
        const float b0 = x[i + 2], b1 = x[i + 3];
        x[i] = a0 + b0;
        x[i + 1] = a1 + b1;
        x[i + 2] = a0 - b0;
        x[i + 3] = a1 - b1;
    }
    // Local XOR 4
#pragma unroll
    for (int i = 0; i < 4; ++i) {
        const float a = x[i];
        const float b = x[i + 4];
        x[i] = a + b;
        x[i + 4] = a - b;
    }
    // Inter-lane XOR 1, 2, 4, 8, 16
#pragma unroll
    for (int off = 1; off < 32; off <<= 1) {
        const bool hi = (lane & off) != 0;
#pragma unroll
        for (int i = 0; i < 8; ++i) {
            const float y = __shfl_xor_sync(0xFFFFFFFFu, x[i], off);
            x[i] = hi ? (y - x[i]) : (x[i] + y);
        }
    }
    // Normalize by 1 / sqrt(256) = 1 / 16
#pragma unroll
    for (int i = 0; i < 8; ++i) {
        x[i] *= 0.0625f;
    }
}

template <bool IS_BF16>
__device__ __forceinline__ void load_q8(const void* base, int off, float (&x)[8]) {
    const uint4 u = *reinterpret_cast<const uint4*>(
        reinterpret_cast<const uint8_t*>(base) + off * 2);
    if constexpr (IS_BF16) {
        const __nv_bfloat162* p = reinterpret_cast<const __nv_bfloat162*>(&u);
#pragma unroll
        for (int i = 0; i < 4; ++i) {
            const float2 f = __bfloat1622float2(p[i]);
            x[2 * i] = f.x;
            x[2 * i + 1] = f.y;
        }
    } else {
        const __half2* p = reinterpret_cast<const __half2*>(&u);
#pragma unroll
        for (int i = 0; i < 4; ++i) {
            const float2 f = __half22float2(p[i]);
            x[2 * i] = f.x;
            x[2 * i + 1] = f.y;
        }
    }
}

template <bool IS_BF16>
__device__ __forceinline__ void store_o8(void* base, int off, const float (&x)[8]) {
    uint4 u;
    if constexpr (IS_BF16) {
        __nv_bfloat162* p = reinterpret_cast<__nv_bfloat162*>(&u);
#pragma unroll
        for (int i = 0; i < 4; ++i) {
            p[i] = __floats2bfloat162_rn(x[2 * i], x[2 * i + 1]);
        }
    } else {
        __half2* p = reinterpret_cast<__half2*>(&u);
#pragma unroll
        for (int i = 0; i < 4; ++i) {
            p[i] = __floats2half2_rn(x[2 * i], x[2 * i + 1]);
        }
    }
    *reinterpret_cast<uint4*>(reinterpret_cast<uint8_t*>(base) + off * 2) = u;
}

__device__ __forceinline__ uint32_t quant4_s8(float x0, float x1, float x2, float x3, float inv) {
    int q0 = __float2int_rn(x0 * inv);
    int q1 = __float2int_rn(x1 * inv);
    int q2 = __float2int_rn(x2 * inv);
    int q3 = __float2int_rn(x3 * inv);
    q0 = q0 > 127 ? 127 : (q0 < -127 ? -127 : q0);
    q1 = q1 > 127 ? 127 : (q1 < -127 ? -127 : q1);
    q2 = q2 > 127 ? 127 : (q2 < -127 ? -127 : q2);
    q3 = q3 > 127 ? 127 : (q3 < -127 ? -127 : q3);
    return static_cast<uint32_t>(q0 & 0xFF) | (static_cast<uint32_t>(q1 & 0xFF) << 8)
           | (static_cast<uint32_t>(q2 & 0xFF) << 16) | (static_cast<uint32_t>(q3 & 0xFF) << 24);
}

__device__ __forceinline__ uint32_t quant4_u8(float x0, float x1, float x2, float x3, float inv) {
    int q0 = __float2int_rn(x0 * inv);
    int q1 = __float2int_rn(x1 * inv);
    int q2 = __float2int_rn(x2 * inv);
    int q3 = __float2int_rn(x3 * inv);
    q0 = q0 > 255 ? 255 : (q0 < 0 ? 0 : q0);
    q1 = q1 > 255 ? 255 : (q1 < 0 ? 0 : q1);
    q2 = q2 > 255 ? 255 : (q2 < 0 ? 0 : q2);
    q3 = q3 > 255 ? 255 : (q3 < 0 ? 0 : q3);
    return static_cast<uint32_t>(q0) | (static_cast<uint32_t>(q1) << 8)
           | (static_cast<uint32_t>(q2) << 16) | (static_cast<uint32_t>(q3) << 24);
}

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

template <bool IS_BF16, bool SPLIT_K>
__global__ __launch_bounds__(kThreads, 4) void sparse_mqa_k4v4_int8_kernel(
    const __grid_constant__ SparseMqaK4V4Args a) {
    // Shared memory (~22 KB -> 4 CTAs/SM on RTX 4090 / RTX 5090):
    //   q_s8:   16 x 256 B = 4096 B (swizzled ch ^ (row & 7))
    //   kv_s8:  64 x 256 B = 16384 B (reused for K, then V, then fp32 O epilogue)
    //   p_u8:   16 x 68 B  = 1088 B
    //   meta:   slots[64], k_rms[64], v_rms[64], q_scale[16], p_scale[16],
    //           wmax[4][16], wl[4][16], wpvmax[4][16] (~1.6 KB)
    __shared__ __align__(128) uint8_t s_q[kTileH * kHeadDim];
    __shared__ __align__(128) uint8_t s_kv[kTileN * kHeadDim];
    __shared__ __align__(16) uint8_t s_p[kTileH * kPStride];
    __shared__ int32_t s_slots[kTileN];
    __shared__ float s_krms[kTileN];
    __shared__ float s_vrms[kTileN];
    __shared__ float s_qscale[kTileH];
    __shared__ float s_pscale[kTileH];
    __shared__ float s_wmax[kWarps][kTileH];
    __shared__ float s_wl[kWarps][kTileH];
    __shared__ float s_wpvmax[kWarps][kTileH];

    const int tok = blockIdx.x;
    const int split_id = SPLIT_K ? blockIdx.y : 0;
    const int head_base = (SPLIT_K ? blockIdx.z : blockIdx.y) * kTileH;
    const int tid = threadIdx.x;
    const int warp = tid >> 5;
    const int lane = tid & 31;
    const int gid = lane >> 2;  // 0..7
    const int t4 = lane & 3;    // 0..3

    // Build register LUTs for K and V 4-bit centroids.
    uint32_t k_tab[4], v_tab[4];
    const float k_cb_scale = build_cb_lut(a.k_cb, k_tab);
    const float v_cb_scale = build_cb_lut(a.v_cb, v_tab);
    const float qk_base_scale = k_cb_scale * a.sm_scale_log2;

    // ── Prologue: load Q, apply fused WHT-256, quantize to per-row s8 ──
    for (int r = warp; r < kTileH; r += kWarps) {
        const int h = head_base + r;
        float x[8] = {0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f};
        if (h < a.num_heads) {
            const uint8_t* qp = reinterpret_cast<const uint8_t*>(a.q)
                                + ((size_t)tok * (size_t)a.q_s0 + (size_t)h * (size_t)a.q_s1) * 2;
            load_q8<IS_BF16>(qp, 8 * lane, x);
            wht256_warp(x, lane);
        }
        float amax = 0.f;
#pragma unroll
        for (int i = 0; i < 8; ++i) {
            amax = fmaxf(amax, fabsf(x[i]));
        }
#pragma unroll
        for (int off = 16; off > 0; off >>= 1) {
            amax = fmaxf(amax, __shfl_xor_sync(0xFFFFFFFFu, amax, off));
        }
        const float inv = amax > 0.f ? (127.f / amax) : 0.f;
        const uint32_t q0 = quant4_s8(x[0], x[1], x[2], x[3], inv);
        const uint32_t q1 = quant4_s8(x[4], x[5], x[6], x[7], inv);
        // Lane l holds dims [8*l .. 8*l+7], which is half of 16-byte chunk ch = l >> 1.
        const int ch = lane >> 1;
        const int half = lane & 1;
        const int sw_ch = ch ^ (r & 7);
        uint32_t* dst = reinterpret_cast<uint32_t*>(s_q + r * kHeadDim + sw_ch * 16 + half * 8);
        dst[0] = q0;
        dst[1] = q1;
        if (lane == 0) {
            s_qscale[r] = amax * (1.f / 127.f) * qk_base_scale;
        }
    }

    int row_topk = a.topk_len != nullptr ? a.topk_len[tok] : a.topk;
    if (row_topk > a.topk) row_topk = a.topk;
    if (row_topk < 0) row_topk = 0;

    int split_start = 0;
    int split_end = row_topk;
    if constexpr (SPLIT_K) {
        const int chunk = (row_topk + a.num_splits - 1) / a.num_splits;
        split_start = split_id * chunk;
        split_end = split_start + chunk;
        if (split_end > row_topk) split_end = row_topk;
    }

    // Per-warp accumulators: each warp owns 4 chunks (64 dims = 8 n8 tiles) of O.
    float o_f[8][4];
#pragma unroll
    for (int nt = 0; nt < 8; ++nt) {
#pragma unroll
        for (int j = 0; j < 4; ++j) {
            o_f[nt][j] = 0.f;
        }
    }
    float m_i[2] = {-INFINITY, -INFINITY};
    float l_i[2] = {0.f, 0.f};

    __syncthreads();

    const int32_t* idx_row = a.indices + (size_t)tok * (size_t)a.idx_s0;
    const uint32_t kv_sm_u32 = smem_u32(s_kv);
    const int dec_grp = tid >> 4;  // 0..7 (8 groups of 16 threads)
    const int dec_ch = tid & 15;   // 0..15 (16 chunks of 16 dims = 8 bytes each)
    const float qsc_a = s_qscale[gid];
    const float qsc_b = s_qscale[gid + 8];
    const int row_a_ok = (head_base + gid) < a.num_heads;
    const int row_b_ok = (head_base + gid + 8) < a.num_heads;

    // ── Mainloop over sparse KV tiles of kTileN = 64 keys ──
    for (int pos = split_start; pos < split_end; pos += kTileN) {
        // Stage 64 slot indices and k_rms/v_rms into SMEM.
        if (tid < kTileN) {
            const int n = pos + tid;
            int32_t slot = -1;
            float krms = 0.f;
            float vrms = 0.f;
            if (n < split_end) {
                const int32_t raw = __ldg(idx_row + n);
                if (raw >= 0 && raw < a.num_kv_rows) {
                    slot = raw;
                    const float2 rms = *reinterpret_cast<const float2*>(
                        a.kv + (size_t)raw * (size_t)a.kv_s0 + kHeadDim);
                    krms = rms.x;
                    vrms = rms.y;
                }
            }
            s_slots[tid] = slot;
            s_krms[tid] = krms;
            s_vrms[tid] = vrms;
        }
        __syncthreads();

        // Phase 1: Decode K 4-bit nibbles -> swizzled s_kv[64][256] (0-bank-conflict).
#pragma unroll
        for (int step = 0; step < 8; ++step) {
            const int r = dec_grp + step * 8;
            const int32_t slot = s_slots[r];
            uint4 decoded = make_uint4(0u, 0u, 0u, 0u);
            if (slot >= 0) {
                const uint2 raw8 = __ldg(reinterpret_cast<const uint2*>(
                    a.kv + (size_t)slot * (size_t)a.kv_s0 + dec_ch * 8));
                decoded.x = prmt_lookup4(k_tab, raw8.x & 0xFFFFu);
                decoded.y = prmt_lookup4(k_tab, raw8.x >> 16);
                decoded.z = prmt_lookup4(k_tab, raw8.y & 0xFFFFu);
                decoded.w = prmt_lookup4(k_tab, raw8.y >> 16);
            }
            *reinterpret_cast<uint4*>(s_kv + r * kHeadDim + ((dec_ch ^ (r & 7)) << 4)) = decoded;
        }
        __syncthreads();

        // Phase 2: Q.K^T via mma.sync.m16n8k32.s32.s8.s8.s32.
        // Warp w owns 16 keys: nt0 = keys [16*w .. 16*w+7], nt1 = keys [16*w+8 .. 16*w+15].
        int32_t c0[4] = {0, 0, 0, 0};
        int32_t c1[4] = {0, 0, 0, 0};
        const int k0_row = warp * 16 + gid;
        const int k1_row = k0_row + 8;
        const uint8_t* qa_row = s_q + gid * kHeadDim;
        const uint8_t* qb_row = s_q + (gid + 8) * kHeadDim;
        const uint8_t* k0_ptr = s_kv + k0_row * kHeadDim;
        const uint8_t* k1_ptr = s_kv + k1_row * kHeadDim;
        const int gsw = gid & 7;
#pragma unroll
        for (int k32 = 0; k32 < 8; ++k32) {
            const int o0 = ((2 * k32) ^ gsw) * 16 + 4 * t4;
            const int o1 = ((2 * k32 + 1) ^ gsw) * 16 + 4 * t4;
            uint32_t af[4];
            af[0] = *reinterpret_cast<const uint32_t*>(qa_row + o0);
            af[1] = *reinterpret_cast<const uint32_t*>(qb_row + o0);
            af[2] = *reinterpret_cast<const uint32_t*>(qa_row + o1);
            af[3] = *reinterpret_cast<const uint32_t*>(qb_row + o1);
            const uint32_t b00 = *reinterpret_cast<const uint32_t*>(k0_ptr + o0);
            const uint32_t b01 = *reinterpret_cast<const uint32_t*>(k0_ptr + o1);
            mma_s8(c0, af, b00, b01);
            const uint32_t b10 = *reinterpret_cast<const uint32_t*>(k1_ptr + o0);
            const uint32_t b11 = *reinterpret_cast<const uint32_t*>(k1_ptr + o1);
            mma_s8(c1, af, b10, b11);
        }

        // Scale scores to log2 domain and mask invalid slots.
        const int col00 = warp * 16 + 2 * t4;
        const int col01 = col00 + 1;
        const int col10 = col00 + 8;
        const int col11 = col10 + 1;
        const bool v00 = s_slots[col00] >= 0;
        const bool v01 = s_slots[col01] >= 0;
        const bool v10 = s_slots[col10] >= 0;
        const bool v11 = s_slots[col11] >= 0;
        const float kr00 = s_krms[col00];
        const float kr01 = s_krms[col01];
        const float kr10 = s_krms[col10];
        const float kr11 = s_krms[col11];

        const float s00 = (row_a_ok && v00) ? (static_cast<float>(c0[0]) * (qsc_a * kr00)) : -INFINITY;
        const float s01 = (row_a_ok && v01) ? (static_cast<float>(c0[1]) * (qsc_a * kr01)) : -INFINITY;
        const float s02 = (row_b_ok && v00) ? (static_cast<float>(c0[2]) * (qsc_b * kr00)) : -INFINITY;
        const float s03 = (row_b_ok && v01) ? (static_cast<float>(c0[3]) * (qsc_b * kr01)) : -INFINITY;
        const float s10 = (row_a_ok && v10) ? (static_cast<float>(c1[0]) * (qsc_a * kr10)) : -INFINITY;
        const float s11 = (row_a_ok && v11) ? (static_cast<float>(c1[1]) * (qsc_a * kr11)) : -INFINITY;
        const float s12 = (row_b_ok && v10) ? (static_cast<float>(c1[2]) * (qsc_b * kr10)) : -INFINITY;
        const float s13 = (row_b_ok && v11) ? (static_cast<float>(c1[3]) * (qsc_b * kr11)) : -INFINITY;

        // Per-warp row max across t4 = 0..3.
        float wmax_a = fmaxf(fmaxf(s00, s01), fmaxf(s10, s11));
        float wmax_b = fmaxf(fmaxf(s02, s03), fmaxf(s12, s13));
        wmax_a = fmaxf(wmax_a, __shfl_xor_sync(0xFFFFFFFFu, wmax_a, 1));
        wmax_a = fmaxf(wmax_a, __shfl_xor_sync(0xFFFFFFFFu, wmax_a, 2));
        wmax_b = fmaxf(wmax_b, __shfl_xor_sync(0xFFFFFFFFu, wmax_b, 1));
        wmax_b = fmaxf(wmax_b, __shfl_xor_sync(0xFFFFFFFFu, wmax_b, 2));
        if (t4 == 0) {
            s_wmax[warp][gid] = wmax_a;
            s_wmax[warp][gid + 8] = wmax_b;
        }
        __syncthreads();

        // Cross-warp tile max and new running max.
        const float tmax_a = fmaxf(fmaxf(s_wmax[0][gid], s_wmax[1][gid]),
                                   fmaxf(s_wmax[2][gid], s_wmax[3][gid]));
        const float tmax_b = fmaxf(fmaxf(s_wmax[0][gid + 8], s_wmax[1][gid + 8]),
                                   fmaxf(s_wmax[2][gid + 8], s_wmax[3][gid + 8]));
        const float m_new_a = fmaxf(m_i[0], tmax_a);
        const float m_new_b = fmaxf(m_i[1], tmax_b);
        const float safe_a = (m_new_a == -INFINITY) ? 0.f : m_new_a;
        const float safe_b = (m_new_b == -INFINITY) ? 0.f : m_new_b;

        const float p00 = (row_a_ok && v00) ? exp2f(s00 - safe_a) : 0.f;
        const float p01 = (row_a_ok && v01) ? exp2f(s01 - safe_a) : 0.f;
        const float p02 = (row_b_ok && v00) ? exp2f(s02 - safe_b) : 0.f;
        const float p03 = (row_b_ok && v01) ? exp2f(s03 - safe_b) : 0.f;
        const float p10 = (row_a_ok && v10) ? exp2f(s10 - safe_a) : 0.f;
        const float p11 = (row_a_ok && v11) ? exp2f(s11 - safe_a) : 0.f;
        const float p12 = (row_b_ok && v10) ? exp2f(s12 - safe_b) : 0.f;
        const float p13 = (row_b_ok && v11) ? exp2f(s13 - safe_b) : 0.f;

        const float vr00 = s_vrms[col00];
        const float vr01 = s_vrms[col01];
        const float vr10 = s_vrms[col10];
        const float vr11 = s_vrms[col11];

        const float pv00 = p00 * vr00;
        const float pv01 = p01 * vr01;
        const float pv02 = p02 * vr00;
        const float pv03 = p03 * vr01;
        const float pv10 = p10 * vr10;
        const float pv11 = p11 * vr11;
        const float pv12 = p12 * vr10;
        const float pv13 = p13 * vr11;

        float wl_a = (p00 + p01) + (p10 + p11);
        float wl_b = (p02 + p03) + (p12 + p13);
        wl_a += __shfl_xor_sync(0xFFFFFFFFu, wl_a, 1);
        wl_a += __shfl_xor_sync(0xFFFFFFFFu, wl_a, 2);
        wl_b += __shfl_xor_sync(0xFFFFFFFFu, wl_b, 1);
        wl_b += __shfl_xor_sync(0xFFFFFFFFu, wl_b, 2);

        float wpv_a = fmaxf(fmaxf(pv00, pv01), fmaxf(pv10, pv11));
        float wpv_b = fmaxf(fmaxf(pv02, pv03), fmaxf(pv12, pv13));
        wpv_a = fmaxf(wpv_a, __shfl_xor_sync(0xFFFFFFFFu, wpv_a, 1));
        wpv_a = fmaxf(wpv_a, __shfl_xor_sync(0xFFFFFFFFu, wpv_a, 2));
        wpv_b = fmaxf(wpv_b, __shfl_xor_sync(0xFFFFFFFFu, wpv_b, 1));
        wpv_b = fmaxf(wpv_b, __shfl_xor_sync(0xFFFFFFFFu, wpv_b, 2));

        if (t4 == 0) {
            s_wl[warp][gid] = wl_a;
            s_wl[warp][gid + 8] = wl_b;
            s_wpvmax[warp][gid] = wpv_a;
            s_wpvmax[warp][gid + 8] = wpv_b;
        }
        __syncthreads();

        const float tl_a = (s_wl[0][gid] + s_wl[1][gid]) + (s_wl[2][gid] + s_wl[3][gid]);
        const float tl_b =
            (s_wl[0][gid + 8] + s_wl[1][gid + 8]) + (s_wl[2][gid + 8] + s_wl[3][gid + 8]);
        const float pvmax_a = fmaxf(fmaxf(s_wpvmax[0][gid], s_wpvmax[1][gid]),
                                    fmaxf(s_wpvmax[2][gid], s_wpvmax[3][gid]));
        const float pvmax_b = fmaxf(fmaxf(s_wpvmax[0][gid + 8], s_wpvmax[1][gid + 8]),
                                    fmaxf(s_wpvmax[2][gid + 8], s_wpvmax[3][gid + 8]));

        const float inv_pv_a = pvmax_a > 0.f ? (255.f / pvmax_a) : 0.f;
        const float inv_pv_b = pvmax_b > 0.f ? (255.f / pvmax_b) : 0.f;

        // Write quantized u8 P*v_rms directly in ldmatrix.trans k-slot order:
        // warp w holds octets 2w (p0) and 2w+1 (p1), lane (gid, t4) writes 4 bytes
        // [key 2*t4, 2*t4+1, 8+2*t4, 9+2*t4] at offset 16*w + 4*t4.
        *reinterpret_cast<uint32_t*>(s_p + gid * kPStride + warp * 16 + 4 * t4) =
            quant4_u8(pv00, pv01, pv10, pv11, inv_pv_a);
        *reinterpret_cast<uint32_t*>(s_p + (gid + 8) * kPStride + warp * 16 + 4 * t4) =
            quant4_u8(pv02, pv03, pv12, pv13, inv_pv_b);

        if (warp == 0 && t4 == 0) {
            s_pscale[gid] = pvmax_a * (1.f / 255.f) * v_cb_scale;
            s_pscale[gid + 8] = pvmax_b * (1.f / 255.f) * v_cb_scale;
        }

        // Rescale running O and L.
        const float alpha_a = (m_i[0] == -INFINITY) ? 0.f : exp2f(m_i[0] - safe_a);
        const float alpha_b = (m_i[1] == -INFINITY) ? 0.f : exp2f(m_i[1] - safe_b);
        l_i[0] = l_i[0] * alpha_a + tl_a;
        l_i[1] = l_i[1] * alpha_b + tl_b;
        m_i[0] = m_new_a;
        m_i[1] = m_new_b;
#pragma unroll
        for (int nt = 0; nt < 8; ++nt) {
            o_f[nt][0] *= alpha_a;
            o_f[nt][1] *= alpha_a;
            o_f[nt][2] *= alpha_b;
            o_f[nt][3] *= alpha_b;
        }

        // Phase 3: Decode V 4-bit nibbles -> swizzled s_kv[64][256] (overwriting K).
        // Previous __syncthreads() already guaranteed all warps finished reading K.
#pragma unroll
        for (int step = 0; step < 8; ++step) {
            const int r = dec_grp + step * 8;
            const int32_t slot = s_slots[r];
            uint4 decoded = make_uint4(0u, 0u, 0u, 0u);
            if (slot >= 0) {
                const uint2 raw8 = __ldg(reinterpret_cast<const uint2*>(
                    a.kv + (size_t)slot * (size_t)a.kv_s0 + (kHeadDim / 2) + dec_ch * 8));
                decoded.x = prmt_lookup4(v_tab, raw8.x & 0xFFFFu);
                decoded.y = prmt_lookup4(v_tab, raw8.x >> 16);
                decoded.z = prmt_lookup4(v_tab, raw8.y & 0xFFFFu);
                decoded.w = prmt_lookup4(v_tab, raw8.y >> 16);
            }
            *reinterpret_cast<uint4*>(s_kv + r * kHeadDim + ((dec_ch ^ (r & 7)) << 4)) = decoded;
        }
        __syncthreads();

        // Phase 4: P.V via mma.sync.m16n8k32.s32.u8.s8.s32.
        // Load P u8 fragments for ks8 = 0 (keys 0..31) and ks8 = 1 (keys 32..63).
        uint32_t pa[2][4];
#pragma unroll
        for (int ks8 = 0; ks8 < 2; ++ks8) {
            const int po = ks8 * 32 + 4 * t4;
            pa[ks8][0] = *reinterpret_cast<const uint32_t*>(s_p + gid * kPStride + po);
            pa[ks8][1] = *reinterpret_cast<const uint32_t*>(s_p + (gid + 8) * kPStride + po);
            pa[ks8][2] = *reinterpret_cast<const uint32_t*>(s_p + gid * kPStride + po + 16);
            pa[ks8][3] = *reinterpret_cast<const uint32_t*>(s_p + (gid + 8) * kPStride + po + 16);
        }
        const float ps_a = s_pscale[gid];
        const float ps_b = s_pscale[gid + 8];

        // Each warp owns 4 chunks (ch = 4*warp + lc), producing 8 n8 tiles of O:
        // o_f[2*lc] = even dims of ch, o_f[2*lc + 1] = odd dims of ch.
#pragma unroll
        for (int lc = 0; lc < 4; ++lc) {
            const int ch = warp * 4 + lc;
            int32_t ovE[4] = {0, 0, 0, 0};
            int32_t ovO[4] = {0, 0, 0, 0};
#pragma unroll
            for (int ks8 = 0; ks8 < 2; ++ks8) {
                const int key = ks8 * 32 + lane;
                uint32_t r[4];
                ldsm_x4_trans(r, kv_sm_u32 + key * kHeadDim + ((ch ^ (key & 7)) << 4));
                const uint32_t bE0 = __byte_perm(r[0], r[1], 0x6420);
                const uint32_t bO0 = __byte_perm(r[0], r[1], 0x7531);
                const uint32_t bE1 = __byte_perm(r[2], r[3], 0x6420);
                const uint32_t bO1 = __byte_perm(r[2], r[3], 0x7531);
                mma_u8s8(ovE, pa[ks8], bE0, bE1);
                mma_u8s8(ovO, pa[ks8], bO0, bO1);
            }
            o_f[2 * lc][0] = fmaf(static_cast<float>(ovE[0]), ps_a, o_f[2 * lc][0]);
            o_f[2 * lc][1] = fmaf(static_cast<float>(ovE[1]), ps_a, o_f[2 * lc][1]);
            o_f[2 * lc][2] = fmaf(static_cast<float>(ovE[2]), ps_b, o_f[2 * lc][2]);
            o_f[2 * lc][3] = fmaf(static_cast<float>(ovE[3]), ps_b, o_f[2 * lc][3]);
            o_f[2 * lc + 1][0] = fmaf(static_cast<float>(ovO[0]), ps_a, o_f[2 * lc + 1][0]);
            o_f[2 * lc + 1][1] = fmaf(static_cast<float>(ovO[1]), ps_a, o_f[2 * lc + 1][1]);
            o_f[2 * lc + 1][2] = fmaf(static_cast<float>(ovO[2]), ps_b, o_f[2 * lc + 1][2]);
            o_f[2 * lc + 1][3] = fmaf(static_cast<float>(ovO[3]), ps_b, o_f[2 * lc + 1][3]);
        }
        __syncthreads();
    }

    // ── Epilogue ──
    const float inv_l_a = l_i[0] > 0.f ? (1.f / l_i[0]) : 0.f;
    const float inv_l_b = l_i[1] > 0.f ? (1.f / l_i[1]) : 0.f;

    if constexpr (!SPLIT_K) {
        // Reuse s_kv (16384 B = 16 x 256 floats) to stage O_rot, then apply fused WHT-256!
        float* o_sm = reinterpret_cast<float*>(s_kv);
#pragma unroll
        for (int lc = 0; lc < 4; ++lc) {
            const int d0 = (warp * 4 + lc) * 16 + 4 * t4;
            *reinterpret_cast<float4*>(o_sm + gid * kHeadDim + d0) =
                make_float4(o_f[2 * lc][0] * inv_l_a, o_f[2 * lc + 1][0] * inv_l_a,
                            o_f[2 * lc][1] * inv_l_a, o_f[2 * lc + 1][1] * inv_l_a);
            *reinterpret_cast<float4*>(o_sm + (gid + 8) * kHeadDim + d0) =
                make_float4(o_f[2 * lc][2] * inv_l_b, o_f[2 * lc + 1][2] * inv_l_b,
                            o_f[2 * lc][3] * inv_l_b, o_f[2 * lc + 1][3] * inv_l_b);
        }
        __syncthreads();

        for (int r = warp; r < kTileH; r += kWarps) {
            const int h = head_base + r;
            if (h < a.num_heads) {
                float x[8];
                const float4 v0 = *reinterpret_cast<const float4*>(o_sm + r * kHeadDim + 8 * lane);
                const float4 v1 =
                    *reinterpret_cast<const float4*>(o_sm + r * kHeadDim + 8 * lane + 4);
                x[0] = v0.x;
                x[1] = v0.y;
                x[2] = v0.z;
                x[3] = v0.w;
                x[4] = v1.x;
                x[5] = v1.y;
                x[6] = v1.z;
                x[7] = v1.w;
                wht256_warp(x, lane);
                uint8_t* op = reinterpret_cast<uint8_t*>(a.out)
                              + ((size_t)tok * (size_t)a.o_s0 + (size_t)h * (size_t)a.o_s1) * 2;
                store_o8<IS_BF16>(op, 8 * lane, x);
            }
        }
        if (a.write_lse && warp == 0 && t4 == 0) {
            if (row_a_ok) {
                const float lse_a =
                    l_i[0] > 0.f ? (m_i[0] + log2f(l_i[0])) * kLogE2 : INFINITY;
                a.lse_out[(size_t)tok * (size_t)a.lse_s0 + head_base + gid] = lse_a;
            }
            if (row_b_ok) {
                const float lse_b =
                    l_i[1] > 0.f ? (m_i[1] + log2f(l_i[1])) * kLogE2 : INFINITY;
                a.lse_out[(size_t)tok * (size_t)a.lse_s0 + head_base + gid + 8] = lse_b;
            }
        }
    } else {
        // Split-K: write fp32 O_rot partials and natural-log LSE partials.
        float* po_base = reinterpret_cast<float*>(a.out) + (size_t)tok * (size_t)a.o_s0
                         + (size_t)split_id * (size_t)a.o_s1;
#pragma unroll
        for (int lc = 0; lc < 4; ++lc) {
            const int d0 = (warp * 4 + lc) * 16 + 4 * t4;
            if (row_a_ok) {
                *reinterpret_cast<float4*>(po_base + (size_t)(head_base + gid) * (size_t)a.o_s2
                                           + d0) =
                    make_float4(o_f[2 * lc][0] * inv_l_a, o_f[2 * lc + 1][0] * inv_l_a,
                                o_f[2 * lc][1] * inv_l_a, o_f[2 * lc + 1][1] * inv_l_a);
            }
            if (row_b_ok) {
                *reinterpret_cast<float4*>(
                    po_base + (size_t)(head_base + gid + 8) * (size_t)a.o_s2 + d0) =
                    make_float4(o_f[2 * lc][2] * inv_l_b, o_f[2 * lc + 1][2] * inv_l_b,
                                o_f[2 * lc][3] * inv_l_b, o_f[2 * lc + 1][3] * inv_l_b);
            }
        }
        if (warp == 0 && t4 == 0) {
            float* plse_base =
                a.lse_out + (size_t)tok * (size_t)a.lse_s0 + (size_t)split_id * (size_t)a.lse_s1;
            if (row_a_ok) {
                plse_base[head_base + gid] =
                    l_i[0] > 0.f ? (m_i[0] + log2f(l_i[0])) * kLogE2 : -INFINITY;
            }
            if (row_b_ok) {
                plse_base[head_base + gid + 8] =
                    l_i[1] > 0.f ? (m_i[1] + log2f(l_i[1])) * kLogE2 : -INFINITY;
            }
        }
    }
}

}  // namespace

#ifdef TQ_DEVICE_ONLY
[[maybe_unused]] static const void* const tkv_sparse_mqa_k4v4_kernel_table[] = {
    (const void*)sparse_mqa_k4v4_int8_kernel<true, false>,
    (const void*)sparse_mqa_k4v4_int8_kernel<false, false>,
    (const void*)sparse_mqa_k4v4_int8_kernel<true, true>,
    (const void*)sparse_mqa_k4v4_int8_kernel<false, true>,
};
#else
void tq_sparse_mqa_k4v4_int8_fwd(torch::Tensor q, torch::Tensor kv_cache,
                                 torch::Tensor k_centroids, torch::Tensor v_centroids,
                                 torch::Tensor indices, c10::optional<torch::Tensor> topk_length,
                                 torch::Tensor out, c10::optional<torch::Tensor> lse_out,
                                 double sm_scale, int64_t num_splits) {
    TORCH_CHECK(q.is_cuda() && kv_cache.is_cuda() && k_centroids.is_cuda() && v_centroids.is_cuda()
                    && indices.is_cuda() && out.is_cuda(),
                "tq_sparse_mqa_k4v4_int8_fwd: all tensors must be CUDA");
    TORCH_CHECK(q.dim() == 3 && q.size(2) == kHeadDim && q.stride(2) == 1,
                "q must be (T, H, 256), contiguous in last dim");
    TORCH_CHECK(q.scalar_type() == at::kBFloat16 || q.scalar_type() == at::kHalf,
                "q must be bfloat16 or float16");
    TORCH_CHECK(kv_cache.dim() == 2 && kv_cache.size(1) == kRowBytes && kv_cache.stride(1) == 1
                    && kv_cache.scalar_type() == at::kByte,
                "kv_cache must be uint8 (num_kv_rows, 264)");
    TORCH_CHECK(k_centroids.numel() == 16 && v_centroids.numel() == 16
                    && k_centroids.scalar_type() == at::kFloat
                    && v_centroids.scalar_type() == at::kFloat && k_centroids.is_contiguous()
                    && v_centroids.is_contiguous(),
                "centroids must be contiguous float32 (16,)");
    TORCH_CHECK(indices.dim() == 2 && indices.scalar_type() == at::kInt && indices.stride(1) == 1,
                "indices must be int32 (T, topk), contiguous in topk");

    const int64_t T = q.size(0);
    const int64_t H = q.size(1);
    const int64_t topk = indices.size(1);
    if (T == 0 || H == 0) {
        return;
    }

    SparseMqaK4V4Args a{};
    a.q = q.data_ptr();
    a.kv = kv_cache.data_ptr<uint8_t>();
    a.k_cb = k_centroids.data_ptr<float>();
    a.v_cb = v_centroids.data_ptr<float>();
    a.indices = indices.data_ptr<int32_t>();
    if (topk_length.has_value() && topk_length->defined()) {
        TORCH_CHECK(topk_length->is_cuda() && topk_length->scalar_type() == at::kInt
                        && topk_length->is_contiguous() && topk_length->size(0) >= T,
                    "topk_length must be contiguous CUDA int32 (T,)");
        a.topk_len = topk_length->data_ptr<int32_t>();
    }
    a.out = out.data_ptr();
    a.q_s0 = q.stride(0);
    a.q_s1 = q.stride(1);
    a.kv_s0 = kv_cache.stride(0);
    a.idx_s0 = indices.stride(0);
    a.sm_scale_log2 = static_cast<float>(sm_scale * static_cast<double>(kLog2E));
    a.num_heads = static_cast<int>(H);
    a.topk = static_cast<int>(topk);
    a.num_kv_rows = static_cast<int>(kv_cache.size(0));
    a.num_splits = static_cast<int>(num_splits);

    const int head_blocks = static_cast<int>((H + kTileH - 1) / kTileH);
    const bool is_bf16 = q.scalar_type() == at::kBFloat16;
    cudaStream_t stream = c10::cuda::getCurrentCUDAStream();

    if (num_splits <= 1) {
        TORCH_CHECK(out.dim() == 3 && out.sizes() == q.sizes() && out.stride(2) == 1
                        && out.scalar_type() == q.scalar_type(),
                    "out must match q shape and dtype when num_splits == 1");
        a.o_s0 = out.stride(0);
        a.o_s1 = out.stride(1);
        if (lse_out.has_value() && lse_out->defined()) {
            TORCH_CHECK(lse_out->is_cuda() && lse_out->scalar_type() == at::kFloat
                            && lse_out->dim() == 2 && lse_out->size(0) == T
                            && lse_out->size(1) == H && lse_out->stride(1) == 1,
                        "lse_out must be CUDA float32 (T, H)");
            a.lse_out = lse_out->data_ptr<float>();
            a.lse_s0 = lse_out->stride(0);
            a.write_lse = 1;
        }
        dim3 grid(static_cast<unsigned>(T), static_cast<unsigned>(head_blocks));
        if (is_bf16) {
            sparse_mqa_k4v4_int8_kernel<true, false><<<grid, kThreads, 0, stream>>>(a);
        } else {
            sparse_mqa_k4v4_int8_kernel<false, false><<<grid, kThreads, 0, stream>>>(a);
        }
    } else {
        TORCH_CHECK(out.dim() == 4 && out.scalar_type() == at::kFloat && out.stride(3) == 1
                        && out.size(0) == T && out.size(1) == num_splits && out.size(2) == H
                        && out.size(3) == kHeadDim,
                    "partial out must be float32 (T, splits, H, 256)");
        TORCH_CHECK(lse_out.has_value() && lse_out->defined() && lse_out->is_cuda()
                        && lse_out->scalar_type() == at::kFloat && lse_out->dim() == 3
                        && lse_out->size(0) == T && lse_out->size(1) == num_splits
                        && lse_out->size(2) == H && lse_out->stride(2) == 1,
                    "partial lse_out must be float32 (T, splits, H)");
        a.o_s0 = out.stride(0);
        a.o_s1 = out.stride(1);
        a.o_s2 = out.stride(2);
        a.lse_out = lse_out->data_ptr<float>();
        a.lse_s0 = lse_out->stride(0);
        a.lse_s1 = lse_out->stride(1);
        a.write_lse = 1;
        dim3 grid(static_cast<unsigned>(T), static_cast<unsigned>(num_splits),
                  static_cast<unsigned>(head_blocks));
        if (is_bf16) {
            sparse_mqa_k4v4_int8_kernel<true, true><<<grid, kThreads, 0, stream>>>(a);
        } else {
            sparse_mqa_k4v4_int8_kernel<false, true><<<grid, kThreads, 0, stream>>>(a);
        }
    }
    C10_CUDA_KERNEL_LAUNCH_CHECK();
}
#endif
