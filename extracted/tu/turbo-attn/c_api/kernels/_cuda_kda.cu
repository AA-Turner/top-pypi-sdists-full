// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Native CUDA port of KDA (Kimi Delta Attention) Triton kernels:
//   - tkv_kda_decode_logits_bf16_kernel  (1:1 port of _kda_decode_logits.py::_decode_logits)
//   - tkv_kda_linear_chain_bf16_kernel   (multi-token speculative chain over indexed state)
//   - tkv_kda_causal_conv4_bf16_kernel   (indexed K=4 causal conv + prior + SiLU)
//
// Torch-free device-only fatbin (-fatbin -compress-mode=none).

#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>
#include <math.h>
#include <stdint.h>

namespace {

template <typename T>
__device__ __forceinline__ float to_f32(T x);
template <>
__device__ __forceinline__ float to_f32(__nv_bfloat16 x) { return __bfloat162float(x); }
template <>
__device__ __forceinline__ float to_f32(__half x) { return __half2float(x); }

template <typename T>
__device__ __forceinline__ T from_f32(float x);
template <>
__device__ __forceinline__ __nv_bfloat16 from_f32<__nv_bfloat16>(float x) { return __float2bfloat16(x); }
template <>
__device__ __forceinline__ __half from_f32<__half>(float x) { return __float2half(x); }

__device__ __forceinline__ float load_beta_val(const void* beta, int64_t idx, int32_t beta_dtype)
{
    if (beta_dtype == 0) return static_cast<const float*>(beta)[idx];
    if (beta_dtype == 1) return __bfloat162float(static_cast<const __nv_bfloat16*>(beta)[idx]);
    return __half2float(static_cast<const __half*>(beta)[idx]);
}

__device__ __forceinline__ float warp_sum(float v)
{
    #pragma unroll
    for (int offset = 16; offset > 0; offset >>= 1) {
        v += __shfl_xor_sync(0xffffffff, v, offset);
    }
    return v;
}

__device__ __forceinline__ float softplus_f32(float x)
{
    return x > 20.0f ? x : log1pf(expf(x));
}

__device__ __forceinline__ float sigmoid_rn(float x)
{
    return __fdividef(1.0f, 1.0f + expf(-x));
}

// One KDA recurrent step for one value row (32 lanes x 4 elements = DK=128)
__device__ __forceinline__ float kda_step_row128(
    float h[4],
    const __nv_bfloat16* __restrict__ q_ptr,
    const __nv_bfloat16* __restrict__ k_ptr,
    float v_val,
    const __nv_bfloat16* __restrict__ g_ptr,
    const float* __restrict__ bias_ptr,
    float a_val,
    float beta_logit,
    int32_t has_lower,
    float lower_bound,
    int32_t use_qk_l2norm,
    float q_scale)
{
    const int lane = threadIdx.x & 31;
    float q[4], k[4], g[4], bias[4];
    float q2 = 0.0f, k2 = 0.0f;
    #pragma unroll
    for (int e = 0; e < 4; ++e) {
        int d = lane * 4 + e;
        q[e] = __bfloat162float(q_ptr[d]);
        k[e] = __bfloat162float(k_ptr[d]);
        g[e] = __bfloat162float(g_ptr[d]);
        bias[e] = bias_ptr[d];
        q2 += q[e] * q[e];
        k2 += k[e] * k[e];
    }
    if (use_qk_l2norm) {
        float inv_q = rsqrtf(warp_sum(q2) + 1e-6f);
        float inv_k = rsqrtf(warp_sum(k2) + 1e-6f);
        #pragma unroll
        for (int e = 0; e < 4; ++e) {
            q[e] *= inv_q;
            k[e] *= inv_k;
        }
    }
    const float exp_a = expf(a_val);
    float hk_part = 0.0f;
    #pragma unroll
    for (int e = 0; e < 4; ++e) {
        q[e] *= q_scale;
        float x = g[e] + bias[e];
        float decay = has_lower ? (lower_bound * sigmoid_rn(exp_a * x))
                                : (-exp_a * softplus_f32(x));
        h[e] *= expf(decay);
        hk_part += h[e] * k[e];
    }
    float hk = warp_sum(hk_part);
    float beta = sigmoid_rn(beta_logit);
    float v_new = (v_val - hk) * beta;
    float out_part = 0.0f;
    #pragma unroll
    for (int e = 0; e < 4; ++e) {
        h[e] += v_new * k[e];
        out_part += h[e] * q[e];
    }
    return warp_sum(out_part);
}

}  // namespace

extern "C" {

// Single-token KDA decode (DK=128, DV=128):
// Grid: (batch * HV * (DV / WARPS_PER_BLOCK)), Block: (32, WARPS_PER_BLOCK)
// Each warp owns one value row v_idx in [0, DV) of (seq, head).
__global__ void __launch_bounds__(128, 4) tkv_kda_decode_logits_bf16_kernel(
    const __nv_bfloat16* __restrict__ Q,
    const __nv_bfloat16* __restrict__ K,
    const __nv_bfloat16* __restrict__ V,
    const __nv_bfloat16* __restrict__ G,
    const __nv_bfloat16* __restrict__ BETA,
    const float* __restrict__ A_log,
    const float* __restrict__ dt_bias,
    float* __restrict__ STATE,  // [num_slots, HV, DV, DK] fp32
    const void* __restrict__ SLOTS,
    __nv_bfloat16* __restrict__ OUT,
    int64_t q_row, int64_t k_row, int64_t v_row, int64_t g_row,
    int64_t beta_row, int64_t beta_head, int64_t slot_stride, int64_t state_row,
    int32_t H, int32_t HV, int32_t DK, int32_t DV,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm, float q_scale,
    int32_t slots_is_i64)
{
    constexpr int kWarpsPerBlock = 4;
    const int warp_id = threadIdx.y;
    const int lane = threadIdx.x;
    const int v_tiles = DV / kWarpsPerBlock;
    const int pid = blockIdx.x;
    const int v_tile = pid % v_tiles;
    const int head = (pid / v_tiles) % HV;
    const int seq = pid / (v_tiles * HV);
    const int v_idx = v_tile * kWarpsPerBlock + warp_id;
    const int q_head = head / (HV / H);

    const int64_t slot = slots_is_i64
                             ? static_cast<const int64_t*>(SLOTS)[seq * slot_stride]
                             : static_cast<int64_t>(static_cast<const int32_t*>(SLOTS)[seq * slot_stride]);
    if (slot < 0) return;

    float* h_row = STATE + slot * state_row + ((int64_t)head * DV + v_idx) * DK;
    float h[4];
    *reinterpret_cast<float4*>(h) = *reinterpret_cast<const float4*>(h_row + lane * 4);

    const __nv_bfloat16* q_p = Q + seq * q_row + (int64_t)q_head * DK;
    const __nv_bfloat16* k_p = K + seq * k_row + (int64_t)q_head * DK;
    const __nv_bfloat16* g_p = G + seq * g_row + (int64_t)head * DK;
    const float* bias_p = dt_bias + (int64_t)head * DK;
    const float v_val = __bfloat162float(V[seq * v_row + (int64_t)head * DV + v_idx]);
    const float a_val = A_log[head];
    const float logit = __bfloat162float(BETA[seq * beta_row + head * beta_head]);

    float out_v = kda_step_row128(
        h, q_p, k_p, v_val, g_p, bias_p, a_val, logit,
        has_lower, lower_bound, use_qk_l2norm, q_scale);

    *reinterpret_cast<float4*>(h_row + lane * 4) = *reinterpret_cast<const float4*>(h);
    if (lane == 0) {
        OUT[(seq * HV + head) * DV + v_idx] = __float2bfloat16(out_v);
    }
}

// Multi-token KDA linear chain (T tokens per sequence, DK=128, DV=128)
__global__ void __launch_bounds__(128, 4) tkv_kda_linear_chain_bf16_kernel(
    const __nv_bfloat16* __restrict__ Q,
    const __nv_bfloat16* __restrict__ K,
    const __nv_bfloat16* __restrict__ V,
    const __nv_bfloat16* __restrict__ G,
    const __nv_bfloat16* __restrict__ BETA,
    const float* __restrict__ A_log,
    const float* __restrict__ dt_bias,
    float* __restrict__ STATE,
    const void* __restrict__ SLOTS,
    __nv_bfloat16* __restrict__ OUT,
    int32_t T,
    int64_t q_seq, int64_t q_tok,
    int64_t k_seq, int64_t k_tok,
    int64_t v_seq, int64_t v_tok,
    int64_t g_seq, int64_t g_tok,
    int64_t b_seq, int64_t b_tok,
    int64_t slot_stride, int64_t state_row,
    int32_t H, int32_t HV, int32_t DK, int32_t DV,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm, float q_scale,
    int32_t write_back_state, int32_t slots_is_i64)
{
    constexpr int kWarpsPerBlock = 4;
    const int warp_id = threadIdx.y;
    const int lane = threadIdx.x;
    const int v_tiles = DV / kWarpsPerBlock;
    const int pid = blockIdx.x;
    const int v_tile = pid % v_tiles;
    const int head = (pid / v_tiles) % HV;
    const int seq = pid / (v_tiles * HV);
    const int v_idx = v_tile * kWarpsPerBlock + warp_id;
    const int q_head = head / (HV / H);

    const int64_t slot = slots_is_i64
                             ? static_cast<const int64_t*>(SLOTS)[seq * slot_stride]
                             : static_cast<int64_t>(static_cast<const int32_t*>(SLOTS)[seq * slot_stride]);
    if (slot < 0) return;

    float* h_row = STATE + slot * state_row + ((int64_t)head * DV + v_idx) * DK;
    float h[4];
    *reinterpret_cast<float4*>(h) = *reinterpret_cast<const float4*>(h_row + lane * 4);

    const float* bias_p = dt_bias + (int64_t)head * DK;
    const float a_val = A_log[head];

    for (int32_t t = 0; t < T; ++t) {
        const __nv_bfloat16* q_p = Q + seq * q_seq + t * q_tok + (int64_t)q_head * DK;
        const __nv_bfloat16* k_p = K + seq * k_seq + t * k_tok + (int64_t)q_head * DK;
        const __nv_bfloat16* g_p = G + seq * g_seq + t * g_tok + (int64_t)head * DK;
        const float v_val = __bfloat162float(V[seq * v_seq + t * v_tok + (int64_t)head * DV + v_idx]);
        const float logit = __bfloat162float(BETA[seq * b_seq + t * b_tok + head]);
        float out_v = kda_step_row128(
            h, q_p, k_p, v_val, g_p, bias_p, a_val, logit,
            has_lower, lower_bound, use_qk_l2norm, q_scale);
        if (lane == 0) {
            OUT[((seq * T + t) * HV + head) * DV + v_idx] = __float2bfloat16(out_v);
        }
    }
    if (write_back_state) {
        *reinterpret_cast<float4*>(h_row + lane * 4) = *reinterpret_cast<const float4*>(h);
    }
}

// Indexed K=4 causal convolution with prior history + SiLU (matches kda_conv.py)
// Grid: (total_tokens, (C + 127) / 128), Block: (128)
__global__ void __launch_bounds__(128, 4) tkv_kda_causal_conv4_bf16_kernel(
    const __nv_bfloat16* __restrict__ x_ptr,     // [T_total, C]
    const __nv_bfloat16* __restrict__ w_ptr,     // [C, 4]
    const __nv_bfloat16* __restrict__ prior_ptr, // [num_slots, C, 4]
    const int32_t* __restrict__ cu_ptr,          // [B + 1]
    const int32_t* __restrict__ slots,           // [B]
    const uint8_t* __restrict__ has_initial,     // [B]
    __nv_bfloat16* __restrict__ out_ptr,         // [T_total, C]
    int32_t B, int32_t C,
    int64_t stride_x_t, int64_t stride_w_c,
    int64_t stride_prior_b, int64_t stride_prior_c)
{
    int32_t tok = blockIdx.x;
    int32_t c = blockIdx.y * blockDim.x + threadIdx.x;
    if (c >= C) return;

    // Binary search cu_ptr for sequence row
    int32_t lo = 0, hi = B;
    while (lo < hi) {
        int32_t mid = (lo + hi) >> 1;
        if (cu_ptr[mid + 1] <= tok) lo = mid + 1;
        else hi = mid;
    }
    int32_t seq = lo < B ? lo : (B - 1);
    int32_t t0 = cu_ptr[seq];
    int32_t local_t = tok - t0;
    int64_t slot = (int64_t)slots[seq];
    float has_p = has_initial[seq] ? 1.0f : 0.0f;

    float acc = 0.0f;
    #pragma unroll
    for (int tap = 0; tap < 4; ++tap) {
        int32_t pos = local_t + tap - 3;
        float val = 0.0f;
        if (pos >= 0) {
            val = __bfloat162float(x_ptr[(int64_t)(t0 + pos) * stride_x_t + c]);
        } else {
            int32_t pc = pos + 4;
            if (pc >= 0 && slot >= 0) {
                val = __bfloat162float(prior_ptr[slot * stride_prior_b + c * stride_prior_c + pc]) * has_p;
            }
        }
        float w = __bfloat162float(w_ptr[c * stride_w_c + tap]);
        acc += w * val;
    }
    // SiLU
    acc = acc * sigmoid_rn(acc);
    out_ptr[(int64_t)tok * C + c] = __float2bfloat16(acc);
}

}  // extern "C"

namespace {

template <typename IO_T>
__device__ __forceinline__ void kda_varlen_prefill_impl(
    const IO_T* __restrict__ Q,
    const IO_T* __restrict__ K,
    const IO_T* __restrict__ V,
    const IO_T* __restrict__ G,
    const void* __restrict__ BETA,
    const float* __restrict__ A_log,
    const float* __restrict__ dt_bias,
    float* __restrict__ STATE,
    const void* __restrict__ SLOTS,
    const void* __restrict__ CU,
    IO_T* __restrict__ OUT,
    const int32_t* __restrict__ EMIT_TABLE,
    float* __restrict__ EMIT_OUT,
    int32_t H, int32_t HV, int32_t DK, int32_t DV,
    int64_t state_row, int32_t emit_rows, int64_t emit_stride, int32_t emit_lanes,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm, float q_scale,
    int32_t beta_dtype, int32_t slots_is_i64, int32_t cu_is_i64)
{
    constexpr int kWarpsPerBlock = 8;
    const int warp_id = threadIdx.y;
    const int lane = threadIdx.x;
    const int tid = warp_id * 32 + lane;
    const int v_tiles = DV / kWarpsPerBlock;  // 16
    const int pid = blockIdx.x;
    const int v_tile = pid % v_tiles;
    const int head = (pid / v_tiles) % HV;
    const int seq = pid / (v_tiles * HV);
    const int v_idx = v_tile * kWarpsPerBlock + warp_id;
    const int q_head = head / (HV / H);

    const int64_t slot = slots_is_i64
                             ? static_cast<const int64_t*>(SLOTS)[seq]
                             : static_cast<int64_t>(static_cast<const int32_t*>(SLOTS)[seq]);
    if (slot < 0) return;

    const int64_t bos = cu_is_i64
                            ? static_cast<const int64_t*>(CU)[seq]
                            : static_cast<int64_t>(static_cast<const int32_t*>(CU)[seq]);
    const int64_t eos = cu_is_i64
                            ? static_cast<const int64_t*>(CU)[seq + 1]
                            : static_cast<int64_t>(static_cast<const int32_t*>(CU)[seq + 1]);
    const int32_t T = static_cast<int32_t>(eos - bos);
    const int32_t NT = (T + 63) >> 6;

    float* h_row = STATE + slot * state_row + ((int64_t)head * DV + v_idx) * DK;
    float h[4];
    *reinterpret_cast<float4*>(h) = *reinterpret_cast<const float4*>(h_row + lane * 4);

    int32_t i_emit0 = -1, i_emit1 = -1;
    int64_t s_emit0 = 0, s_emit1 = 0;
    if (emit_lanes >= 1 && EMIT_TABLE != nullptr && EMIT_OUT != nullptr) {
        i_emit0 = EMIT_TABLE[seq];
        s_emit0 = static_cast<int64_t>(EMIT_TABLE[emit_rows + seq]);
        if (emit_lanes >= 2) {
            i_emit1 = EMIT_TABLE[2 * emit_rows + seq];
            s_emit1 = static_cast<int64_t>(EMIT_TABLE[3 * emit_rows + seq]);
        }
    }

    auto maybe_emit = [&](int32_t chunk_id) {
        if (emit_lanes >= 1 && i_emit0 == chunk_id) {
            float* ep = EMIT_OUT + s_emit0 * emit_stride + ((int64_t)head * DV + v_idx) * DK;
            *reinterpret_cast<float4*>(ep + lane * 4) = *reinterpret_cast<const float4*>(h);
        }
        if (emit_lanes >= 2 && i_emit1 == chunk_id) {
            float* ep = EMIT_OUT + s_emit1 * emit_stride + ((int64_t)head * DV + v_idx) * DK;
            *reinterpret_cast<float4*>(ep + lane * 4) = *reinterpret_cast<const float4*>(h);
        }
    };

    const float exp_a = expf(A_log[head]);
    const float bias_d = (tid < 128 && dt_bias != nullptr) ? dt_bias[(int64_t)head * 128 + tid] : 0.0f;

    __shared__ float s_q[2][128];
    __shared__ float s_k[2][128];
    __shared__ float s_d[2][128];
    __shared__ float s_q2[2][4];
    __shared__ float s_k2[2][4];

    for (int32_t t = 0; t < T; ++t) {
        if (emit_lanes > 0 && (t & 63) == 0) {
            maybe_emit(t >> 6);
        }
        const int64_t tok = bos + t;
        const int buf = t & 1;

        if (tid < 128) {
            const float qv = to_f32(Q[(tok * H + q_head) * 128 + tid]);
            const float kv = to_f32(K[(tok * H + q_head) * 128 + tid]);
            const float gv = to_f32(G[(tok * HV + head) * 128 + tid]);
            s_q[buf][tid] = qv;
            s_k[buf][tid] = kv;
            if (use_qk_l2norm) {
                const float q2 = warp_sum(qv * qv);
                const float k2 = warp_sum(kv * kv);
                if (lane == 0) {
                    s_q2[buf][warp_id] = q2;
                    s_k2[buf][warp_id] = k2;
                }
            }
            const float x = gv + bias_d;
            const float decay = has_lower ? (lower_bound * sigmoid_rn(exp_a * x))
                                          : (-exp_a * softplus_f32(x));
            s_d[buf][tid] = expf(decay);
        }
        __syncthreads();

        const float inv_q = use_qk_l2norm
                                ? (rsqrtf(s_q2[buf][0] + s_q2[buf][1] + s_q2[buf][2] + s_q2[buf][3] + 1e-6f) * q_scale)
                                : q_scale;
        const float inv_k = use_qk_l2norm
                                ? rsqrtf(s_k2[buf][0] + s_k2[buf][1] + s_k2[buf][2] + s_k2[buf][3] + 1e-6f)
                                : 1.0f;

        const float4 q4 = *reinterpret_cast<const float4*>(&s_q[buf][lane * 4]);
        const float4 k4 = *reinterpret_cast<const float4*>(&s_k[buf][lane * 4]);
        const float4 d4 = *reinterpret_cast<const float4*>(&s_d[buf][lane * 4]);

        const float k0 = k4.x * inv_k;
        const float k1 = k4.y * inv_k;
        const float k2 = k4.z * inv_k;
        const float k3 = k4.w * inv_k;

        h[0] *= d4.x;
        h[1] *= d4.y;
        h[2] *= d4.z;
        h[3] *= d4.w;

        const float hk = warp_sum(h[0] * k0 + h[1] * k1 + h[2] * k2 + h[3] * k3);
        const float v_val = to_f32(V[(tok * HV + head) * 128 + v_idx]);
        const float beta_val = load_beta_val(BETA, tok * HV + head, beta_dtype);
        const float v_new = (v_val - hk) * beta_val;

        h[0] += v_new * k0;
        h[1] += v_new * k1;
        h[2] += v_new * k2;
        h[3] += v_new * k3;

        const float out_v = warp_sum((h[0] * q4.x + h[1] * q4.y + h[2] * q4.z + h[3] * q4.w) * inv_q);
        if (lane == 0) {
            OUT[(tok * HV + head) * 128 + v_idx] = from_f32<IO_T>(out_v);
        }
    }

    if (emit_lanes > 0) {
        maybe_emit(NT);
    }
    *reinterpret_cast<float4*>(h_row + lane * 4) = *reinterpret_cast<const float4*>(h);
}

}  // namespace

extern "C" {

__global__ void __launch_bounds__(256, 2) tkv_kda_varlen_prefill_bf16_kernel(
    const __nv_bfloat16* __restrict__ Q,
    const __nv_bfloat16* __restrict__ K,
    const __nv_bfloat16* __restrict__ V,
    const __nv_bfloat16* __restrict__ G,
    const void* __restrict__ BETA,
    const float* __restrict__ A_log,
    const float* __restrict__ dt_bias,
    float* __restrict__ STATE,
    const void* __restrict__ SLOTS,
    const void* __restrict__ CU,
    __nv_bfloat16* __restrict__ OUT,
    const int32_t* __restrict__ EMIT_TABLE,
    float* __restrict__ EMIT_OUT,
    int32_t H, int32_t HV, int32_t DK, int32_t DV,
    int64_t state_row, int32_t emit_rows, int64_t emit_stride, int32_t emit_lanes,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm, float q_scale,
    int32_t beta_dtype, int32_t slots_is_i64, int32_t cu_is_i64)
{
    kda_varlen_prefill_impl<__nv_bfloat16>(
        Q, K, V, G, BETA, A_log, dt_bias, STATE, SLOTS, CU, OUT, EMIT_TABLE, EMIT_OUT,
        H, HV, DK, DV, state_row, emit_rows, emit_stride, emit_lanes,
        has_lower, lower_bound, use_qk_l2norm, q_scale, beta_dtype, slots_is_i64, cu_is_i64);
}

__global__ void __launch_bounds__(256, 2) tkv_kda_varlen_prefill_fp16_kernel(
    const __half* __restrict__ Q,
    const __half* __restrict__ K,
    const __half* __restrict__ V,
    const __half* __restrict__ G,
    const void* __restrict__ BETA,
    const float* __restrict__ A_log,
    const float* __restrict__ dt_bias,
    float* __restrict__ STATE,
    const void* __restrict__ SLOTS,
    const void* __restrict__ CU,
    __half* __restrict__ OUT,
    const int32_t* __restrict__ EMIT_TABLE,
    float* __restrict__ EMIT_OUT,
    int32_t H, int32_t HV, int32_t DK, int32_t DV,
    int64_t state_row, int32_t emit_rows, int64_t emit_stride, int32_t emit_lanes,
    int32_t has_lower, float lower_bound, int32_t use_qk_l2norm, float q_scale,
    int32_t beta_dtype, int32_t slots_is_i64, int32_t cu_is_i64)
{
    kda_varlen_prefill_impl<__half>(
        Q, K, V, G, BETA, A_log, dt_bias, STATE, SLOTS, CU, OUT, EMIT_TABLE, EMIT_OUT,
        H, HV, DK, DV, state_row, emit_rows, emit_stride, emit_lanes,
        has_lower, lower_bound, use_qk_l2norm, q_scale, beta_dtype, slots_is_i64, cu_is_i64);
}

}  // extern "C"
