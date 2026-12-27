// SPDX-License-Identifier: Apache-2.0
// One 64-key split and 64 GQA rows per block. Only for a bounded single
// sequence. Its physical table width must fit in gridDim.y * 64.
#include <cuda_bf16.h>

#include "_tkv_aux_meta.h"
#include "_tkv_pdl.cuh"
template <int... V>
__global__ void tkv_compact_meta_kernel() {}
template __global__ void
tkv_compact_meta_kernel<TKV_AUX_META_ABI, TKV_DIM, TKV_PAGE, TKV_AUX_META_END>();
constexpr int D = TKV_DIM, page = TKV_PAGE, NW = 4, H = 2048 / D;
static_assert((D == 128 || D == 256) && (page == 4 || page == 128));

using bf = __nv_bfloat16;
using u = unsigned;
__device__ float max4(float x) {
  x = fmaxf(x, __shfl_xor_sync(~0, x, 1));
  return fmaxf(x, __shfl_xor_sync(~0, x, 2));
}
__device__ float sum4(float x) {
  x += __shfl_xor_sync(~0, x, 1);
  return x + __shfl_xor_sync(~0, x, 2);
}
__device__ u pack(float a, float b, float c, float d, float s) {
  return (__float2int_rn(a * s) & 255) | ((__float2int_rn(b * s) & 255) << 8) |
         ((__float2int_rn(c * s) & 255) << 16) | (u(__float2int_rn(d * s)) << 24);
}
__global__ void __launch_bounds__(32 * NW)
    compact_verify_strided(const bf* __restrict__ q, const unsigned char* __restrict__ cache,
                   const short* __restrict__ kt, const short* __restrict__ vt,
                   const int* __restrict__ table, float* __restrict__ parts,
                   float* __restrict__ lse, const int* __restrict__ cu_k, int page_stride, int T,
                   float sm, float k_unit, float v_unit, const signed char* __restrict__ rq,
                   const float* __restrict__ rs, const int* __restrict__ tag, int w, int entries) {
  __shared__ u K[64][D / 4], V[16][D + 8];
  __shared__ float kn[64], vn[64];
  int tid = threadIdx.x, l = tid % 32, r = l / 4, j = l % 4, kv = blockIdx.x % 2;
  int n = cu_k[1] - cu_k[0], G = gridDim.y, s = blockIdx.y;

  int row = (blockIdx.x / 2 * NW + tid / 32) * 16 + r;
  int idx[2], pid[2];
#pragma unroll
  for (int a = 0; a < 2; a++) {
    int x = row + a * 8;
    idx[a] = ((x / H) * 2 + kv) * H + x % H;
    pid[a] = idx[a] * G + s;
  }
  // Pre-wait metadata preload: cu_k and table are step-static and ready before
  // the preceding Q-rotation / compress_store finishes.
  const int warp = tid / 32, base = s * 64 + warp * 16;
  int p_norm = 0, pageid = 0;
  if (s * 64 < n) {
    if (l < 16 && base + l < n) p_norm = table[(base + l) / page];
    pageid = table[min(base + l / 8 * 4, n - 1) / page];
  }
  tkv_pdl_wait();
  if (s * 64 >= n) {
    tkv_pdl_launch_dependents();
#pragma unroll
    for (int a = 0; a < 2; a++) {
      if ((row + a * 8) / H < T && j == 0) lse[pid[a]] = -INFINITY;
    }
    return;
  }
  float qs[2];
  u Q[D / 32][4] = {};
#pragma unroll
  for (int a = 0; a < 2; a++) {
    int x = row + a * 8;
    if (x / H >= T) {
      qs[a] = 0.f;
      continue;
    }
    float f[D / 4], mx = 1.e-20f;
#pragma unroll
    for (int k = 0; k < D / 16; k++) {
      uint2 raw = *(const uint2*)(q + idx[a] * D + k * 16 + j * 4);
      __nv_bfloat162 b0 = *reinterpret_cast<const __nv_bfloat162*>(&raw.x);
      __nv_bfloat162 b1 = *reinterpret_cast<const __nv_bfloat162*>(&raw.y);
      float2 f0 = __bfloat1622float2(b0);
      float2 f1 = __bfloat1622float2(b1);
      f[k * 4 + 0] = f0.x;
      f[k * 4 + 1] = f0.y;
      f[k * 4 + 2] = f1.x;
      f[k * 4 + 3] = f1.y;
      mx = fmaxf(mx, fmaxf(fmaxf(fabsf(f0.x), fabsf(f0.y)), fmaxf(fabsf(f1.x), fabsf(f1.y))));
    }
    float scale = max4(mx) / 127.f;
    qs[a] = scale * k_unit * sm;
#pragma unroll
    for (int k = 0; k < D / 16; k++)
      Q[k / 2][2 * (k % 2) + a] =
          pack(f[k * 4], f[k * 4 + 1], f[k * 4 + 2], f[k * 4 + 3], 1.f / scale);
  }
  float out[D / 8][4] = {};
  {
    int tile = s;
    // page=4 row format or a page-tail allocation with page divisible by 16.
    int bytes = 2 * D + (page == 4 ? 16 : 8);
    int code = page == 4 ? bytes : 2 * D;
    int hit = -1;
    // One warp owns a 16-token chunk. All lane exchanges stay in this warp.
    if (l < 16) {
      int t = base + l;
      float a = 0, c = 0;
      if (t < n) {
        int p = p_norm;
        const bf* norm =
            (const bf*)(cache + size_t(p) * page_stride +
                        (page == 4 ? t % page * bytes + 2 * D : page * 2 * D + t % page * 8));
        a = float(norm[kv]);
        c = float(norm[kv + 2]);
        int slot = p * page + t % page, h = (slot >> 4) & 65535;
        if (page == 128 && w != 0 &&
            (w < 0 ? ((u(tag[entries + 65536 + h / 32]) >> (h % 32)) & 1) : t >= n - w)) {
          int loc = tag[entries + h];
          if (unsigned(loc) < unsigned(entries / 16)) {
            int row = loc * 16 + (slot & 15);
            if (tag[row] == slot + 1) {
              hit = row * 2 + kv;
              a = rs[hit] / k_unit;
              c = rs[hit + entries * 2] / v_unit;
            }
          }
        }
      }
      kn[warp * 16 + l] = a;
      vn[warp * 16 + l] = c;
    }
    u hits = __ballot_sync(~0, hit >= 0);
    // All 16 rows are in the same page or in four small pages.
    // Keep the compressed-only specialization free of ring lookups.
    auto load_chunk = [&](bool mixed) {
// Fully unrolling the D256 load spills live query fragments on SM89.
#pragma unroll 16
      for (int i = 0; i < 16 * D / 4; i += 32) {
        int t = (i + l) / (D / 4), d = (i + l) % (D / 4);
        int owner = mixed ? __shfl_sync(~0, hit, t) : -1;
        int p = page == 4 ? __shfl_sync(~0, pageid, (t / 4) * 8) : pageid;
        u val;
        if (mixed && owner >= 0)
          val = *(const u*)(rq + owner * D + d * 4);
        else {
          auto ptr =
              cache + size_t(p) * page_stride + (base + t) % page * code + kv * D / 2 + d * 2;
          u word = *(const unsigned short*)ptr;
          val = u((unsigned short)kt[word & 255]) | (u(kt[word >> 8]) << 16);
        }
        K[warp * 16 + t][d ^ ((t & 7) * 4)] = val;
      }
#pragma unroll
      for (int i = 0; i < 4 * D / 2; i += 32) {
        int g = (i + l) / (D / 2), d = (i + l) % (D / 2);
        u v[4];
#pragma unroll
        for (int a = 0; a < 4; a++) {
          int t = g * 2 + a / 2 * 8 + a % 2;
          int owner = mixed ? __shfl_sync(~0, hit, t) : -1;
          int p = page == 4 ? __shfl_sync(~0, pageid, (t / 4) * 8) : pageid;
          if (mixed && owner >= 0)
            v[a] = *(const unsigned short*)(rq + (entries * 2 + owner) * D + 2 * d);
          else
            v[a] = (unsigned short)
                vt[cache[size_t(p) * page_stride + (base + t) % page * code + kv * D / 2 + D + d]];
        }
        u lo = v[0] | (v[1] << 16), hi = v[2] | (v[3] << 16);
        V[warp * 4 + g][2 * d] = __byte_perm(lo, hi, 0x6420);
        V[warp * 4 + g][2 * d + 1] = __byte_perm(lo, hi, 0x7531);
      }
    };
    if (hits)
      load_chunk(true);
    else
      load_chunk(false);
    __syncthreads();
    // Release PDL early once SMEM staging completes so compact_verify_merge
    // launches onto idle SMs during QK/PV MMA and parts stores.
    tkv_pdl_launch_dependents();
    // m16n8k32 QK consumes signed query and key fragments.
    float logits[2][16];
    float peak[2] = {-1.e30f, -1.e30f};
#pragma unroll
    for (int col = 0; col < 8; col++) {
      int z[4] = {};
#pragma unroll
      for (int k = 0; k < D / 32; k++) {
        int d = (j + k * 8) ^ (r * 4);
        asm("mma.sync.aligned.m16n8k32.row.col.s32.s8.s8.s32 "
            "{%0,%1,%2,%3},{%4,%5,%6,%7},{%8,%9},{%0,%1,%2,%3};"
            : "+r"(z[0]), "+r"(z[1]), "+r"(z[2]), "+r"(z[3])
            : "r"(Q[k][0]), "r"(Q[k][1]), "r"(Q[k][2]), "r"(Q[k][3]), "r"(K[col * 8 + r][d]),
              "r"(K[col * 8 + r][d ^ 4]));
      }
#pragma unroll
      for (int i = 0; i < 4; i++) {
        int a = i / 2, t = col * 8 + j * 2 + i % 2;
        float f =
            tile * 64 + t <= n - T + (row + a * 8) / H ? float(z[i]) * qs[a] * kn[t] : -1.e30f;
        logits[a][col * 2 + i % 2] = f;
        peak[a] = fmaxf(peak[a], f);
      }
    }
    // Quantize positive probabilities after folding in each V norm.
    // The unsigned x signed PV product needs no offset correction.
    u P[2][4];
    float beta[2];
#pragma unroll
    for (int a = 0; a < 2; a++) {
      float m = max4(peak[a]), sum = 0, mx = 1.e-20f;
#pragma unroll
      for (int i = 0; i < 16; i++) {
        float x = logits[a][i];
        float e = x == -1.e30f ? 0.f : __expf(x - m);
        sum += e;
        logits[a][i] = e * vn[i / 2 * 8 + j * 2 + i % 2];
        mx = fmaxf(mx, logits[a][i]);
      }
      float sc = max4(mx) / 255.f;
#pragma unroll
      for (int k = 0; k < 4; k++)
        P[k / 2][(k % 2) * 2 + a] = pack(logits[a][4 * k], logits[a][4 * k + 1],
                                         logits[a][4 * k + 2], logits[a][4 * k + 3], 1.f / sc);
      float den = sum4(sum);
      beta[a] = sc * v_unit / fmaxf(den, 1.e-20f);
      if (j == 0 && (row + a * 8) / H < T) lse[pid[a]] = den > 0 ? m + __logf(den) : -INFINITY;
    }
#pragma unroll
    for (int d = 0; d < D / 8; d++) {
      int z[4] = {};
#pragma unroll
      for (int k = 0; k < 2; k++) {
        asm("mma.sync.aligned.m16n8k32.row.col.s32.u8.s8.s32 "
            "{%0,%1,%2,%3},{%4,%5,%6,%7},{%8,%9},{%0,%1,%2,%3};"
            : "+r"(z[0]), "+r"(z[1]), "+r"(z[2]), "+r"(z[3])
            : "r"(P[k][0]), "r"(P[k][1]), "r"(P[k][2]), "r"(P[k][3]), "r"(V[k * 8 + j][d * 8 + r]),
              "r"(V[k * 8 + 4 + j][d * 8 + r]));
      }
#pragma unroll
      for (int i = 0; i < 4; i++) out[d][i] = float(z[i]) * beta[i / 2];
    }
  }
#pragma unroll
  for (int a = 0; a < 2; a++) {
    if ((row + a * 8) / H < T) {
#pragma unroll
      for (int d = 0; d < D / 8; d++)
        *(float2*)(parts + pid[a] * D + d * 8 + j * 2) =
            make_float2(out[d][a * 2], out[d][a * 2 + 1]);
    }
  }
}

__global__ void __launch_bounds__(32)
    compact_verify_merge(const float* __restrict__ parts, const float* __restrict__ lse,
                         bf* __restrict__ out, int G) {
  int row = blockIdx.x, chunk = blockIdx.y, l = threadIdx.x;
  constexpr int stride4 = D / 4;
  int d4 = chunk * 32 + l;
  const float* lse_row = lse + size_t(row) * G;
  const float4* parts4 = reinterpret_cast<const float4*>(parts) + (size_t(row) * G) * stride4 + d4;
  uint2* out4 = reinterpret_cast<uint2*>(out) + size_t(row) * stride4 + d4;
  tkv_pdl_wait();
  float4 acc = make_float4(0.f, 0.f, 0.f, 0.f);
  float den = 0.f;
  if (G <= 32) {
    float z = l < G ? lse_row[l] : -INFINITY;
    float peak = z;
#pragma unroll
    for (int off = 16; off > 0; off >>= 1) peak = fmaxf(peak, __shfl_xor_sync(~0u, peak, off));
    bool live = z != -INFINITY;
    float w = live ? __expf(z - peak) : 0.f;
    den = w;
#pragma unroll
    for (int off = 16; off > 0; off >>= 1) den += __shfl_xor_sync(~0u, den, off);
    u mask = __ballot_sync(~0u, live);
    while (__popc(mask) >= 4) {
      int s0 = __ffs(mask) - 1; mask &= mask - 1;
      int s1 = __ffs(mask) - 1; mask &= mask - 1;
      int s2 = __ffs(mask) - 1; mask &= mask - 1;
      int s3 = __ffs(mask) - 1; mask &= mask - 1;
      float w0 = __shfl_sync(~0u, w, s0);
      float w1 = __shfl_sync(~0u, w, s1);
      float w2 = __shfl_sync(~0u, w, s2);
      float w3 = __shfl_sync(~0u, w, s3);
      float4 v0 = parts4[size_t(s0) * stride4];
      float4 v1 = parts4[size_t(s1) * stride4];
      float4 v2 = parts4[size_t(s2) * stride4];
      float4 v3 = parts4[size_t(s3) * stride4];
      acc.x += v0.x * w0 + v1.x * w1 + v2.x * w2 + v3.x * w3;
      acc.y += v0.y * w0 + v1.y * w1 + v2.y * w2 + v3.y * w3;
      acc.z += v0.z * w0 + v1.z * w1 + v2.z * w2 + v3.z * w3;
      acc.w += v0.w * w0 + v1.w * w1 + v2.w * w2 + v3.w * w3;
    }
    while (mask) {
      int s = __ffs(mask) - 1;
      mask &= mask - 1;
      float ws = __shfl_sync(~0u, w, s);
      float4 v = parts4[size_t(s) * stride4];
      acc.x += v.x * ws;
      acc.y += v.y * ws;
      acc.z += v.z * ws;
      acc.w += v.w * ws;
    }
  } else {
    float peak = -INFINITY;
    for (int base = 0; base < G; base += 32) {
      float z = (base + l < G) ? lse_row[base + l] : -INFINITY;
      peak = fmaxf(peak, z);
    }
#pragma unroll
    for (int off = 16; off > 0; off >>= 1) peak = fmaxf(peak, __shfl_xor_sync(~0u, peak, off));
    for (int base = 0; base < G; base += 32) {
      float z = (base + l < G) ? lse_row[base + l] : -INFINITY;
      bool live = z != -INFINITY;
      float w = live ? __expf(z - peak) : 0.f;
      float wsum = w;
#pragma unroll
      for (int off = 16; off > 0; off >>= 1) wsum += __shfl_xor_sync(~0u, wsum, off);
      den += wsum;
      u mask = __ballot_sync(~0u, live);
      while (__popc(mask) >= 4) {
        int s0 = __ffs(mask) - 1; mask &= mask - 1;
        int s1 = __ffs(mask) - 1; mask &= mask - 1;
        int s2 = __ffs(mask) - 1; mask &= mask - 1;
        int s3 = __ffs(mask) - 1; mask &= mask - 1;
        float w0 = __shfl_sync(~0u, w, s0);
        float w1 = __shfl_sync(~0u, w, s1);
        float w2 = __shfl_sync(~0u, w, s2);
        float w3 = __shfl_sync(~0u, w, s3);
        float4 v0 = parts4[size_t(base + s0) * stride4];
        float4 v1 = parts4[size_t(base + s1) * stride4];
        float4 v2 = parts4[size_t(base + s2) * stride4];
        float4 v3 = parts4[size_t(base + s3) * stride4];
        acc.x += v0.x * w0 + v1.x * w1 + v2.x * w2 + v3.x * w3;
        acc.y += v0.y * w0 + v1.y * w1 + v2.y * w2 + v3.y * w3;
        acc.z += v0.z * w0 + v1.z * w1 + v2.z * w2 + v3.z * w3;
        acc.w += v0.w * w0 + v1.w * w1 + v2.w * w2 + v3.w * w3;
      }
      while (mask) {
        int s = __ffs(mask) - 1;
        mask &= mask - 1;
        float ws = __shfl_sync(~0u, w, s);
        float4 v = parts4[size_t(base + s) * stride4];
        acc.x += v.x * ws;
        acc.y += v.y * ws;
        acc.z += v.z * ws;
        acc.w += v.w * ws;
      }
    }
  }
  float inv = 1.f / fmaxf(den, 1.e-20f);
  __nv_bfloat162 b0 = __floats2bfloat162_rn(acc.x * inv, acc.y * inv);
  __nv_bfloat162 b1 = __floats2bfloat162_rn(acc.z * inv, acc.w * inv);
  uint2 packed;
  packed.x = *reinterpret_cast<const u*>(&b0);
  packed.y = *reinterpret_cast<const u*>(&b1);
  tkv_pdl_launch_dependents();
  *out4 = packed;
}
