// SPDX-License-Identifier: Apache-2.0
// Pure-CUDA HMMA (m16n8k16) paged BF16/FP16/FP8 varlen prefill attention.
//
// Zero CuTeDSL / quack / tvm-ffi dependency, zero gather copy, zero transient
// KV buffer. Parameterized on KvLoadPolicy (Bf16KvLoader, Fp16KvLoader,
// Fp8E4M3KvLoader) inside one shared mainloop, supporting D in {64, 128, 256}
// directly and D=512 via warp-pair split-D (2x D=256 sub-tiles, 1.0x FLOPs,
// 0 B spills).
//
// Architecture:
//   * GQA row packing: one CTA owns TILE_M packed (token, q_head) rows of one
//     KV head, reusing every loaded K/V tile across the full GQA group.
//   * Q is register-resident for the entire KV loop (0 SMEM Q loads).
//   * D in {64, 128, 256}: 3-buffer K/V ring in swizzled SMEM (XOR-3 on 16B
//     chunks -> 0 bank conflicts on cp.async, ldmatrix.x4, ldmatrix.x4.trans),
//     overlapping K[j-1] with Q.K[j]^T + softmax and V[j-1] with P.V[j].
//   * D = 512: 4 warp pairs (8 warps, TILE_M = 64, TILE_N = 32), each pair
//     owning 16 rows split across half-0 (dims 0..255) and half-1 (dims
//     256..511), exchanging only the 16x32 FP32 score tile via SMEM.

#include "_turbo_attn_bf16_meta.h"
#include "_turbo_attn_bf16_params.h"

#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>

#if defined(BF16_KV_FMT) && (BF16_KV_FMT == 2)
#include <cuda_fp8.h>
#endif

#include <cstdint>
#include <type_traits>

#ifndef BF16_HEAD_DIM
#define BF16_HEAD_DIM 128
#endif
#ifndef BF16_TILE_M
#define BF16_TILE_M 64
#endif
#ifndef BF16_TILE_N
#if BF16_HEAD_DIM >= 256
#define BF16_TILE_N 32
#else
#define BF16_TILE_N 64
#endif
#endif
// 0 = BF16, 1 = FP16, 2 = FP8 E4M3 (unpacked to BF16 in SMEM), 3 = stored codes (_turbo_attn_bf16_codec.cuh)
#ifndef BF16_KV_FMT
#define BF16_KV_FMT 0
#endif
#ifndef BF16_SOFTCAP
#define BF16_SOFTCAP 0
#endif
#ifndef BF16_ALIBI
#define BF16_ALIBI 0
#endif
// 0 = none, 1 = low-rank factors (total_q, Hq, 16) x (16, E), 2 = logits (total_q, Hq, E)
#ifndef BF16_RELBIAS
#define BF16_RELBIAS 0
#endif
// Warps that only decode stored codes, ahead of the ones that multiply. 0: every warp does both.
#ifndef BF16_DECODE_WARPS
#define BF16_DECODE_WARPS 0
#endif
// K and V tiles in shared memory at a time
#ifndef BF16_RING
#define BF16_RING 3
#endif
#ifndef BF16_MINB
#if BF16_HEAD_DIM == 512 || BF16_TILE_M >= 128
#define BF16_MINB 1
#else
#define BF16_MINB 2
#endif
#endif
#ifndef TKV_SMEM_OPTIN
#define TKV_SMEM_OPTIN 101376
#endif

namespace {

constexpr int D = BF16_HEAD_DIM;
#ifndef BF16_Q_REG
#define BF16_Q_REG ((BF16_HEAD_DIM <= 128) || BF16_TILE_N <= 32)
#endif
constexpr bool Q_IN_REG = (BF16_Q_REG != 0);
// For D <= 128 we have plenty of registers to interleave exp2f inside P.V and double-buffer
// ldmatrix fragments; for D == 256 (Q_IN_REG=1) packing pa before wait(V) lets s_f die early
// and keeps 0 B spills on both sm_89 and sm_120a at 158+ TFLOPS.
constexpr bool INTERLEAVE_PV = (D <= 128);
constexpr bool SPLIT_D = (D == 512);
constexpr int DV = SPLIT_D ? 256 : D;
constexpr int TM = BF16_TILE_M;
constexpr int TN = BF16_TILE_N;
constexpr int NWARPS = SPLIT_D ? (TM / 16) * 2 : (TM / 16);
constexpr int NTHREADS = NWARPS * 32;
constexpr bool DECODES_AHEAD = BF16_DECODE_WARPS > 0;
constexpr int LAUNCH_THREADS = NTHREADS + BF16_DECODE_WARPS * 32;
constexpr int RING = BF16_RING;
static_assert(!DECODES_AHEAD || (BF16_KV_FMT == 3 && BF16_DECODE_WARPS == NWARPS && RING <= 6 && !SPLIT_D),
              "as many warps decode as multiply");
static_assert(RING == 3 || (DECODES_AHEAD && RING > 3), "warps that also decode turn three buffers");
constexpr int BF_ROW = D * 2;          // bytes per key row in SMEM (16-bit elements)
constexpr int CHUNKS = D / 8;          // 16-byte chunks per key row
constexpr int KSTEPS = DV / 16;        // m16n8k16 k-steps per warp
constexpr int NT_S = TN / 8;           // score n-tiles per warp
constexpr int KSTEPS_PV = TN / 16;     // P.V k-steps over TN keys
constexpr int NT_O = DV / 8;           // O n-tiles per warp
constexpr int BUF_BYTES = TN * BF_ROW; // bytes for one K or V tile
constexpr int NPAIRS = SPLIT_D ? (NWARPS / 2) : 0;
// For SPLIT_D: 2 buffers (K, V) + score exchange (NPAIRS * 2 halves * 32 lanes * NT_S * 4 floats).
// For non-SPLIT_D: 3 buffers (K/V ring).
constexpr int SXCHG_FLOATS_PER_WARP = SPLIT_D ? (32 * NT_S * 4) : 0;
constexpr int SXCHG_BYTES = SPLIT_D ? (NWARPS * SXCHG_FLOATS_PER_WARP * 4) : 0;
constexpr int SMEM_BYTES = SPLIT_D ? (2 * BUF_BYTES + SXCHG_BYTES) : (RING * BUF_BYTES);

static_assert(D == 64 || D == 128 || D == 256 || D == 512, "D must be 64, 128, 256, or 512");
static_assert(TN % 16 == 0 && TN >= 16, "TN must be a multiple of 16");
static_assert(TM % 16 == 0 && NTHREADS >= CHUNKS && (NTHREADS % CHUNKS == 0), "producer geometry");
static_assert(SMEM_BYTES <= TKV_SMEM_OPTIN, "SMEM exceeds opt-in limit");
constexpr tkv_bf16::Shape PLANNED = tkv_bf16::shape_of(D);
static_assert(DECODES_AHEAD || TM != PLANNED.tile_m || TN != PLANNED.tile_n ||
                  (NTHREADS == PLANNED.threads && SMEM_BYTES == (int)PLANNED.smem),
              "the planner launches this tile with another block or shared memory size");
static_assert(!(BF16_RELBIAS && (BF16_SOFTCAP || BF16_ALIBI)),
              "rel_bias is exclusive with softcap and alibi");

constexpr int ROWS_PER_PASS = NTHREADS / CHUNKS;
constexpr int PASSES = (TN + ROWS_PER_PASS - 1) / ROWS_PER_PASS;
static_assert(ROWS_PER_PASS * PASSES == TN, "TN must be divisible by ROWS_PER_PASS");

constexpr float LOG2E_F = 1.4426950408889634f;
constexpr float LN2_F = 0.6931471805599453f;
constexpr int RB_RANK = 16;

// ---------------------------------------------------------------------------
// PTX helpers
// ---------------------------------------------------------------------------
__device__ __forceinline__ uint32_t smem_u32(const void* p) {
  return static_cast<uint32_t>(__cvta_generic_to_shared(p));
}

__device__ __forceinline__ void ldsm_x4(uint32_t (&r)[4], uint32_t addr) {
  asm volatile("ldmatrix.sync.aligned.m8n8.x4.shared.b16 {%0,%1,%2,%3}, [%4];\n"
               : "=r"(r[0]), "=r"(r[1]), "=r"(r[2]), "=r"(r[3])
               : "r"(addr));
}

__device__ __forceinline__ void ldsm_x4_trans(uint32_t (&r)[4], uint32_t addr) {
  asm volatile("ldmatrix.sync.aligned.m8n8.x4.trans.shared.b16 {%0,%1,%2,%3}, [%4];\n"
               : "=r"(r[0]), "=r"(r[1]), "=r"(r[2]), "=r"(r[3])
               : "r"(addr));
}

__device__ __forceinline__ void cp_async_16(uint32_t dst, const void* src) {
  asm volatile("cp.async.cg.shared.global [%0], [%1], 16;\n" ::"r"(dst), "l"(src));
}

__device__ __forceinline__ void cp_async_commit() {
  asm volatile("cp.async.commit_group;\n" ::);
}

__device__ __forceinline__ void cp_async_wait_all() {
  asm volatile("cp.async.wait_group 0;\n" ::);
}

__device__ __forceinline__ void cp_async_wait_1() {
  asm volatile("cp.async.wait_group 1;\n" ::);
}

// Named barriers. 0 is __syncthreads'.
__device__ __forceinline__ void bar_sync(int id, int threads) {
  asm volatile("bar.sync %0, %1;\n" ::"r"(id), "r"(threads) : "memory");
}

__device__ __forceinline__ void bar_arrive(int id, int threads) {
  asm volatile("bar.arrive %0, %1;\n" ::"r"(id), "r"(threads) : "memory");
}

// Of a ring buffer that warps of its own fill
__device__ __forceinline__ int ring_full(int at) { return 1 + at; }
__device__ __forceinline__ int ring_empty(int at) { return 1 + RING + at; }

// Accurate tanh under --use_fast_math (avoids hardware tanh.approx 2^-11 error).
__device__ __forceinline__ float accurate_tanh(float x) {
  const float t = exp2f(-2.f * LOG2E_F * fabsf(x));
  return copysignf((1.f - t) / (1.f + t), x);
}

// ---------------------------------------------------------------------------
// KvLoadPolicy: Bf16KvLoader, Fp16KvLoader, Fp8E4M3KvLoader
// ---------------------------------------------------------------------------
struct Bf16KvLoader {
  static constexpr bool CP_ASYNC_DIRECT = true;
  static constexpr int KV_ELEM_BYTES = 2;
  static constexpr bool FILLS_TILE = false;

  __device__ __forceinline__ static void mma_f32(float (&c)[4], const uint32_t (&a)[4],
                                                 uint32_t b0, uint32_t b1) {
    asm volatile(
        "mma.sync.aligned.m16n8k16.row.col.f32.bf16.bf16.f32 {%0,%1,%2,%3}, {%4,%5,%6,%7}, "
        "{%8,%9}, {%0,%1,%2,%3};\n"
        : "+f"(c[0]), "+f"(c[1]), "+f"(c[2]), "+f"(c[3])
        : "r"(a[0]), "r"(a[1]), "r"(a[2]), "r"(a[3]), "r"(b0), "r"(b1));
  }

  __device__ __forceinline__ static uint32_t pack_x2(float lo, float hi) {
    __nv_bfloat162 v = __floats2bfloat162_rn(lo, hi);
    return *reinterpret_cast<uint32_t*>(&v);
  }

  __device__ __forceinline__ static void load_chunk(uint32_t smem_dst, const uint8_t* gmem_src,
                                                    float /*scale*/) {
    cp_async_16(smem_dst, gmem_src);
  }
};

struct Fp16KvLoader {
  static constexpr bool CP_ASYNC_DIRECT = true;
  static constexpr int KV_ELEM_BYTES = 2;
  static constexpr bool FILLS_TILE = false;

  __device__ __forceinline__ static void mma_f32(float (&c)[4], const uint32_t (&a)[4],
                                                 uint32_t b0, uint32_t b1) {
    asm volatile(
        "mma.sync.aligned.m16n8k16.row.col.f32.f16.f16.f32 {%0,%1,%2,%3}, {%4,%5,%6,%7}, "
        "{%8,%9}, {%0,%1,%2,%3};\n"
        : "+f"(c[0]), "+f"(c[1]), "+f"(c[2]), "+f"(c[3])
        : "r"(a[0]), "r"(a[1]), "r"(a[2]), "r"(a[3]), "r"(b0), "r"(b1));
  }

  __device__ __forceinline__ static uint32_t pack_x2(float lo, float hi) {
    __half2 v = __floats2half2_rn(lo, hi);
    return *reinterpret_cast<uint32_t*>(&v);
  }

  __device__ __forceinline__ static void load_chunk(uint32_t smem_dst, const uint8_t* gmem_src,
                                                    float /*scale*/) {
    cp_async_16(smem_dst, gmem_src);
  }
};

#if BF16_KV_FMT == 2
struct Fp8E4M3KvLoader {
  static constexpr bool CP_ASYNC_DIRECT = false;
  static constexpr int KV_ELEM_BYTES = 1;
  static constexpr bool FILLS_TILE = false;

  __device__ __forceinline__ static void mma_f32(float (&c)[4], const uint32_t (&a)[4],
                                                 uint32_t b0, uint32_t b1) {
    Bf16KvLoader::mma_f32(c, a, b0, b1);
  }

  __device__ __forceinline__ static uint32_t pack_x2(float lo, float hi) {
    return Bf16KvLoader::pack_x2(lo, hi);
  }

  __device__ __forceinline__ static void load_chunk(uint32_t smem_dst, const uint8_t* gmem_src,
                                                    float scale) {
    const uint2 raw = __ldg(reinterpret_cast<const uint2*>(gmem_src));
    const __nv_fp8_e4m3* fp8 = reinterpret_cast<const __nv_fp8_e4m3*>(&raw);
    uint4 out;
    out.x = Bf16KvLoader::pack_x2(float(fp8[0]) * scale, float(fp8[1]) * scale);
    out.y = Bf16KvLoader::pack_x2(float(fp8[2]) * scale, float(fp8[3]) * scale);
    out.z = Bf16KvLoader::pack_x2(float(fp8[4]) * scale, float(fp8[5]) * scale);
    out.w = Bf16KvLoader::pack_x2(float(fp8[6]) * scale, float(fp8[7]) * scale);
    asm volatile("st.shared.v4.u32 [%0], {%1,%2,%3,%4};\n"
                 ::"r"(smem_dst), "r"(out.x), "r"(out.y), "r"(out.z), "r"(out.w));
  }
};
#endif

#if BF16_KV_FMT == 0
using ActiveLoader = Bf16KvLoader;
#elif BF16_KV_FMT == 1
using ActiveLoader = Fp16KvLoader;
#elif BF16_KV_FMT == 2
using ActiveLoader = Fp8E4M3KvLoader;
#elif BF16_KV_FMT == 3
#include "_turbo_attn_bf16_codec.cuh"
using ActiveLoader = CodecKvLoader;
#else
#error "Unsupported BF16_KV_FMT"
#endif

#if BF16_KV_FMT == 3
constexpr int LAUNCH_BYTES = SMEM_BYTES + codec::LUT_BYTES;
#else
constexpr int LAUNCH_BYTES = SMEM_BYTES;
#endif

// ---------------------------------------------------------------------------
// Kernel parameters
// ---------------------------------------------------------------------------

// Map flat m-block index fm -> (sequence b, descending m-block mb).
__device__ __forceinline__ bool m_block_coord(const Bf16Params& p, int fm, int& b_out,
                                              int& mb_out) {
  const int G = p.gqa;
  fm += p.cu_q[0] * G / TM;
  int lo = 0, hi = p.num_seqs;
#pragma unroll 1
  while (hi - lo > 1) {
    const int mid = (lo + hi) >> 1;
    if (p.cu_q[mid] * G / TM + mid <= fm) lo = mid;
    else hi = mid;
  }
  const int q0 = p.cu_q[lo];
  const int j = fm - (q0 * G / TM + lo);
  const int nmb = ((p.cu_q[lo + 1] - q0) * G + TM - 1) / TM;
  b_out = lo;
  mb_out = nmb - 1 - j;
  return j < nmb;
}

template <typename Loader, bool PAGED>
__global__ void __launch_bounds__(LAUNCH_THREADS, BF16_MINB)
    bf16_paged_prefill_kernel(const Bf16Params p) {
  extern __shared__ __align__(128) uint8_t smem[];
  const uint32_t smem_base = smem_u32(smem);

  const int fm = blockIdx.x / p.num_kv_heads;
  const int kvh = blockIdx.x - fm * p.num_kv_heads;
  const int split = blockIdx.y;

  int b = 0, mb = 0;
  if (!m_block_coord(p, fm, b, mb)) return;

  const int q0 = p.cu_q[b];
  const int s_q = p.cu_q[b + 1] - q0;
  const int k0 = p.cu_k[b];
  const int seq_len = p.cu_k[b + 1] - k0;
  const int G = p.gqa;
  const int rows_total = s_q * G;
  const int r0 = mb * TM;
  if (r0 >= rows_total) return;

  const int tid = threadIdx.x;
  const int warp = tid >> 5;
  const int lane = tid & 31;
  const int g = lane >> 2;  // 0..7
  const int c = lane & 3;   // 0..3

  const int m_warp = SPLIT_D ? (warp >> 1) : warp;
  const int d_half = SPLIT_D ? (warp & 1) : 0;
  const int d_off = d_half * DV;  // element offset (0 or 256)

  const int row_g = r0 + m_warp * 16 + g;
  const int row_g8 = row_g + 8;
  const bool valid_g = row_g < rows_total;
  const bool valid_g8 = row_g8 < rows_total;

  const int tok_g = valid_g ? (row_g / G) : 0;
  const int tok_g8 = valid_g8 ? (row_g8 / G) : 0;
  const int qh_g = kvh * G + (valid_g ? (row_g % G) : 0);
  const int qh_g8 = kvh * G + (valid_g8 ? (row_g8 % G) : 0);

  const int q_pos0 = seq_len - s_q;
  auto lim_hi = [&](int r) {
    const int tok = min(r, rows_total - 1) / G;
    const int qp = q_pos0 + tok;
    int hi = p.causal ? qp : (seq_len - 1);
    if (p.wsr >= 0) hi = min(hi, qp + p.wsr);
    return min(hi, seq_len - 1);
  };
  auto lim_lo = [&](int r) {
    if (p.wsl < 0) return 0;
    const int tok = min(r, rows_total - 1) / G;
    return max(q_pos0 + tok - p.wsl, 0);
  };

  const int rmax = min(r0 + TM - 1, rows_total - 1);
  const int n_keys = max(lim_hi(rmax) + 1, 0);
  int n_tiles_all = (n_keys + TN - 1) / TN;
  int t_first = n_keys > 0 ? (lim_lo(r0) / TN) : 0;
  if (p.key_count > 0) {
    const long long from = p.key_first - k0, to = from + p.key_count;
    // Up: a sequence that goes on is cut at a whole tile, one whose keys ended before `from` has none left.
    t_first = max(t_first, from > 0 ? static_cast<int>((from + TN - 1) / TN) : 0);
    n_tiles_all = min(n_tiles_all, to > 0 ? static_cast<int>((to + TN - 1) / TN) : 0);
  }

  const int total_tiles = max(n_tiles_all - t_first, 0);
  const int per_split = (total_tiles + p.num_splits - 1) / p.num_splits;
  const int t_begin = t_first + split * per_split;
  const int t_end = min(t_begin + per_split, n_tiles_all);

#if BF16_DECODE_WARPS > 0
  if (threadIdx.x >= NTHREADS) {
    if (t_begin < t_end) {
      codec::decode_ahead<PAGED>(p, PAGED ? p.block_table + (long long)b * p.bt_row_stride : nullptr, b, kvh, seq_len,
                                 t_end - 1, t_end - t_begin, smem_base, threadIdx.x - NTHREADS);
    }
    return;
  }
#endif

  // Empty split or empty sequence: write -inf LSE (split) or zero O (unsplit).
  if (t_begin >= t_end) {
    const long long qrow_g = (long long)(q0 + tok_g) * p.num_q_heads + qh_g;
    const long long qrow_g8 = (long long)(q0 + tok_g8) * p.num_q_heads + qh_g8;
    if (p.o_accum != nullptr) {
      if (c == 0 && d_half == 0) {
        float* ls = p.lse_accum + (long long)split * p.q_rows_total;
        if (valid_g) {
          float v = -INFINITY;
          if (split == 0 && p.sink != nullptr) {
            v = p.sink[p.sink_tok ? qrow_g : qh_g];
          }
          ls[qrow_g] = v;
        }
        if (valid_g8) {
          float v = -INFINITY;
          if (split == 0 && p.sink != nullptr) {
            v = p.sink[p.sink_tok ? qrow_g8 : qh_g8];
          }
          ls[qrow_g8] = v;
        }
      }
      if (split == 0 && p.sink != nullptr) {
        // Also zero split-0 o_accum so combine never reads NaN if sink makes weight > 0.
        float* oa = p.o_accum + (long long)split * p.q_rows_total * D;
        if (valid_g) {
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            const int col = d_off + nt * 8 + 2 * c;
            oa[qrow_g * D + col] = 0.f;
            oa[qrow_g * D + col + 1] = 0.f;
          }
        }
        if (valid_g8) {
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            const int col = d_off + nt * 8 + 2 * c;
            oa[qrow_g8 * D + col] = 0.f;
            oa[qrow_g8 * D + col + 1] = 0.f;
          }
        }
      }
    } else {
      const uint32_t z = 0u;
      if (valid_g) {
        uint8_t* ob = p.out + (long long)(q0 + tok_g) * p.out_tok_bytes +
                      (long long)qh_g * p.out_head_bytes;
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) {
          *reinterpret_cast<uint32_t*>(ob + (d_off + nt * 8 + 2 * c) * 2) = z;
        }
        if (p.lse != nullptr && c == 0 && d_half == 0) {
          p.lse[qrow_g] = p.sink != nullptr ? p.sink[p.sink_tok ? qrow_g : qh_g] : -INFINITY;
        }
      }
      if (valid_g8) {
        uint8_t* ob8 = p.out + (long long)(q0 + tok_g8) * p.out_tok_bytes +
                       (long long)qh_g8 * p.out_head_bytes;
#pragma unroll
        for (int nt = 0; nt < NT_O; ++nt) {
          *reinterpret_cast<uint32_t*>(ob8 + (d_off + nt * 8 + 2 * c) * 2) = z;
        }
        if (p.lse != nullptr && c == 0 && d_half == 0) {
          p.lse[qrow_g8] = p.sink != nullptr ? p.sink[p.sink_tok ? qrow_g8 : qh_g8] : -INFINITY;
        }
      }
    }
    return;
  }

  // ---- Load Q into registers once; a wide D = 256 tile streams it from L1 ----
  const uint8_t* const q_ptr_g =
      p.q + (long long)(q0 + tok_g) * p.q_tok_bytes + (long long)qh_g * p.q_head_bytes +
      d_off * 2;
  const uint8_t* const q_ptr_g8 =
      p.q + (long long)(q0 + tok_g8) * p.q_tok_bytes + (long long)qh_g8 * p.q_head_bytes +
      d_off * 2;
  uint32_t q_reg[Q_IN_REG ? KSTEPS : 1][4];
  if constexpr (Q_IN_REG) {
#pragma unroll
    for (int ks = 0; ks < KSTEPS; ++ks) {
      const int col0 = ks * 16 + 2 * c;
      const int col1 = col0 + 8;
      q_reg[ks][0] = valid_g ? __ldg(reinterpret_cast<const uint32_t*>(q_ptr_g + col0 * 2)) : 0u;
      q_reg[ks][1] = valid_g8 ? __ldg(reinterpret_cast<const uint32_t*>(q_ptr_g8 + col0 * 2)) : 0u;
      q_reg[ks][2] = valid_g ? __ldg(reinterpret_cast<const uint32_t*>(q_ptr_g + col1 * 2)) : 0u;
      q_reg[ks][3] = valid_g8 ? __ldg(reinterpret_cast<const uint32_t*>(q_ptr_g8 + col1 * 2)) : 0u;
    }
  }
  auto load_q_step = [&](int ks, uint32_t (&qf)[4]) {
    if constexpr (Q_IN_REG) {
      qf[0] = q_reg[ks][0];
      qf[1] = q_reg[ks][1];
      qf[2] = q_reg[ks][2];
      qf[3] = q_reg[ks][3];
    } else {
      const int col0 = ks * 16 + 2 * c;
      const int col1 = col0 + 8;
      qf[0] = valid_g ? __ldg(reinterpret_cast<const uint32_t*>(q_ptr_g + col0 * 2)) : 0u;
      qf[1] = valid_g8 ? __ldg(reinterpret_cast<const uint32_t*>(q_ptr_g8 + col0 * 2)) : 0u;
      qf[2] = valid_g ? __ldg(reinterpret_cast<const uint32_t*>(q_ptr_g + col1 * 2)) : 0u;
      qf[3] = valid_g8 ? __ldg(reinterpret_cast<const uint32_t*>(q_ptr_g8 + col1 * 2)) : 0u;
    }
  };

  // ---- Running online softmax state & O accumulator ----
  float o_acc[NT_O][4];
#pragma unroll
  for (int nt = 0; nt < NT_O; ++nt) {
    o_acc[nt][0] = 0.f;
    o_acc[nt][1] = 0.f;
    o_acc[nt][2] = 0.f;
    o_acc[nt][3] = 0.f;
  }
  float m_g = -1e30f, m_g8 = -1e30f;
  float l_g = 0.f, l_g8 = 0.f;

  // ---- Precomputed per-warp mask & score-modifier state ----
  const int lim_g = lim_hi(row_g);
  const int lim_g8 = lim_hi(row_g8);
  const int lo_g = lim_lo(row_g);
  const int lo_g8 = lim_lo(row_g8);
  const int lim_warp_min = lim_hi(r0 + m_warp * 16);
  const int lo_warp_max = lim_lo(min(r0 + m_warp * 16 + 15, rows_total - 1));
  const int block_lo = seq_len - s_q;
  const bool has_anc = p.ancestor != nullptr;

#if BF16_ALIBI
  const float alibi_g = p.alibi_slopes[qh_g] * LOG2E_F;
  const float alibi_g8 = p.alibi_slopes[qh_g8] * LOG2E_F;
#endif
#if BF16_ALIBI || BF16_RELBIAS
  const int qp_g = q_pos0 + tok_g;
  const int qp_g8 = q_pos0 + tok_g8;
#endif
#if BF16_RELBIAS
  const int rb_stride = (BF16_RELBIAS == 2) ? p.rel_e : RB_RANK;
  const long long rb_qrow_g = (long long)(q0 + tok_g) * p.num_q_heads + qh_g;
  const long long rb_qrow_g8 = (long long)(q0 + tok_g8) * p.num_q_heads + qh_g8;
  const float* const rb_g = valid_g ? (p.rel_r + rb_qrow_g * rb_stride) : nullptr;
  const float* const rb_g8 = valid_g8 ? (p.rel_r + rb_qrow_g8 * rb_stride) : nullptr;
#endif

  // ---- Producer geometry & SMEM swizzle constants ----
  const int prod_chunk = tid & (CHUNKS - 1);  // 0..CHUNKS-1
  const int prod_row0 = tid / CHUNKS;         // 0..ROWS_PER_PASS-1
  const int* const bt_row = PAGED ? (p.block_table + (long long)b * p.bt_row_stride) : nullptr;
  const uint8_t* const k_base_h =
      p.k + (long long)kvh * p.k_head_bytes + (long long)prod_chunk * 8 * Loader::KV_ELEM_BYTES;
  const uint8_t* const v_base_h =
      p.v + (long long)kvh * p.v_head_bytes + (long long)prod_chunk * 8 * Loader::KV_ELEM_BYTES;

  // Consumer ldmatrix lane constants (0 bank conflicts with XOR-3 swizzle).
  const int k_row_lane = (lane & 7) + ((lane >> 4) & 1) * 8;
  const int k_chunk_lane = (lane >> 3) & 1;
  const int k_xor = k_chunk_lane ^ (k_row_lane & 7);
  const uint32_t k_lane_off = static_cast<uint32_t>(k_row_lane * BF_ROW);

  const int v_key_lane = lane & 15;
  const int v_chunk_lane = (lane >> 4) & 1;
  const int v_xor = v_chunk_lane ^ (v_key_lane & 7);
  const uint32_t v_lane_off = static_cast<uint32_t>(v_key_lane * BF_ROW);

  // Precomputed loop-invariant SMEM offset for producer (when ROWS_PER_PASS is a multiple of 8,
  // (ps * ROWS_PER_PASS + prod_row0) & 7 == prod_row0 & 7 for every pass!).
  const uint32_t prod_smem_base0 =
      static_cast<uint32_t>(prod_row0 * BF_ROW + ((prod_chunk ^ (prod_row0 & 7)) << 4));

  // Issue 16B cp.async (or FP8 unpack) loads for tile `tile_j` directly into `buf_addr`.
  // Fast-paths power-of-2 page_size >= 16 on interior tiles to share block_table lookups across
  // passes that land in the same page (2x fewer LDGs and 4x fewer 64-bit IMADs).
  auto issue_load = [&](int tile_j, uint32_t buf_addr, const uint8_t* base_h, long long page_bytes,
                        long long tok_bytes, float scale) {
#if BF16_KV_FMT == 3
    if constexpr (Loader::FILLS_TILE) {
      codec::fill_tile<PAGED>(p, bt_row, b, kvh, tile_j, seq_len, base_h == v_base_h, buf_addr,
                              smem_base + SMEM_BYTES);
      return;
    }
#endif
    const int key0 = tile_j * TN;
    const bool interior = (key0 + TN) <= seq_len;
    if constexpr (PAGED && (ROWS_PER_PASS == 8) && (PASSES % 2 == 0)) {
      if (interior && p.page_shift >= 4) {
        const int off0 = (key0 + prod_row0) & p.page_mask;
#pragma unroll
        for (int p2 = 0; p2 < PASSES; p2 += 2) {
          const int row0 = p2 * ROWS_PER_PASS + prod_row0;
          const int pidx = (key0 + row0) >> p.page_shift;
          const int pg = __ldg(bt_row + pidx);
          const int off_base = (off0 + p2 * ROWS_PER_PASS) & p.page_mask;
          const uint8_t* src0 =
              base_h + (long long)pg * page_bytes + (long long)off_base * tok_bytes;
          const uint32_t dst0 = buf_addr + prod_smem_base0 + p2 * (ROWS_PER_PASS * BF_ROW);
          Loader::load_chunk(dst0, src0, scale);
          Loader::load_chunk(dst0 + (ROWS_PER_PASS * BF_ROW),
                             src0 + (long long)ROWS_PER_PASS * tok_bytes, scale);
        }
        if constexpr (Loader::CP_ASYNC_DIRECT) {
          cp_async_commit();
        }
        return;
      }
    }
    if constexpr (PAGED && (ROWS_PER_PASS == 4) && (PASSES % 4 == 0)) {
      if (interior && p.page_shift >= 4) {
        const int off0 = (key0 + prod_row0) & p.page_mask;
#pragma unroll
        for (int p4 = 0; p4 < PASSES; p4 += 4) {
          const int row0 = p4 * ROWS_PER_PASS + prod_row0;
          const int pidx = (key0 + row0) >> p.page_shift;
          const int pg = __ldg(bt_row + pidx);
          const int off_base = (off0 + p4 * ROWS_PER_PASS) & p.page_mask;
          const uint8_t* src0 =
              base_h + (long long)pg * page_bytes + (long long)off_base * tok_bytes;
#pragma unroll
          for (int sub = 0; sub < 4; ++sub) {
            const int row = row0 + sub * ROWS_PER_PASS;
            const uint32_t dst = buf_addr + row * BF_ROW + ((prod_chunk ^ (row & 7)) << 4);
            Loader::load_chunk(dst, src0 + (long long)(sub * ROWS_PER_PASS) * tok_bytes, scale);
          }
        }
        if constexpr (Loader::CP_ASYNC_DIRECT) {
          cp_async_commit();
        }
        return;
      }
    }
#pragma unroll
    for (int ps = 0; ps < PASSES; ++ps) {
      const int row = ps * ROWS_PER_PASS + prod_row0;
      const int safe_k = interior ? (key0 + row) : max(min(key0 + row, seq_len - 1), 0);
      const uint32_t dst = buf_addr + row * BF_ROW + ((prod_chunk ^ (row & 7)) << 4);
      const uint8_t* src;
      if constexpr (PAGED) {
        const int pidx = (p.page_shift >= 0) ? (safe_k >> p.page_shift) : (safe_k / p.page_size);
        const int off = (p.page_shift >= 0) ? (safe_k & p.page_mask) : (safe_k % p.page_size);
        const int pg = __ldg(bt_row + pidx);
        src = base_h + (long long)pg * page_bytes + (long long)off * tok_bytes;
      } else {
        src = base_h + (long long)(k0 + safe_k) * tok_bytes;
      }
      Loader::load_chunk(dst, src, scale);
    }
    if constexpr (Loader::CP_ASYNC_DIRECT) {
      cp_async_commit();
    }
  };

  // ---- Score modifiers, masking, online softmax max/rescale, and per-kstep P packing ----
  constexpr bool HAS_SCORE_MOD = (BF16_SOFTCAP || BF16_ALIBI || BF16_RELBIAS);

  auto apply_mask_and_rescale = [&](int tile_j, float (&s_f)[NT_S][4], float& neg_mg_out,
                                    float& neg_mg8_out) {
    const int key0 = tile_j * TN;
    if constexpr (HAS_SCORE_MOD) {
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
#pragma unroll
        for (int i = 0; i < 4; ++i) s_f[nt][i] *= p.scale_log2e;
#if BF16_SOFTCAP
#pragma unroll
        for (int i = 0; i < 4; ++i) {
          s_f[nt][i] = p.softcap_l2 * accurate_tanh(s_f[nt][i] * p.inv_softcap_l2);
        }
#endif
#if BF16_ALIBI
        const int key = key0 + nt * 8 + 2 * c;
        s_f[nt][0] += alibi_g * (float)(key - qp_g);
        s_f[nt][1] += alibi_g * (float)(key + 1 - qp_g);
        s_f[nt][2] += alibi_g8 * (float)(key - qp_g8);
        s_f[nt][3] += alibi_g8 * (float)(key + 1 - qp_g8);
#endif
#if BF16_RELBIAS
        const int key = key0 + nt * 8 + 2 * c;
        auto add_rb = [&](const float* rptr, int d, float& sc) {
          if (rptr != nullptr && d >= 0 && d < p.rel_e) {
#if BF16_RELBIAS == 2
            sc += __ldg(rptr + d) * LOG2E_F;
#else
            float dot = 0.f;
#pragma unroll
            for (int r = 0; r < RB_RANK; ++r) {
              dot = fmaf(__ldg(rptr + r), __ldg(p.rel_p + (size_t)r * p.rel_e + d), dot);
            }
            sc += dot * LOG2E_F;
#endif
          }
        };
        add_rb(rb_g, qp_g - key, s_f[nt][0]);
        add_rb(rb_g, qp_g - (key + 1), s_f[nt][1]);
        add_rb(rb_g8, qp_g8 - key, s_f[nt][2]);
        add_rb(rb_g8, qp_g8 - (key + 1), s_f[nt][3]);
#endif
      }
    }

    // Masking: skip completely on interior tiles.
    const bool anc_tile = has_anc && (key0 + TN) > block_lo;
    const bool need_mask =
        (key0 + TN - 1) > lim_warp_min || key0 < lo_warp_max || (key0 + TN) > n_keys || anc_tile;
    if (need_mask) {
      const int* const anc_base =
          anc_tile ? (p.ancestor + (size_t)b * p.ancestor_seq_stride) : nullptr;
      auto hidden = [&](int key, int lim, int lo, int node) {
        if (key > lim || key < lo || key >= n_keys) return true;
        if (anc_tile && key >= block_lo) {
          const int kidx = key - block_lo;
          return kidx >= p.ancestor_m || __ldg(anc_base + node * p.ancestor_m + kidx) == 0;
        }
        return false;
      };
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        const int key = key0 + nt * 8 + 2 * c;
        if (hidden(key, lim_g, lo_g, tok_g)) s_f[nt][0] = -INFINITY;
        if (hidden(key + 1, lim_g, lo_g, tok_g)) s_f[nt][1] = -INFINITY;
        if (hidden(key, lim_g8, lo_g8, tok_g8)) s_f[nt][2] = -INFINITY;
        if (hidden(key + 1, lim_g8, lo_g8, tok_g8)) s_f[nt][3] = -INFINITY;
      }
    }

    // Row max across quad (4 lanes).
    float mx_g = s_f[0][0], mx_g8 = s_f[0][2];
#pragma unroll
    for (int nt = 0; nt < NT_S; ++nt) {
      mx_g = fmaxf(mx_g, fmaxf(s_f[nt][0], s_f[nt][1]));
      mx_g8 = fmaxf(mx_g8, fmaxf(s_f[nt][2], s_f[nt][3]));
    }
    mx_g = fmaxf(mx_g, __shfl_xor_sync(0xffffffffu, mx_g, 1));
    mx_g = fmaxf(mx_g, __shfl_xor_sync(0xffffffffu, mx_g, 2));
    mx_g8 = fmaxf(mx_g8, __shfl_xor_sync(0xffffffffu, mx_g8, 1));
    mx_g8 = fmaxf(mx_g8, __shfl_xor_sync(0xffffffffu, mx_g8, 2));

    // Online O rescale (skipped when row max did not rise).
    if constexpr (!HAS_SCORE_MOD) {
      if (mx_g > m_g) {
        if (m_g > -1e29f) {
          const float alpha = exp2f((m_g - mx_g) * p.scale_log2e);
          l_g *= alpha;
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_acc[nt][0] *= alpha;
            o_acc[nt][1] *= alpha;
          }
        }
        m_g = mx_g;
      }
      if (mx_g8 > m_g8) {
        if (m_g8 > -1e29f) {
          const float alpha = exp2f((m_g8 - mx_g8) * p.scale_log2e);
          l_g8 *= alpha;
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_acc[nt][2] *= alpha;
            o_acc[nt][3] *= alpha;
          }
        }
        m_g8 = mx_g8;
      }
      neg_mg_out = (m_g > -1e29f) ? (-m_g * p.scale_log2e) : 0.f;
      neg_mg8_out = (m_g8 > -1e29f) ? (-m_g8 * p.scale_log2e) : 0.f;
    } else {
      if (mx_g > m_g) {
        if (m_g > -1e29f) {
          const float alpha = exp2f(m_g - mx_g);
          l_g *= alpha;
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_acc[nt][0] *= alpha;
            o_acc[nt][1] *= alpha;
          }
        }
        m_g = mx_g;
      }
      if (mx_g8 > m_g8) {
        if (m_g8 > -1e29f) {
          const float alpha = exp2f(m_g8 - mx_g8);
          l_g8 *= alpha;
#pragma unroll
          for (int nt = 0; nt < NT_O; ++nt) {
            o_acc[nt][2] *= alpha;
            o_acc[nt][3] *= alpha;
          }
        }
        m_g8 = mx_g8;
      }
      neg_mg_out = (m_g > -1e29f) ? -m_g : 0.f;
      neg_mg8_out = (m_g8 > -1e29f) ? -m_g8 : 0.f;
    }
  };

  auto pack_p_kstep = [&](const float (&s_f)[NT_S][4], int kk, float neg_mg, float neg_mg8,
                          uint32_t (&pa_k)[4]) {
#pragma unroll
    for (int sub = 0; sub < 2; ++sub) {
      const int nt = kk * 2 + sub;
      float p0, p1, p2, p3;
      if constexpr (!HAS_SCORE_MOD) {
        p0 = exp2f(fmaf(s_f[nt][0], p.scale_log2e, neg_mg));
        p1 = exp2f(fmaf(s_f[nt][1], p.scale_log2e, neg_mg));
        p2 = exp2f(fmaf(s_f[nt][2], p.scale_log2e, neg_mg8));
        p3 = exp2f(fmaf(s_f[nt][3], p.scale_log2e, neg_mg8));
      } else {
        p0 = exp2f(s_f[nt][0] + neg_mg);
        p1 = exp2f(s_f[nt][1] + neg_mg);
        p2 = exp2f(s_f[nt][2] + neg_mg8);
        p3 = exp2f(s_f[nt][3] + neg_mg8);
      }
      l_g += p0 + p1;
      l_g8 += p2 + p3;
      pa_k[sub * 2] = Loader::pack_x2(p0, p1);
      pa_k[sub * 2 + 1] = Loader::pack_x2(p2, p3);
    }
  };

  // ---- Mainloop ----
  // Tiles run from the last to the first. Under a causal mask the last tile is
  // the short one: its largest weight is stored as exactly 1 before the full
  // tiles rescale it, so the row's rounding error is smaller than when the walk
  // ends there.
  const int n_iter = t_end - t_begin;
  const int j_first = t_end - 1;
#if BF16_KV_FMT == 3 && BF16_DECODE_WARPS == 0
  codec::stage(p, smem_base + SMEM_BYTES, tid);
#endif

  if constexpr (!SPLIT_D) {
    // 3-buffer K/V ring: K[j] in buf[k_buf], V[j] in buf[v_buf], K[j-1] in buf[nxt_buf].
    if constexpr (!DECODES_AHEAD) {
      issue_load(j_first, smem_base, k_base_h, p.k_page_bytes, p.k_tok_bytes, p.k_scale);
      issue_load(j_first, smem_base + BUF_BYTES, v_base_h, p.v_page_bytes, p.v_tok_bytes, p.v_scale);
    }

    int k_buf = 0, v_buf = 1, nxt_buf = 2;

    for (int step = 0; step < n_iter; ++step) {
      const int j = j_first - step;
      const bool has_next = (step + 1 < n_iter);

      if constexpr (DECODES_AHEAD) {
        k_buf = 2 * step % RING;
        v_buf = (2 * step + 1) % RING;
        bar_sync(ring_full(k_buf), LAUNCH_THREADS);
      } else {
        if constexpr (Loader::CP_ASYNC_DIRECT) {
          cp_async_wait_1();
        }
        __syncthreads();
      }

      if (has_next && !DECODES_AHEAD) {
        issue_load(j - 1, smem_base + nxt_buf * BUF_BYTES, k_base_h, p.k_page_bytes, p.k_tok_bytes,
                   p.k_scale);
      }

      // Q . K^T (double-buffered ldmatrix.x4 to overlap LDSM latency with HMMA)
      float s_f[NT_S][4];
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        s_f[nt][0] = s_f[nt][1] = s_f[nt][2] = s_f[nt][3] = 0.f;
      }
      const uint32_t kbase = smem_base + k_buf * BUF_BYTES + k_lane_off;
      if constexpr (Q_IN_REG) {
        uint32_t bfrag[2][4];
        ldsm_x4(bfrag[0], kbase + ((0 ^ k_xor) << 4));
#pragma unroll
        for (int ks = 0; ks < KSTEPS; ++ks) {
#pragma unroll
          for (int np = 0; np < NT_S / 2; ++np) {
            const int cur = (ks * (NT_S / 2) + np) & 1;
            const int nxt = cur ^ 1;
            const int nxt_np = (np + 1 < NT_S / 2) ? (np + 1) : 0;
            const int nxt_ks = (np + 1 < NT_S / 2) ? ks : (ks + 1);
            if (nxt_ks < KSTEPS) {
              ldsm_x4(bfrag[nxt],
                      kbase + nxt_np * (16 * BF_ROW) + (((2 * nxt_ks) ^ k_xor) << 4));
            }
            Loader::mma_f32(s_f[2 * np], q_reg[ks], bfrag[cur][0], bfrag[cur][1]);
            Loader::mma_f32(s_f[2 * np + 1], q_reg[ks], bfrag[cur][2], bfrag[cur][3]);
          }
        }
      } else {
#pragma unroll 1
        for (int ks = 0; ks < KSTEPS; ++ks) {
          uint32_t qf[4];
          load_q_step(ks, qf);
          uint32_t bfrag[2][4];
          ldsm_x4(bfrag[0], kbase + (((2 * ks) ^ k_xor) << 4));
#pragma unroll
          for (int np = 0; np < NT_S / 2; ++np) {
            const int cur = np & 1;
            if (np + 1 < NT_S / 2) {
              ldsm_x4(bfrag[cur ^ 1],
                      kbase + (np + 1) * (16 * BF_ROW) + (((2 * ks) ^ k_xor) << 4));
            }
            Loader::mma_f32(s_f[2 * np], qf, bfrag[cur][0], bfrag[cur][1]);
            Loader::mma_f32(s_f[2 * np + 1], qf, bfrag[cur][2], bfrag[cur][3]);
          }
        }
      }

      if constexpr (DECODES_AHEAD) {
        if (2 * step + RING < 2 * n_iter) bar_arrive(ring_empty(k_buf), LAUNCH_THREADS);
      }

      // Mask, max, and O rescale
      float neg_mg = 0.f, neg_mg8 = 0.f;
      apply_mask_and_rescale(j, s_f, neg_mg, neg_mg8);
      uint32_t pa_pre[INTERLEAVE_PV ? 1 : KSTEPS_PV][4];
      if constexpr (!INTERLEAVE_PV) {
#pragma unroll
        for (int kk = 0; kk < KSTEPS_PV; ++kk) {
          pack_p_kstep(s_f, kk, neg_mg, neg_mg8, pa_pre[kk]);
        }
      }

      // Wait for V[j]
      if constexpr (DECODES_AHEAD) {
        bar_sync(ring_full(v_buf), LAUNCH_THREADS);
      } else {
        if constexpr (Loader::CP_ASYNC_DIRECT) {
          if (has_next) cp_async_wait_1();
          else cp_async_wait_all();
        }
        __syncthreads();
      }

      // Issue V[j-1] into k_buf (now free!)
      if (has_next && !DECODES_AHEAD) {
        issue_load(j - 1, smem_base + k_buf * BUF_BYTES, v_base_h, p.v_page_bytes, p.v_tok_bytes,
                   p.v_scale);
      }

      // P . V
      const uint32_t vbase = smem_base + v_buf * BUF_BYTES + v_lane_off;
      if constexpr (INTERLEAVE_PV) {
        // Interleaved exp2f + P . V with double-buffered ldmatrix.x4.trans
        uint32_t vfrag[2][4];
        ldsm_x4_trans(vfrag[0], vbase + ((0 ^ v_xor) << 4));
#pragma unroll
        for (int kk = 0; kk < KSTEPS_PV; ++kk) {
          uint32_t pa_k[4];
          pack_p_kstep(s_f, kk, neg_mg, neg_mg8, pa_k);
#pragma unroll
          for (int ntp = 0; ntp < NT_O / 2; ++ntp) {
            const int cur = (kk * (NT_O / 2) + ntp) & 1;
            const int nxt = cur ^ 1;
            const int nxt_ntp = (ntp + 1 < NT_O / 2) ? (ntp + 1) : 0;
            const int nxt_kk = (ntp + 1 < NT_O / 2) ? kk : (kk + 1);
            if (nxt_kk < KSTEPS_PV) {
              ldsm_x4_trans(vfrag[nxt],
                            vbase + nxt_kk * (16 * BF_ROW) + (((2 * nxt_ntp) ^ v_xor) << 4));
            }
            Loader::mma_f32(o_acc[2 * ntp], pa_k, vfrag[cur][0], vfrag[cur][1]);
            Loader::mma_f32(o_acc[2 * ntp + 1], pa_k, vfrag[cur][2], vfrag[cur][3]);
          }
        }
      } else {
#pragma unroll
        for (int kk = 0; kk < KSTEPS_PV; ++kk) {
#pragma unroll
          for (int ntp = 0; ntp < NT_O / 2; ++ntp) {
            uint32_t vfrag[4];
            ldsm_x4_trans(vfrag, vbase + kk * (16 * BF_ROW) + (((2 * ntp) ^ v_xor) << 4));
            Loader::mma_f32(o_acc[2 * ntp], pa_pre[kk], vfrag[0], vfrag[1]);
            Loader::mma_f32(o_acc[2 * ntp + 1], pa_pre[kk], vfrag[2], vfrag[3]);
          }
        }
      }

      if constexpr (DECODES_AHEAD) {
        if (2 * step + 1 + RING < 2 * n_iter) bar_arrive(ring_empty(v_buf), LAUNCH_THREADS);
      } else {
        const int old_v = v_buf;
        v_buf = k_buf;
        k_buf = nxt_buf;
        nxt_buf = old_v;
      }
    }
  } else {
    // SPLIT_D (D = 512): 2 buffers (K at 0, V at BUF_BYTES) + score exchange at 2 * BUF_BYTES.
    float* const sxchg = reinterpret_cast<float*>(smem + 2 * BUF_BYTES);
    const int chunk_base = d_half * (DV / 8);  // 0 or 32
    const uint32_t k_buf = smem_base, v_buf = smem_base + BUF_BYTES;
#if BF16_KV_FMT == 3
    const codec::Side k_side = codec::side_of(p, false, kvh, smem_base + SMEM_BYTES);
    const codec::Side v_side = codec::side_of(p, true, kvh, smem_base + SMEM_BYTES);
#endif

    issue_load(j_first, k_buf, k_base_h, p.k_page_bytes, p.k_tok_bytes, p.k_scale);
    issue_load(j_first, v_buf, v_base_h, p.v_page_bytes, p.v_tok_bytes, p.v_scale);

    for (int step = 0; step < n_iter; ++step) {
      const int j = j_first - step;
      const bool has_next = (step + 1 < n_iter);

      if constexpr (Loader::CP_ASYNC_DIRECT) {
        cp_async_wait_1();
      }
      __syncthreads();

      // Half-D Q . K^T (double-buffered ldmatrix.x4 to overlap LDSM latency with HMMA)
      float s_f[NT_S][4];
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        s_f[nt][0] = s_f[nt][1] = s_f[nt][2] = s_f[nt][3] = 0.f;
      }
      float* const my_sx = sxchg + warp * SXCHG_FLOATS_PER_WARP + lane;
      const uint32_t kbase = k_buf + k_lane_off;
      uint32_t bfrag[2][4];
      ldsm_x4(bfrag[0], kbase + ((chunk_base ^ k_xor) << 4));
#pragma unroll
      for (int ks = 0; ks < KSTEPS; ++ks) {
        uint32_t qf[4];
        load_q_step(ks, qf);
#pragma unroll
        for (int np = 0; np < NT_S / 2; ++np) {
          const int at = ks * (NT_S / 2) + np, nxt = at + 1;
          if (nxt < KSTEPS * (NT_S / 2)) {
            ldsm_x4(bfrag[nxt & 1], kbase + nxt % (NT_S / 2) * (16 * BF_ROW) +
                                        (((chunk_base + 2 * (nxt / (NT_S / 2))) ^ k_xor) << 4));
          }
          Loader::mma_f32(s_f[2 * np], qf, bfrag[at & 1][0], bfrag[at & 1][1]);
          Loader::mma_f32(s_f[2 * np + 1], qf, bfrag[at & 1][2], bfrag[at & 1][3]);
        }
      }

      // Write partial S to SMEM (0 bank conflicts: stride 32 across lanes).
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        my_sx[(nt * 4 + 0) * 32] = s_f[nt][0];
        my_sx[(nt * 4 + 1) * 32] = s_f[nt][1];
        my_sx[(nt * 4 + 2) * 32] = s_f[nt][2];
        my_sx[(nt * 4 + 3) * 32] = s_f[nt][3];
      }
      __syncthreads();

      // K[j] is now free: a copy of K[j-1] runs while S is reduced.
#if BF16_KV_FMT == 3
      const codec::Tile here = codec::tile_of(p, b, j, seq_len), next = codec::tile_of(p, b, j - 1, seq_len);
      if (has_next && next.all_own()) codec::copy_own(p, k_side, b, next, tid, k_buf);
      cp_async_commit();
#else
      if (has_next) {
        issue_load(j - 1, k_buf, k_base_h, p.k_page_bytes, p.k_tok_bytes, p.k_scale);
      }
#endif

      uint32_t pa[KSTEPS_PV][4];
      // Reduce S = S_0 + S_1
      const float* const peer_sx = sxchg + (warp ^ 1) * SXCHG_FLOATS_PER_WARP + lane;
#pragma unroll
      for (int nt = 0; nt < NT_S; ++nt) {
        s_f[nt][0] += peer_sx[(nt * 4 + 0) * 32];
        s_f[nt][1] += peer_sx[(nt * 4 + 1) * 32];
        s_f[nt][2] += peer_sx[(nt * 4 + 2) * 32];
        s_f[nt][3] += peer_sx[(nt * 4 + 3) * 32];
      }

      float neg_mg = 0.f, neg_mg8 = 0.f;
      apply_mask_and_rescale(j, s_f, neg_mg, neg_mg8);
#pragma unroll
      for (int kk = 0; kk < KSTEPS_PV; ++kk) {
        pack_p_kstep(s_f, kk, neg_mg, neg_mg8, pa[kk]);
      }

#if BF16_KV_FMT == 3
      // Codes of the next tile are on their way while this one's values are multiplied. Only a copied V is awaited.
      codec::Codes<BF16_BW_K> k_codes;
      codec::Codes<BF16_BW_V> v_codes;
      if (has_next) {
        codec::fetch<BF16_BW_K, PAGED>(p, k_side, bt_row, b, next, tid, k_codes);
        codec::fetch<BF16_BW_V, PAGED>(p, v_side, bt_row, b, next, tid, v_codes);
      }
      if (here.all_own() || step == 0) {
        cp_async_wait_1();
        __syncthreads();
      }
#else
      // Wait for V[j]
      if constexpr (Loader::CP_ASYNC_DIRECT) {
        if (has_next) cp_async_wait_1();
        else cp_async_wait_all();
      }
      __syncthreads();
#endif

      // Half-D P . V
      const uint32_t vbase = v_buf + v_lane_off;
#pragma unroll
      for (int kk = 0; kk < KSTEPS_PV; ++kk) {
#pragma unroll
        for (int ntp = 0; ntp < NT_O / 2; ++ntp) {
          uint32_t vfrag[4];
          ldsm_x4_trans(vfrag,
                        vbase + kk * (16 * BF_ROW) + (((chunk_base + 2 * ntp) ^ v_xor) << 4));
          Loader::mma_f32(o_acc[2 * ntp], pa[kk], vfrag[0], vfrag[1]);
          Loader::mma_f32(o_acc[2 * ntp + 1], pa[kk], vfrag[2], vfrag[3]);
        }
      }

      if (has_next) {
        __syncthreads();
#if BF16_KV_FMT == 3
        if (!next.all_own()) codec::decode_tile<BF16_BW_K, BF16_PAIR_K>(p, k_side, b, next, tid, k_codes, k_buf);
        codec::place<BF16_BW_V, BF16_PAIR_V>(p, v_side, b, next, tid, v_codes, v_buf);
#else
        issue_load(j - 1, v_buf, v_base_h, p.v_page_bytes, p.v_tok_bytes, p.v_scale);
#endif
      }
    }
  }

  // ---- Epilogue ----
  const long long qrow_g = (long long)(q0 + tok_g) * p.num_q_heads + qh_g;
  const long long qrow_g8 = (long long)(q0 + tok_g8) * p.num_q_heads + qh_g8;
  l_g += __shfl_xor_sync(0xffffffffu, l_g, 1);
  l_g += __shfl_xor_sync(0xffffffffu, l_g, 2);
  l_g8 += __shfl_xor_sync(0xffffffffu, l_g8, 1);
  l_g8 += __shfl_xor_sync(0xffffffffu, l_g8, 2);

  // Convert m_g / m_g8 to log2 domain if we kept them unscaled.
  float m_l2_g = (!HAS_SCORE_MOD && m_g > -1e29f) ? (m_g * p.scale_log2e) : m_g;
  float m_l2_g8 = (!HAS_SCORE_MOD && m_g8 > -1e29f) ? (m_g8 * p.scale_log2e) : m_g8;

  if (p.sink != nullptr && split == 0) {
    if (valid_g) {
      const float s_l2 = p.sink[p.sink_tok ? qrow_g : qh_g] * LOG2E_F;
      if (l_g == 0.f) {
        m_l2_g = s_l2;
        l_g = 1.f;
      } else {
        l_g += exp2f(s_l2 - m_l2_g);
      }
    }
    if (valid_g8) {
      const float s_l2 = p.sink[p.sink_tok ? qrow_g8 : qh_g8] * LOG2E_F;
      if (l_g8 == 0.f) {
        m_l2_g8 = s_l2;
        l_g8 = 1.f;
      } else {
        l_g8 += exp2f(s_l2 - m_l2_g8);
      }
    }
  }

  const float inv_g = l_g > 0.f ? (1.f / l_g) : 0.f;
  const float inv_g8 = l_g8 > 0.f ? (1.f / l_g8) : 0.f;

  if (p.o_accum != nullptr) {
    float* const oa = p.o_accum + (long long)split * p.q_rows_total * D;
    float* const ls = p.lse_accum + (long long)split * p.q_rows_total;
    if (valid_g) {
#pragma unroll
      for (int nt = 0; nt < NT_O; ++nt) {
        const int col = d_off + nt * 8 + 2 * c;
        oa[qrow_g * D + col] = o_acc[nt][0] * inv_g;
        oa[qrow_g * D + col + 1] = o_acc[nt][1] * inv_g;
      }
      if (c == 0 && d_half == 0) {
        ls[qrow_g] = l_g > 0.f ? (m_l2_g + log2f(l_g)) * LN2_F : -INFINITY;
      }
    }
    if (valid_g8) {
#pragma unroll
      for (int nt = 0; nt < NT_O; ++nt) {
        const int col = d_off + nt * 8 + 2 * c;
        oa[qrow_g8 * D + col] = o_acc[nt][2] * inv_g8;
        oa[qrow_g8 * D + col + 1] = o_acc[nt][3] * inv_g8;
      }
      if (c == 0 && d_half == 0) {
        ls[qrow_g8] = l_g8 > 0.f ? (m_l2_g8 + log2f(l_g8)) * LN2_F : -INFINITY;
      }
    }
  } else {
    if (valid_g) {
      uint8_t* const ob = p.out + (long long)(q0 + tok_g) * p.out_tok_bytes +
                          (long long)qh_g * p.out_head_bytes;
#pragma unroll
      for (int nt = 0; nt < NT_O; ++nt) {
        const int col = d_off + nt * 8 + 2 * c;
        *reinterpret_cast<uint32_t*>(ob + col * 2) =
            Loader::pack_x2(o_acc[nt][0] * inv_g, o_acc[nt][1] * inv_g);
      }
      if (p.lse != nullptr && c == 0 && d_half == 0) {
        p.lse[qrow_g] = l_g > 0.f ? (m_l2_g + log2f(l_g)) * LN2_F : -INFINITY;
      }
    }
    if (valid_g8) {
      uint8_t* const ob8 = p.out + (long long)(q0 + tok_g8) * p.out_tok_bytes +
                           (long long)qh_g8 * p.out_head_bytes;
#pragma unroll
      for (int nt = 0; nt < NT_O; ++nt) {
        const int col = d_off + nt * 8 + 2 * c;
        *reinterpret_cast<uint32_t*>(ob8 + col * 2) =
            Loader::pack_x2(o_acc[nt][2] * inv_g8, o_acc[nt][3] * inv_g8);
      }
      if (p.lse != nullptr && c == 0 && d_half == 0) {
        p.lse[qrow_g8] = l_g8 > 0.f ? (m_l2_g8 + log2f(l_g8)) * LN2_F : -INFINITY;
      }
    }
  }
}

#if BF16_KV_FMT == 3
__global__ void __launch_bounds__(NTHREADS) bf16_decode_keys_kernel(const Bf16Shared a) {
  extern __shared__ __align__(128) uint8_t smem[];
  const Bf16Params& p = a.params;
  const int kvh = blockIdx.y, tid = threadIdx.x;
  if (p.key_first + (long long)blockIdx.x * codec::SHARED_KEYS >= p.cu_k[p.num_seqs]) return;
  codec::Side k = codec::side_of(p, false, kvh, smem_u32(smem)), v = codec::side_of(p, true, kvh, smem_u32(smem));
  if constexpr (codec::SHARED_LUT_BYTES > 0) {
    v.lut = k.lut + codec::K_LUT_BYTES;
    codec::stage_side(k.levels, k.lut_bytes, k.lut, tid);
    codec::stage_side(v.levels, v.lut_bytes, v.lut, tid);
    __syncthreads();
  }
  const int part = tid % codec::GROUPS, row0 = tid / codec::GROUPS;
  codec::decode_shared<BF16_BW_K, BF16_PAIR_K>(p, k, kvh, part, row0, a.k);
  codec::decode_shared<BF16_BW_V, BF16_PAIR_V>(p, v, kvh, part, row0, a.v);
}
#endif

}  // namespace

// The constants ride in the fatbin as the template arguments of this empty,
// never-launched kernel; the host reads them off its name.
template <int... V>
__global__ void tkv_bf16_meta_kernel() {}
#if BF16_KV_FMT != 3
#define BF16_BW_K 0
#define BF16_BW_V 0
#define BF16_PAIR_K 0
#define BF16_PAIR_V 0
#endif
constexpr TkvBf16Meta kTkvBf16Meta{TKV_BF16_META_ABI, D,         BF16_KV_FMT,   TM,
                                   TN,                LAUNCH_THREADS, LAUNCH_BYTES,    BF16_SOFTCAP,
                                   BF16_ALIBI,        BF16_RELBIAS, (int)sizeof(Bf16Params),
                                   BF16_BW_K,         BF16_BW_V, BF16_PAIR_K, BF16_PAIR_V};
#define TKV_BF16_META_ARG(name) kTkvBf16Meta.name,
template __global__ void
tkv_bf16_meta_kernel<TKV_BF16_META_FIELDS(TKV_BF16_META_ARG) TKV_BF16_META_END>();
#undef TKV_BF16_META_ARG

// Taking a kernel's address instantiates it.
[[maybe_unused]] static const void* const tkv_bf16_kernel_table[] = {
#if BF16_KV_FMT == 3
    (const void*)bf16_decode_keys_kernel,
#endif
    (const void*)bf16_paged_prefill_kernel<ActiveLoader, true>,
    (const void*)bf16_paged_prefill_kernel<ActiveLoader, false>};
