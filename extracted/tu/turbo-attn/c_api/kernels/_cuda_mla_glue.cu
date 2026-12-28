// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Native CUDA port of MLA Triton glue kernels:
//   - tkv/runtime/mla/output_gate.py    (_mla_output_gate)
//   - tkv/runtime/mla/query_rotation.py (_prepare_query)
//   - tkv/runtime/mla/rope.py           (_mla_rope)
//
// Torch-free device-only fatbin (-fatbin -compress-mode=none).

#include <cuda_bf16.h>
#include <cuda_runtime.h>
#include <math.h>
#include <stdint.h>

extern "C" {

// Matches tkv/runtime/mla/output_gate.py::_mla_output_gate (bf16 value & logits)
// Grid: (tokens, heads), Block: (blockDim.x) -> zero 64-bit div/mod + uint4 (8x bf16) vectorized I/O.
__global__ void __launch_bounds__(256) tkv_mla_output_gate_bf16_kernel(
    const __nv_bfloat16* __restrict__ value,
    const __nv_bfloat16* __restrict__ logits,
    __nv_bfloat16* __restrict__ output,
    int64_t elements,
    int32_t heads,
    int32_t width,
    int64_t v_token, int64_t v_head, int64_t v_lane,
    int64_t g_token, int64_t g_head, int64_t g_lane,
    int32_t head_wise)
{
    (void)elements;
    const int64_t token = blockIdx.x;
    const int64_t head = blockIdx.y;
    const __nv_bfloat16* v_row = value + token * v_token + head * v_head;
    const __nv_bfloat16* g_row = logits + token * g_token + head * g_head;
    __nv_bfloat16* o_row = output + (token * heads + head) * width;

    auto gate_bf16 = [](__nv_bfloat16 xv, float p) -> __nv_bfloat16 {
        return __float2bfloat16(__bfloat162float(xv) * p);
    };
    auto sigmoid_bf16 = [](__nv_bfloat16 lv) -> float {
        float sig = __fdividef(1.0f, 1.0f + expf(-__bfloat162float(lv)));
        return __bfloat162float(__float2bfloat16(sig));
    };

    const bool vec_ok = (v_lane == 1) && (head_wise || g_lane == 1) && ((width & 7) == 0)
                        && ((reinterpret_cast<uintptr_t>(v_row) & 15u) == 0u)
                        && ((reinterpret_cast<uintptr_t>(o_row) & 15u) == 0u)
                        && (head_wise || ((reinterpret_cast<uintptr_t>(g_row) & 15u) == 0u));

    if (vec_ok) {
        const float p_head = head_wise ? sigmoid_bf16(g_row[0]) : 0.0f;
        const int32_t vecs = width >> 3;
        const uint4* v4 = reinterpret_cast<const uint4*>(v_row);
        const uint4* g4 = reinterpret_cast<const uint4*>(g_row);
        uint4* o4 = reinterpret_cast<uint4*>(o_row);
        for (int32_t idx = threadIdx.x; idx < vecs; idx += blockDim.x) {
            uint4 vv = v4[idx];
            __nv_bfloat16 vb[8];
            *reinterpret_cast<uint4*>(vb) = vv;
            __nv_bfloat16 ob[8];
            if (head_wise) {
                #pragma unroll
                for (int e = 0; e < 8; ++e) ob[e] = gate_bf16(vb[e], p_head);
            } else {
                uint4 gv = g4[idx];
                __nv_bfloat16 gb[8];
                *reinterpret_cast<uint4*>(gb) = gv;
                #pragma unroll
                for (int e = 0; e < 8; ++e) ob[e] = gate_bf16(vb[e], sigmoid_bf16(gb[e]));
            }
            o4[idx] = *reinterpret_cast<const uint4*>(ob);
        }
        return;
    }

    const float p_head = head_wise ? sigmoid_bf16(g_row[0]) : 0.0f;
    for (int32_t lane = threadIdx.x; lane < width; lane += blockDim.x) {
        float p = head_wise ? p_head : sigmoid_bf16(g_row[lane * g_lane]);
        o_row[lane] = gate_bf16(v_row[lane * v_lane], p);
    }
}

// Matches tkv/runtime/mla/query_rotation.py::_prepare_query (bf16 x & pe, fp32 scale)
__global__ void __launch_bounds__(256) tkv_mla_prepare_query_bf16_kernel(
    const __nv_bfloat16* __restrict__ x,
    const __nv_bfloat16* __restrict__ pe,
    const float* __restrict__ scale,
    float* __restrict__ scaled,
    __nv_bfloat16* __restrict__ rotary,
    int64_t xs0, int64_t xs1, int64_t xs2,
    int64_t ps0, int64_t ps1, int64_t ps2,
    int64_t ss,
    int32_t heads,
    int32_t width,
    int32_t rope_width)
{
    int32_t head = blockIdx.x;
    int32_t batch = blockIdx.y;
    int64_t row = (int64_t)batch * heads + head;
    for (int32_t l = threadIdx.x; l < width; l += blockDim.x) {
        float val = __bfloat162float(x[batch * xs0 + head * xs1 + l * xs2]);
        scaled[row * width + l] = val * scale[l * ss];
    }
    for (int32_t r = threadIdx.x; r < rope_width; r += blockDim.x) {
        rotary[row * rope_width + r] = pe[batch * ps0 + head * ps1 + r * ps2];
    }
}

// Matches tkv/runtime/mla/rope.py::_mla_rope (bf16 q & k, fp32 cos & sin)
__global__ void __launch_bounds__(256) tkv_mla_rope_bf16_kernel(
    const __nv_bfloat16* __restrict__ Q,
    const __nv_bfloat16* __restrict__ K,
    const void* __restrict__ POS,
    const float* __restrict__ COS,
    const float* __restrict__ SIN,
    __nv_bfloat16* __restrict__ OUT_Q,
    __nv_bfloat16* __restrict__ OUT_K,
    int32_t H,
    int32_t D,
    int32_t R,
    int64_t table_rows,
    int64_t q_row, int64_t q_head,
    int64_t k_row,
    int64_t pos_row,
    int64_t cos_row, int64_t sin_row,
    int32_t interleaved,
    int32_t pos_is_i64)
{
    int64_t token = blockIdx.x;
    int32_t head = blockIdx.y;
    int64_t pos = pos_is_i64
                      ? static_cast<const int64_t*>(POS)[token * pos_row]
                      : static_cast<int64_t>(static_cast<const int32_t*>(POS)[token * pos_row]);
    if (pos < 0) pos += table_rows;

    const int32_t half = R >> 1;
    auto rot_lane = [&](const __nv_bfloat16* src, __nv_bfloat16* dst, int32_t lane) {
        int32_t partner = interleaved ? (lane ^ 1) : (lane < half ? lane + half : lane - half);
        bool neg = interleaved ? ((lane & 1) == 0) : (lane < half);
        float c = (pos >= 0 && pos < table_rows) ? COS[pos * cos_row + lane] : 0.0f;
        float s = (pos >= 0 && pos < table_rows) ? SIN[pos * sin_row + lane] : 0.0f;
        float x = __bfloat162float(src[lane]);
        float o = __bfloat162float(src[partner]);
        float res = x * c + (neg ? -o : o) * s;
        dst[lane] = __float2bfloat16(res);
    };

    if (head == H) {
        const __nv_bfloat16* key = K + token * k_row;
        __nv_bfloat16* ok = OUT_K + token * R;
        for (int32_t l = threadIdx.x; l < R; l += blockDim.x) rot_lane(key, ok, l);
    } else {
        const __nv_bfloat16* query = Q + token * q_row + head * q_head;
        __nv_bfloat16* oq = OUT_Q + (token * H + head) * D;
        int32_t prefix = D - R;
        if (((prefix & 7) == 0) && ((reinterpret_cast<uintptr_t>(query) & 15u) == 0u)
            && ((reinterpret_cast<uintptr_t>(oq) & 15u) == 0u)) {
            const int32_t vecs = prefix >> 3;
            const uint4* q4 = reinterpret_cast<const uint4*>(query);
            uint4* o4 = reinterpret_cast<uint4*>(oq);
            for (int32_t p = threadIdx.x; p < vecs; p += blockDim.x) o4[p] = q4[p];
        } else {
            for (int32_t p = threadIdx.x; p < prefix; p += blockDim.x) oq[p] = query[p];
        }
        for (int32_t l = threadIdx.x; l < R; l += blockDim.x) rot_lane(query + prefix, oq + prefix, l);
    }
}

}  // extern "C"
