// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The fused compress+store (tkv/kernels/cuda_compress_store.py): raw bf16 K/V
// in, WHT rotate + quantize + bit-pack + scatter to the cache in one launch,
// plus the OSCAR K/V pre-transform and the one-launch rotate+compress.
//
// One translation unit, two builds (tkv/kernels/_devmod.py):
// - device-only (-DTQ_DEVICE_ONLY, no torch): the kernels, and the variant's
//   constants on a marker kernel (_cuda_compress_store_kernels.cuh), as a
//   fatbin the once-per-torch launch pipeline serves
//   (_cuda_compress_store_adapter.cpp);
// - in-process (a torch extension): the same kernels behind the same pipeline
//   (_cuda_compress_store_host.h) over host stubs, kept as the machine-code
//   reference the device-only build is held to
//   (tests/kernels/test_compress_store_devmod_sass.py).
//
// A variant's constants arrive as TKV_CS_* defines (cuda_compress_store.py,
// ``_cs_defines``), named below after the includes so no header sees them.
#ifndef TQ_DEVICE_ONLY
#include <torch/extension.h>
#endif
#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cstring>
#include <cuda_runtime.h>
#include "_tkv_pdl.cuh"
#ifndef TQ_DEVICE_ONLY
#include <c10/cuda/CUDAStream.h>
#endif
#include <cmath>
#include <cstdint>

// Compile-time constants
#define HEAD_DIM TKV_CS_HEAD_DIM
#define D_PAD TKV_CS_D_PAD
#define D_STORE TKV_CS_D_STORE
#define LOG_D TKV_CS_LOG_D
#define K_BIT_WIDTH TKV_CS_K_BIT_WIDTH
#define V_BIT_WIDTH TKV_CS_V_BIT_WIDTH
#define K_PACKED_DIM TKV_CS_K_PACKED_DIM
#define V_PACKED_DIM TKV_CS_V_PACKED_DIM
#define K_NUM_BOUNDARIES TKV_CS_K_NUM_BOUNDARIES
#define V_NUM_BOUNDARIES TKV_CS_V_NUM_BOUNDARIES
#define K_EPB TKV_CS_K_EPB
#define V_EPB TKV_CS_V_EPB
// vq2 BW=4 grid LUT geometry. From the Python constants that BUILD the table
// (_VQ2_LUT_*) so the reader and the writer cannot describe different grids —
// a silent mismatch here reads the wrong cell for every pair, which is a
// plausible-looking cache, not a crash.
#define VQ2_LUT_G TKV_CS_VQ2_LUT_G
#define VQ2_LUT_SIGMAS TKV_CS_VQ2_LUT_SIGMAS
#define VQ2_LUT_EXACT_SCAN TKV_CS_VQ2_LUT_EXACT_SCAN
#define NORM_BYTES 2  // bf16 Lloyd L2 norm (per vector)
#define K_META_BYTES 2  // single bf16 L2 norm
#define V_META_BYTES 2  // single bf16 L2 norm
#define NUM_KV_HEADS TKV_CS_NUM_KV_HEADS
// Section offsets within a slot (fused_cs_layout).
#define V_PACKED_OFF TKV_CS_V_PACKED_OFF
#define K_NORM_OFF TKV_CS_K_NORM_OFF
#define V_NORM_OFF TKV_CS_V_NORM_OFF
#define TOTAL_BYTES TKV_CS_TOTAL_BYTES
// Page-tail slots (fused_cs_layout with a page size): a page's code rows at
// CODE_STRIDE, then every token's norms at NORM_STRIDE; the norm offsets
// above are then from the tail's start. The page size is the launch's
// (the cache's dim 1), so one build serves every page size.
#define PAGE_TAIL TKV_CS_PAGE_TAIL
#define NORM_STRIDE TKV_CS_NORM_STRIDE
#define CODE_STRIDE (TOTAL_BYTES - NORM_STRIDE)
#define INV_SQRT_D TKV_CS_INV_SQRT_D
#define EPT TKV_CS_EPT  // elements per thread (D_PAD / 32)
#define K_NORM_CORRECT TKV_CS_K_NORM_CORRECT  // 1=compress-side NC for K
#define WARPS_PER_BLOCK TKV_CS_WARPS_PER_BLOCK  // 1, 2, or 4 — each warp owns one (token, head)
#define K_NUM_BOUNDARIES_C K_NUM_BOUNDARIES
#define V_NUM_BOUNDARIES_C V_NUM_BOUNDARIES
#define K_NUM_CENTROIDS TKV_CS_K_NUM_CENTROIDS
#define V_NUM_CENTROIDS TKV_CS_V_NUM_CENTROIDS
#define VQ_MODE_K TKV_CS_VQ_MODE_K  // 1=group-2 VQ quantize K side (4**K_BIT_WIDTH-entry 2-D codebook over adjacent pairs)
#define VQ_MODE_V TKV_CS_VQ_MODE_V  // 1=group-2 VQ quantize V side
#define VQ_NCENT_K TKV_CS_VQ_NCENT_K
#define VQ_NCENT_V TKV_CS_VQ_NCENT_V

// The Hadamard block lane ``lane``'s elements fall in at stored width D_STORE
// (tkv.core.hadamard_blocks: one power-of-two block per set bit, largest
// first; 0 past the stored width), and 1/sqrt of a block size. A
// power-of-two build has one block and never calls them.
__host__ __device__ constexpr int tkv_wht_top_bit(int x)
{
    int b = 1;
    while (b * 2 <= x) b *= 2;
    return b;
}

// 1/sqrt(2^k) as the shortest decimal that round-trips the double, then
// rounded to float: the literal a block size's scale has always compiled from.
__host__ __device__ constexpr float tkv_wht_inv_sqrt_pow2(int b)
{
    return b == 1 ? 1.0f
         : b == 2 ? 0.7071067811865475f
         : b == 4 ? 0.5f
         : b == 8 ? 0.35355339059327373f
         : b == 16 ? 0.25f
         : b == 32 ? 0.17677669529663687f
         : b == 64 ? 0.125f
         : b == 128 ? 0.08838834764831843f
         : b == 256 ? 0.0625f
         : b == 512 ? 0.044194173824159216f
         : 0.03125f;
}

template <int REM, int END>
__device__ __forceinline__ int tkv_wht_block_from(int d)
{
    if constexpr (REM == 0) {
        return 0;
    } else {
        constexpr int b = tkv_wht_top_bit(REM);
        return d < END + b ? b : tkv_wht_block_from<REM - b, END + b>(d);
    }
}

template <int REM>
__device__ __forceinline__ float tkv_wht_inv_sqrt_from(int b)
{
    if constexpr (REM == 0) {
        return 1.0f;
    } else {
        constexpr int top = tkv_wht_top_bit(REM);
        constexpr float inv = tkv_wht_inv_sqrt_pow2(top);
        return b == top ? inv : tkv_wht_inv_sqrt_from<REM - top>(b);
    }
}

__device__ __forceinline__ int tkv_wht_block(int lane)
{
    const int d = lane * EPT;
    return tkv_wht_block_from<D_STORE, 0>(d);
}
__device__ __forceinline__ float tkv_wht_inv_sqrt(int b)
{
    return tkv_wht_inv_sqrt_from<D_STORE>(b);
}

// The codec rotation of one warp-held row, in place: the Sylvester WHT and its
// 1/sqrt(block) normalization. An exact head's rotation is block-diagonal
// (tkv_wht_block): a cross-lane stage whose partner sits in another block is
// skipped, which every lane of a block agrees on.
__device__ __forceinline__ void tkv_wht_normalized(float (&y)[EPT], int lane)
{
    const int wht_block = tkv_wht_block(lane);
    #pragma unroll
    for (int s = 0; s < 5; s++) {
        int po = 1 << s;
        const bool in_block = D_STORE == D_PAD || EPT * po < wht_block;
        #pragma unroll
        for (int e = 0; e < EPT; e++) {
            float p = __shfl_xor_sync(0xffffffff, y[e], po);
            if (in_block) y[e] = (lane & po) ? (p - y[e]) : (y[e] + p);
        }
    }
    #pragma unroll
    for (int s = 0; s < (LOG_D - 5); s++) {
        int half = 1 << s;
        #pragma unroll
        for (int j = 0; j < EPT; j += (half << 1)) {
            #pragma unroll
            for (int k = 0; k < half; k++) {
                float a = y[j+k], b = y[j+k+half];
                y[j+k] = a + b; y[j+k+half] = a - b;
            }
        }
    }
    const float inv_sqrt_block = D_STORE == D_PAD ? INV_SQRT_D : tkv_wht_inv_sqrt(wht_block);
    #pragma unroll
    for (int e = 0; e < EPT; e++) y[e] *= inv_sqrt_block;
}

// A page-tail slot's code row and norm base on a page of PS tokens (PS > 0:
// a compile-time page, the served 16 and 256; 0: the launch's page_size).
template <int PS>
__device__ __forceinline__ void tkv_page_rows(
    uint8_t* cache, int64_t slot, int page_size, int64_t page_stride, uint8_t*& row, uint8_t*& nrow)
{
    const int64_t ps = PS > 0 ? (int64_t)PS : (int64_t)page_size;
    const int64_t pg = slot / ps;
    const int64_t entry = slot - pg * ps;
    uint8_t* page = cache + pg * page_stride;
    row = page + entry * CODE_STRIDE;
    nrow = page + ps * CODE_STRIDE + entry * NORM_STRIDE;
}
// A slot's code row, and the base its norms are written at (+ *_NORM_OFF).
// PS > 0: the page size, fixed at compile time; 0: the launch's page_size.
// page_stride: bytes between pages. Row slots take 0 for abutting pages (the
// slot index alone addresses them); otherwise page_size is the page's slots.
template <int PS = 0>
__device__ __forceinline__ void tkv_slot_rows(
    uint8_t* cache, int64_t slot, int64_t slot_stride, int page_size, int64_t page_stride,
    uint8_t*& row, uint8_t*& nrow)
{
#if PAGE_TAIL
    if constexpr (PS > 0) {
        tkv_page_rows<PS>(cache, slot, page_size, page_stride, row, nrow);
    } else if (page_size == 16) {
        tkv_page_rows<16>(cache, slot, page_size, page_stride, row, nrow);
    } else if (page_size == 256) {
        tkv_page_rows<256>(cache, slot, page_size, page_stride, row, nrow);
    } else {
        tkv_page_rows<0>(cache, slot, page_size, page_stride, row, nrow);
    }
#else
    if (page_stride != 0) {
        const int64_t pg = slot / page_size;
        row = cache + pg * page_stride + (slot - pg * page_size) * slot_stride;
    } else {
        row = cache + ((slot_stride == TOTAL_BYTES) ? (slot * (int64_t)TOTAL_BYTES)
                                                    : (slot * slot_stride));
    }
    nrow = row;
#endif
}


// ────────────────────────────────────────────────────────────────────
// Quantize-to-bucket thresholding.
//
// The linear scan computes ``bucket = #{ i : y > bounds[i] }`` over the
// NBOUNDS sorted-ascending Lloyd-Max boundaries (boundaries are midpoints
// of sorted centroids, hence strictly ascending). For production TQ4 that
// is at most 15 compares per element and the unrolled linear loop is
// optimal; the quantize block below keeps it for those widths.
//
// For wider codebooks (BW >= 4: 15..255 boundaries) the linear scan costs
// NBOUNDS compares per element. ``tq_threshold_lb`` replaces it with a
// fully-unrolled, BRANCHLESS binary lower_bound that is NUMERICALLY
// IDENTICAL to the linear count:
//
//   linear bucket = #{ i : y > bounds[i] }                  (predicate y > b)
//   lower_bound   = #{ i : bounds[i] < y }                  (predicate b < y)
//
// ``y > bounds[i]`` and ``bounds[i] < y`` are the same IEEE ordered
// comparison on the same two operands (both yield false for NaN and for
// equality), so the count is bit-identical to the linear scan, with the
// same tie-breaking on exact-boundary hits.
//
// Unlike a textbook ``while (lo < hi)`` search, this runs a COMPILE-TIME
// FIXED number of steps — one per power-of-two from the largest <= NBOUNDS
// down to 1 — with a predicated ``pos += step`` update. The trip count is
// independent of ``y``, so every lane of a warp executes the same
// instructions: no warp divergence (the failure mode a data-dependent
// search has on SIMT). Cost is floor(log2(NBOUNDS))+1 branchless steps
// (4 at BW=4 ... 8 at BW=8) vs NBOUNDS linear compares. Selected for
// BW >= 4 in the quantize block; BW in {2,3} keeps the linear scan, whose
// 3/7 branchless compares are cheaper than the search setup.
__host__ __device__ constexpr int tq_prev_pow2(int n) {
    int p = 1;
    while ((p << 1) <= n) p <<= 1;
    return p;
}

template<int NBOUNDS>
__device__ __forceinline__ int tq_threshold_lb(
    float y, const float* __restrict__ bounds
) {
    // Branchless binary-lifting lower_bound: returns #{ i : bounds[i] < y }.
    // ``step`` halves from tq_prev_pow2(NBOUNDS); the (idx < NBOUNDS) guard
    // keeps the probe in range for non-power-of-two NBOUNDS (15/31/63/127/255).
    int pos = 0;
    #pragma unroll
    for (int step = tq_prev_pow2(NBOUNDS); step > 0; step >>= 1) {
        int idx = pos + step - 1;
        bool adv = (idx < NBOUNDS) && (bounds[idx] < y);
        pos = adv ? (pos + step) : pos;
    }
    return pos;
}

// Extract 8 bits starting at ``bitpos`` from a lane's LANE_WORDS-wide bit
// register. ``bitpos`` is lane-varying, so the word index is selected by a
// fully-unrolled predicated OR rather than a dynamic subscript — a dynamic
// index into a register array would spill the whole register to local memory.
// The high-word merge is written as ``(hi << 1) << (31 - sh)`` so it is
// defined (and contributes 0) at sh == 0, where ``hi << 32`` would be UB.
template<int NW>
__device__ __forceinline__ uint32_t tq_extract8(
    const uint32_t (&w)[NW], int bitpos
) {
    const int idx = bitpos >> 5;
    const int sh = bitpos & 31;
    uint32_t lo = 0u, hi = 0u;
    #pragma unroll
    for (int i = 0; i < NW; i++) {
        lo |= (i == idx) ? w[i] : 0u;
        hi |= (i == idx + 1) ? w[i] : 0u;
    }
    return ((lo >> sh) | ((hi << 1) << (31 - sh))) & 0xFFu;
}

// Compress-side norm-correction tail, shared by both codecs.
//
// Each codec accumulates its own per-lane sum of squares over the codewords
// it actually chose — scalar sums ``centroids[bucket]^2`` per element, vq2
// sums ``cx^2 + cy^2`` per chosen 2-D codeword — and everything after that
// is identical: warp-reduce the partial sums, scale the stored norm by
// 1/||chosen codewords||, round to bf16. Shared so the epsilon and the
// rounding mode cannot drift between the two arms; the dequant side
// reproduces a renormalised vector with a single multiply by this norm.
__device__ __forceinline__ __nv_bfloat16 tq_nc_finalize(float cent_ssq, float norm)
{
    #pragma unroll
    for (int off = 16; off > 0; off >>= 1)
        cent_ssq += __shfl_xor_sync(0xffffffff, cent_ssq, off);
    return __float2bfloat16_rn(norm * rsqrtf(cent_ssq + 1e-20f));
}

// Warp-cooperative WHT + Lloyd-Max quantize + pack.
// Templated on BW, PACKED_DIM, EPB, NUM_BOUNDS for compile-time specialization.
//
// The body takes the vector IN REGISTERS (``y``: this lane's EPT elements,
// zero past HEAD_DIM) so a caller that has just computed the vector -- the
// pre-transform prologue below -- hands it over without a store and a
// reload; the kernel loads a stored row with ``tkv_load_row`` among its other
// reads. ``sc`` is this lane's per-channel scales (``tkv_load_scale``).
template<int BW, int PKD, int ELPB, int NBOUNDS, bool NORM_CORRECT, bool VQMODE = false>
__device__ __forceinline__ void warp_compress_regs_sc(
    float (&y)[EPT],
    const float* __restrict__ bounds,
    const float* __restrict__ centroids,  // unused when !NORM_CORRECT
    const float (&sc)[EPT],               // this lane's 1/s_c (tkv_load_scale)
    uint8_t* __restrict__ packed_out,
    __nv_bfloat16* __restrict__ norm_out,
    int lane,
    // Optional rotated-vector side output (fresh-diagonal prefill):
    // the exact codec-basis vector the quantizer thresholds, scaled
    // back by the (bf16-rounded, pre-NC) norm — i.e. WHT(x/s) — so a
    // consumer gets the UNQUANTIZED rotated chunk for free. nullptr =>
    // no extra stores (the branch is warp-uniform and ~free).
    __nv_bfloat16* __restrict__ rot_out = nullptr,
    // Group-2 VQ codebook, flat (4**BW * 2,) fp32 laid out
    // [c0x,c0y,c1x,c1y,...]. unused unless VQMODE.
    const float* __restrict__ vq_centroids = nullptr,
    // SMEM staged codebook: .x=cx .y=cy .z=cx*cx+cy*cy
    const float4* __restrict__ vq_sm = nullptr,
    // Optional s8 ring row (nullptr => off): the same rotated vector as
    // rot_out, rounded to bf16, then per-row symmetric s8 with scale
    // amax / 127 -- the representation (and arithmetic) of
    // turbo_attn_int8's quantize_group_s8, so a ring row and an s8 fresh
    // key are one format.
    int8_t* __restrict__ ring_q_out = nullptr,
    float* __restrict__ ring_s_out = nullptr
) {
    float norm_sq = 0.0f;

    // Per-channel pre-scale: y <- x * (1/s_c). MUST happen BEFORE norm_sq
    // accumulation (data-dependent norm can't be folded into R). scale_inv
    // is ones when no calibration scales are loaded — branchless no-op.
    #pragma unroll
    for (int e = 0; e < EPT; e++) {
        int d = lane * EPT + e;
        float val = y[e];
        val *= sc[e];
        y[e] = val;
        norm_sq += val * val;
    }

    #pragma unroll
    for (int offset = 16; offset > 0; offset >>= 1)
        norm_sq += __shfl_xor_sync(0xffffffff, norm_sq, offset);
    // Compute fp32 norm, then round-trip through bf16 BEFORE computing
    // inv_norm so in-kernel scaling matches what decode reads back.
    // Compress and decompress agree on the (truncated) norm value.
    float norm = sqrtf(norm_sq + 1e-20f);
    __nv_bfloat16 norm_bf16 = __float2bfloat16_rn(norm);
    norm = __bfloat162float(norm_bf16);
    float inv_norm = 1.0f / norm;
    // NC path overrides this norm after quantize; deferred write below.

    #pragma unroll
    for (int e = 0; e < EPT; e++) {
        y[e] = y[e] * inv_norm;
    }

    tkv_wht_normalized(y, lane);

    // Fresh-diagonal rotated side output: y * norm == WHT(x/s) — the
    // dequant target minus the quantization. Uses the pre-NC norm (the
    // same value y was divided by), so the product recovers the true
    // rotated vector regardless of the NC storage convention below.
    if (rot_out != nullptr) {
        if constexpr (HEAD_DIM % EPT == 0 && HEAD_DIM == 32 * EPT && EPT == 4) {
            if ((reinterpret_cast<uintptr_t>(rot_out) & 7u) == 0u) {
                uint16_t b[4];
                #pragma unroll
                for (int e = 0; e < 4; e++) b[e] = __bfloat16_as_ushort(__float2bfloat16_rn(y[e] * norm));
                uint2 v = make_uint2((uint32_t)b[0] | ((uint32_t)b[1] << 16),
                                     (uint32_t)b[2] | ((uint32_t)b[3] << 16));
                reinterpret_cast<uint2*>(rot_out)[lane] = v;
            } else {
                #pragma unroll
                for (int e = 0; e < EPT; e++)
                    rot_out[lane * EPT + e] = __float2bfloat16_rn(y[e] * norm);
            }
        } else if constexpr (HEAD_DIM % EPT == 0 && HEAD_DIM == 32 * EPT && EPT == 8) {
            if ((reinterpret_cast<uintptr_t>(rot_out) & 15u) == 0u) {
                uint16_t b[8];
                #pragma unroll
                for (int e = 0; e < 8; e++) b[e] = __bfloat16_as_ushort(__float2bfloat16_rn(y[e] * norm));
                uint4 v = make_uint4((uint32_t)b[0] | ((uint32_t)b[1] << 16),
                                     (uint32_t)b[2] | ((uint32_t)b[3] << 16),
                                     (uint32_t)b[4] | ((uint32_t)b[5] << 16),
                                     (uint32_t)b[6] | ((uint32_t)b[7] << 16));
                reinterpret_cast<uint4*>(rot_out)[lane] = v;
            } else {
                #pragma unroll
                for (int e = 0; e < EPT; e++)
                    rot_out[lane * EPT + e] = __float2bfloat16_rn(y[e] * norm);
            }
        } else {
            #pragma unroll
            for (int e = 0; e < EPT; e++) {
                int d = lane * EPT + e;
                if (d < HEAD_DIM)
                    rot_out[d] = __float2bfloat16_rn(y[e] * norm);
            }
        }
    }
    if (ring_q_out != nullptr) {
        float r[EPT];
        float amax = 0.0f;
        #pragma unroll
        for (int e = 0; e < EPT; e++) {
            int d = lane * EPT + e;
            r[e] = (d < HEAD_DIM) ? __bfloat162float(__float2bfloat16_rn(y[e] * norm)) : 0.0f;
            amax = fmaxf(amax, fabsf(r[e]));
        }
        #pragma unroll
        for (int off = 16; off > 0; off >>= 1)
            amax = fmaxf(amax, __shfl_xor_sync(0xffffffff, amax, off));
        const float inv = amax > 0.f ? 127.f / amax : 0.f;
        if constexpr (HEAD_DIM % EPT == 0 && HEAD_DIM == 32 * EPT && EPT == 4) {
            if ((reinterpret_cast<uintptr_t>(ring_q_out) & 3u) == 0u) {
                uint32_t packed_q = 0u;
                #pragma unroll
                for (int e = 0; e < 4; e++) {
                    uint8_t qv = (uint8_t)(int8_t)max(-127, min(127, __float2int_rn(r[e] * inv)));
                    packed_q |= ((uint32_t)qv << (8 * e));
                }
                reinterpret_cast<uint32_t*>(ring_q_out)[lane] = packed_q;
            } else {
                #pragma unroll
                for (int e = 0; e < EPT; e++)
                    ring_q_out[lane * EPT + e] = (int8_t)max(-127, min(127, __float2int_rn(r[e] * inv)));
            }
        } else if constexpr (HEAD_DIM % EPT == 0 && HEAD_DIM == 32 * EPT && EPT == 8) {
            if ((reinterpret_cast<uintptr_t>(ring_q_out) & 7u) == 0u) {
                uint32_t lo = 0u, hi = 0u;
                #pragma unroll
                for (int e = 0; e < 4; e++) {
                    uint8_t q0 = (uint8_t)(int8_t)max(-127, min(127, __float2int_rn(r[e] * inv)));
                    uint8_t q1 = (uint8_t)(int8_t)max(-127, min(127, __float2int_rn(r[e + 4] * inv)));
                    lo |= ((uint32_t)q0 << (8 * e));
                    hi |= ((uint32_t)q1 << (8 * e));
                }
                reinterpret_cast<uint2*>(ring_q_out)[lane] = make_uint2(lo, hi);
            } else {
                #pragma unroll
                for (int e = 0; e < EPT; e++)
                    ring_q_out[lane * EPT + e] = (int8_t)max(-127, min(127, __float2int_rn(r[e] * inv)));
            }
        } else {
            #pragma unroll
            for (int e = 0; e < EPT; e++) {
                int d = lane * EPT + e;
                if (d < HEAD_DIM)
                    ring_q_out[d] = (int8_t)max(-127, min(127, __float2int_rn(r[e] * inv)));
            }
        }
        if (lane == 0) *ring_s_out = amax * (1.f / 127.f);
    }

    // ────────────────────────────────────────────────────────────────
    // Quantize. Two codecs, selected at compile time; each fills the same
    // ``buckets[EPT]`` contract (one BW-bit field per element, low element
    // first) that the canonical-bitstream pack below consumes, so the pack
    // and everything around it has exactly one implementation.
    //
    // The VQ arm is constexpr-eliminated in the VQMODE=false
    // specialization, so it cannot perturb the scalar codegen.
    //
    // Group-2 VQ nearest-centroid search reduces to a small
    // (1x2)@(2xVQ_NCENT) distance computation + argmin per adjacent-channel
    // pair (NOT a per-element scalar loop): for centroid j,
    // ||p-c_j||^2 = |p|^2 - 2*p.c_j + |c_j|^2; |p|^2 is argmin-invariant
    // so only -2*p.c_j + |c_j|^2 is evaluated per j. This lane owns EPT/2
    // pairs (D=128 canonical: EPT=4 -> 2 pairs/lane, 32 lanes -> 64
    // pairs/vector).
    //
    // Two searches, selected by width:
    //
    //   BW == 3 || BW == 4 (VQ_NCENT=64 or 256) — GRID LOOKUP WITH EXACT
    //     FALLBACK. Each lane resolves its own EPT/2 pairs independently;
    //     there is no cross-lane traffic. A per-pair 64- or 256-way scan
    //     would spend dozens of iterations per pair, so the common case
    //     instead probes a VQ2_LUT_G x VQ2_LUT_G grid over the pair plane
    //     (built on the host by _vq2_grid_lut): the cell holding (p0,p1)
    //     names at most 4 candidate codewords, packed one byte each into a
    //     32-bit word, and only those 4 are compared. A point off the grid,
    //     or a cell the builder could not bound to four candidates (the
    //     VQ2_LUT_EXACT_SCAN marker), takes a plain runtime VQ_NCENT-way
    //     scan over the shared-memory codebook instead, so the result is
    //     the exact nearest codeword for every input.
    //
    //     Tie-break: both paths scan candidates in ascending codeword
    //     index with a strict "<", so equal distances keep the smallest
    //     index, the same order as the reference linear scan. The table
    //     builder stores each cell's four candidates sorted ascending by
    //     index, which this ordering depends on.
    //
    //   other BW (e.g. BW == 2, VQ_NCENT=16) — STREAMING SEARCH. The grid
    //     table is only built for the 64- and 256-entry codebooks. This arm
    //     holds NO centroid in a register across iterations: one runtime
    //     (NOT unrolled) pass over the codebook keeps only the running
    //     (best distance, best index) per owned pair, so live state is
    //     2*(EPT/2) floats regardless of VQ_NCENT. Every lane reads the
    //     same vq_centroids[j] at the same step, so the load is a
    //     warp-uniform broadcast out of L1 rather than 32 divergent
    //     addresses. Loop order is centroid-major (codebook read once,
    //     reused across the lane's own pairs).
    //
    //     Ascending-j scan with strict "<" keeps the smallest-index
    //     minimum, the same total order as the BW=3/4 paths.
    // ────────────────────────────────────────────────────────────────
    int buckets[EPT];
    if constexpr (VQMODE) {
        // vq2 quantises ADJACENT channel pairs, so the lane's slice must
        // split into whole pairs. Every servable head_dim gives EPT >= 2.
        static_assert(EPT % 2 == 0, "vq2 pairs adjacent channels: EPT must be even");
        constexpr int VQ_NCENT = 1 << (2 * BW);  // 4**BW group-2 codewords

        uint32_t pair_idx[EPT / 2];
        float cent_ssq_local = 0.0f;

        if constexpr (BW == 3 || BW == 4) {
            // GRID-BUCKETED EXACT SEARCH.  The rotated vector is unit-norm,
            // so every pair (p0,p1) is an iid-Gaussian-like 2D point with
            // sigma = 1/sqrt(D_STORE).  On a VQ2_LUT_G x VQ2_LUT_G grid over
            // +-VQ2_LUT_SIGMAS sigma, the builder proves per cell (interval
            // bound, see _vq2_grid_lut) which codewords can win anywhere in
            // it; where that set fits four, the VQ_NCENT-way scan collapses
            // to a 4-way one plus one 32-bit table read.
            //
            // The result is the exact nearest codeword for every input, under
            // the same ascending-index tie-break, because the two cases the
            // probe cannot serve — a point off the grid, and a cell whose
            // bound did not close — both scan the whole codebook.  Nothing
            // here assumes the bound closes everywhere; the table is an
            // accelerator, not an approximation.
            constexpr int LUT_G = VQ2_LUT_G;
            const uint32_t* vq_lut =
                reinterpret_cast<const uint32_t*>(vq_centroids + 2 * VQ_NCENT);
            const float LUT_T = VQ2_LUT_SIGMAS * rsqrtf((float)D_STORE);
            const float LUT_SC = (float)LUT_G / (2.0f * LUT_T);

            uint32_t miss_pi_mask = 0u;
            uint32_t c4_arr[EPT / 2];

            // Issue all EPT/2 LUT probes in flight simultaneously to hide L2 latency
            // across the 256 KiB table before consuming any result.
            #pragma unroll
            for (int pi = 0; pi < EPT / 2; pi++) {
                float p0 = y[2 * pi], p1 = y[2 * pi + 1];
                float fx = (p0 + LUT_T) * LUT_SC;
                float fy = (p1 + LUT_T) * LUT_SC;
                bool inb = (fx >= 0.0f) & (fx < (float)LUT_G) &
                           (fy >= 0.0f) & (fy < (float)LUT_G);
                c4_arr[pi] = inb ? __ldg(&vq_lut[(int)fx * LUT_G + (int)fy])
                                 : VQ2_LUT_EXACT_SCAN;
            }

            #pragma unroll
            for (int pi = 0; pi < EPT / 2; pi++) {
                float p0 = y[2 * pi], p1 = y[2 * pi + 1];
                uint32_t c4 = c4_arr[pi];
                if (c4 == VQ2_LUT_EXACT_SCAN) {
                    miss_pi_mask |= (1u << pi);
                    pair_idx[pi] = 0u;
                } else {
                    float best_d = 3.0e38f;
                    int best_j = 0;
                    float best_cc = 0.0f;
                    #pragma unroll
                    for (int t = 0; t < 4; t++) {
                        int jj = (int)((c4 >> (8 * t)) & 0xFFu);
                        float4 c = vq_sm[jj];
                        float d = c.z - 2.0f * (p0 * c.x + p1 * c.y);
                        bool better = d < best_d;
                        best_d = better ? d : best_d;
                        best_j = better ? jj : best_j;
                        best_cc = better ? c.z : best_cc;
                    }
                    pair_idx[pi] = (uint32_t)best_j;
                    if constexpr (NORM_CORRECT) {
                        if (D_STORE == D_PAD || lane * EPT + 2 * pi < D_STORE)
                            cent_ssq_local += best_cc;
                    }
                }
            }

            // Hoisted exact-scan fallback outside the unrolled pi loop: keeps
            // one shared copy instead of EPT/2 inlined copies per K/V call so
            // the common 0-miss fast path stays compact (no I-cache bloat).
            // Warp-cooperative when <=8 lanes miss; fused single-pass scan
            // when >8 lanes miss so all-miss latency stays bounded too.
            unsigned int active_pis = miss_pi_mask;
            #pragma unroll
            for (int off = 16; off > 0; off >>= 1) {
                active_pis |= __shfl_xor_sync(0xffffffffu, active_pis, off);
            }
            if (active_pis != 0u) {
                uint32_t bulk_pi_mask = 0u;
                #pragma unroll 1
                while (active_pis != 0u) {
                    const int pi = __ffs((int)active_pis) - 1;
                    active_pis &= active_pis - 1u;
                    const bool need_exact = ((miss_pi_mask >> pi) & 1u) != 0u;
                    unsigned int miss_mask = __ballot_sync(0xffffffffu, need_exact);
                    if (__popc(miss_mask) > 8) {
                        if (need_exact) bulk_pi_mask |= (1u << pi);
                        continue;
                    }
                    // Compile-time unrolled mux keeps y[] in registers (0 spills).
                    float p0 = 0.0f, p1 = 0.0f;
                    #pragma unroll
                    for (int k = 0; k < EPT / 2; k++) {
                        if (k == pi) { p0 = y[2 * k]; p1 = y[2 * k + 1]; }
                    }
                    int best_j = 0;
                    while (miss_mask != 0u) {
                        const int src = __ffs((int)miss_mask) - 1;
                        miss_mask &= miss_mask - 1u;
                        const float sp0 = __shfl_sync(0xffffffffu, p0, src);
                        const float sp1 = __shfl_sync(0xffffffffu, p1, src);
                        float ld = 3.0e38f;
                        int lj = 0;
                        #pragma unroll 1
                        for (int jj = lane; jj < VQ_NCENT; jj += 32) {
                            float4 c = vq_sm[jj];
                            float d = c.z - 2.0f * (sp0 * c.x + sp1 * c.y);
                            bool better = d < ld;
                            ld = better ? d : ld;
                            lj = better ? jj : lj;
                        }
                        #pragma unroll
                        for (int off = 16; off > 0; off >>= 1) {
                            float od = __shfl_xor_sync(0xffffffffu, ld, off);
                            int oj = __shfl_xor_sync(0xffffffffu, lj, off);
                            bool better = (od < ld) || (od == ld && oj < lj);
                            ld = better ? od : ld;
                            lj = better ? oj : lj;
                        }
                        if (lane == src) {
                            best_j = lj;
                        }
                    }
                    if (need_exact) {
                        #pragma unroll
                        for (int k = 0; k < EPT / 2; k++) {
                            if (k == pi) pair_idx[k] = (uint32_t)best_j;
                        }
                        if constexpr (NORM_CORRECT) {
                            if (D_STORE == D_PAD || lane * EPT + 2 * pi < D_STORE)
                                cent_ssq_local += vq_sm[best_j].z;
                        }
                    }
                }
                // Fused single-pass scan over vq_sm for all bulk-miss (>8 lanes) pairs:
                // reads each centroid once instead of EPT/2 times and skips NaN pairs
                // (where d < best_d is always false -> best_j = 0) in 0 iterations.
                if (bulk_pi_mask != 0u) {
                    float bd[EPT / 2];
                    int bj[EPT / 2];
                    uint32_t fin_mask = 0u;
                    #pragma unroll
                    for (int k = 0; k < EPT / 2; k++) {
                        bd[k] = 3.0e38f;
                        bj[k] = 0;
                        if (((bulk_pi_mask >> k) & 1u) != 0u) {
                            const float p0 = y[2 * k], p1 = y[2 * k + 1];
                            if ((p0 == p0) && (p1 == p1)) {
                                fin_mask |= (1u << k);
                            }
                        }
                    }
                    if (fin_mask != 0u) {
                        #pragma unroll 1
                        for (int jj = 0; jj < VQ_NCENT; jj++) {
                            const float4 c = vq_sm[jj];
                            #pragma unroll
                            for (int k = 0; k < EPT / 2; k++) {
                                if (((fin_mask >> k) & 1u) != 0u) {
                                    const float d = c.z - 2.0f * (y[2 * k] * c.x + y[2 * k + 1] * c.y);
                                    if (d < bd[k]) {
                                        bd[k] = d;
                                        bj[k] = jj;
                                    }
                                }
                            }
                        }
                    }
                    #pragma unroll
                    for (int k = 0; k < EPT / 2; k++) {
                        if (((bulk_pi_mask >> k) & 1u) != 0u) {
                            pair_idx[k] = (uint32_t)bj[k];
                            if constexpr (NORM_CORRECT) {
                                if (D_STORE == D_PAD || lane * EPT + 2 * k < D_STORE)
                                    cent_ssq_local += vq_sm[bj[k]].z;
                            }
                        }
                    }
                }
            }
        } else {
            float best_d[EPT / 2];
            #pragma unroll
            for (int pi = 0; pi < EPT / 2; pi++) {
                best_d[pi] = 3.0e38f;
                pair_idx[pi] = 0u;
            }
            for (int j = 0; j < VQ_NCENT; j++) {
                float cx = vq_centroids[2 * j];
                float cy = vq_centroids[2 * j + 1];
                float cc = cx * cx + cy * cy;
                #pragma unroll
                for (int pi = 0; pi < EPT / 2; pi++) {
                    float d = cc - 2.0f * (y[2 * pi] * cx + y[2 * pi + 1] * cy);
                    bool better = d < best_d[pi];
                    best_d[pi] = better ? d : best_d[pi];
                    pair_idx[pi] = better ? (uint32_t)j : pair_idx[pi];
                }
            }
            if constexpr (NORM_CORRECT) {
                #pragma unroll
                for (int pi = 0; pi < EPT / 2; pi++) {
                    float ccx = vq_centroids[2 * pair_idx[pi]];
                    float ccy = vq_centroids[2 * pair_idx[pi] + 1];
                    if (D_STORE == D_PAD || lane * EPT + 2 * pi < D_STORE)
                        cent_ssq_local += ccx * ccx + ccy * ccy;
                }
            }
        }

        if constexpr (NORM_CORRECT) norm_bf16 = tq_nc_finalize(cent_ssq_local, norm);
        if (lane == 0) *norm_out = norm_bf16;

        if constexpr (BW == 4) {
            // Byte-per-pair packing: PKD == D_STORE/2 at BW=4, and pairs
            // number contiguously as (lane*EPT + 2*pi)/2 ==
            // lane*(EPT/2) + pi, so the 8-bit pair field IS byte
            // lane*(EPT/2)+pi — a direct contiguous store, identical to
            // what the shared bitstream writer below computes for this
            // width, without its shuffles.
            // An exact head's row is its stored pairs; lanes past them write
            // nothing (the next head's row follows).
            if (D_STORE == D_PAD || lane * EPT < D_STORE) {
                #pragma unroll
                for (int pi = 0; pi < EPT / 2; pi++)
                    packed_out[lane * (EPT / 2) + pi] = (uint8_t)pair_idx[pi];
            }
            return;
        }

        // Split each 2*BW-bit pair index into the two adjacent BW-bit
        // fields the shared canonical writer below emits: element 2*pi
        // carries the low half, 2*pi+1 the high half. This is what makes a
        // vq2 slot exactly packed_dim(BW, head_dim) bytes — see
        // tkv.core's vq2 index-layout contract.
        constexpr uint32_t VQ_HALF_MASK = (1u << BW) - 1u;
        #pragma unroll
        for (int pi = 0; pi < EPT / 2; pi++) {
            buckets[2 * pi]     = (int)(pair_idx[pi] & VQ_HALF_MASK);
            buckets[2 * pi + 1] = (int)((pair_idx[pi] >> BW) & VQ_HALF_MASK);
        }
    } else {
        // Scalar Lloyd-Max. Widths BW >= 4 (15..255 boundaries) use the
        // branchless, divergence-free binary lower_bound (see
        // tq_threshold_lb); widths {2,3} (3/7 boundaries) keep the unrolled
        // linear scan, whose handful of branchless compares beats the
        // search setup. Both paths are numerically identical (same ordered
        // comparison, same tie-breaking) and the branch is resolved at
        // compile time, so each width's codegen contains exactly one path.
        if constexpr (BW >= 4) {
            #pragma unroll
            for (int e = 0; e < EPT; e++)
                buckets[e] = tq_threshold_lb<NBOUNDS>(y[e], bounds);
        } else {
            #pragma unroll
            for (int e = 0; e < EPT; e++) {
                int b = 0;
                #pragma unroll
                for (int i = 0; i < NBOUNDS; i++)
                    b += (y[e] > bounds[i]) ? 1 : 0;
                buckets[e] = b;
            }
        }

        if constexpr (NORM_CORRECT) {
            float cent_ssq = 0.0f;
            #pragma unroll
            for (int e = 0; e < EPT; e++) {
                int d = lane * EPT + e;
                float cv = (d < D_STORE) ? centroids[buckets[e]] : 0.0f;
                cent_ssq += cv * cv;
            }
            norm_bf16 = tq_nc_finalize(cent_ssq, norm);
        }
        if (lane == 0) *norm_out = norm_bf16;
    }

    // ────────────────────────────────────────────────────────────────
    // Canonical-bitstream pack — SINGLE path for every BW in [2, 8], and
    // for vq2 at every width but 4 (whose pair indices arrived here
    // already split into two adjacent BW-bit fields, so the bitstream
    // this emits is identical in shape to the scalar one).
    //
    // The CACHE LAYOUT is one contiguous bitstream of D_STORE elements at
    // BW bits each: ``packed_out`` is ``(D_STORE*BW + 7) / 8 = PKD`` bytes
    // (an exact head's rounded up to whole u32 words, the tail zero),
    // element ``e`` occupies bits ``[e*BW, e*BW + BW)``, and byte ``b``
    // contains bits ``[b*8, b*8 + 8)``. NO per-lane padding. Every
    // reader (``cuda/include/tkv/tq_unpack.cuh::tq_unpack<BW>``,
    // ``_turbo_attn_decode_core.cuh::tq_unpack<BW>``, ``triton_kernels.py:114``,
    // ``tkv/core.py:unpack_indices``) treats the slot as exactly this.
    // Per-lane byte padding is NOT used: for non-byte-aligned widths
    // (BW=3/5/7) it would overshoot ``PKD`` and break the contiguous
    // bitstream assumption every reader relies on.
    //
    // The pack is uniform across BW: each producer lane assembles its EPT
    // buckets into a register holding ``BITS_PER_LANE = EPT*BW`` bits,
    // then a writer-lane phase emits the canonical byte stream.
    // Each output byte has one or two contributing producer lanes; we
    // pull both halves via ``__shfl_sync`` (mask 0xffffffff, all lanes
    // participate in lockstep on a fixed ``BPT_NEW`` iteration count)
    // and stitch the byte. Out-of-range bytes (when PKD doesn't divide
    // 32) are computed but not stored.
    //
    // The per-lane register is LANE_WORDS x uint32, sized from
    // BITS_PER_LANE. It MUST NOT be a single uint64_t: EPT is D_PAD/32,
    // so a head_dim of 512 (Gemma-4 full-attention layers) gives EPT=16
    // and BITS_PER_LANE = 16*BW, which exceeds 64 for every BW >= 5. The
    // producer's ``v << (e*BW)`` would then shift by >= 64, which the
    // hardware takes mod 64 — silently wrapping the high elements onto
    // the low bits and corrupting the whole slot.
    //
    // For byte-aligned widths {2,4,8} a single producer covers each
    // byte (shift=0 or aligned-by-8) and ``L_lo == L_hi``, so those widths
    // emit the same bytes a direct per-byte shift-and-mask would —
    // ``tests/test_cuda_compress_canonical_bitstream.py`` checks it.
    // ────────────────────────────────────────────────────────────────
    // An exact head: the lanes past the stored width carry no element, and the
    // bits they would add past it end the row's last u32 word as zeros.
    if constexpr (D_STORE != D_PAD) {
        #pragma unroll
        for (int e = 0; e < EPT; e++)
            if (lane * EPT + e >= D_STORE) buckets[e] = 0;
    }
    constexpr int BITS_PER_LANE = EPT * BW;       // bits owned by each producer
    constexpr int BPT_NEW = (PKD + 31) / 32;       // bytes per writer lane (ceil)
    constexpr int LANE_WORDS = (BITS_PER_LANE + 31) / 32;  // uint32s per producer

    // Step 1: producer phase — every lane assembles its own
    // BITS_PER_LANE-wide bit register from its EPT buckets. Both the word
    // index and the in-word shift are compile-time constants under the
    // unroll, so this stays in registers. Bits at or above BITS_PER_LANE
    // are never set, which is what lets the writer phase mask by width
    // alone (no explicit BITS_PER_LANE mask needed).
    uint32_t my_words[LANE_WORDS];
    #pragma unroll
    for (int w = 0; w < LANE_WORDS; w++) my_words[w] = 0u;
    #pragma unroll
    for (int e = 0; e < EPT; e++) {
        constexpr uint32_t ELEM_MASK = (uint32_t(1) << BW) - 1u;
        const int bit = e * BW;
        const int w = bit >> 5;
        const int sh = bit & 31;
        const uint32_t v = (uint32_t)(buckets[e]) & ELEM_MASK;
        my_words[w] |= v << sh;
        // Spill into the next word when the element straddles a word
        // boundary. BW <= 8 means this needs sh >= 25, so the shift
        // (32 - sh) is always in [1, 7] — never the UB shift-by-32.
        if (sh + BW > 32 && w + 1 < LANE_WORDS) {
            my_words[w + 1] |= v >> (32 - sh);
        }
    }

    // Step 2: writer phase — every lane writes BPT_NEW canonical bytes.
    // Fixed iteration count + always-mask shfl keeps all 32 lanes in
    // lockstep regardless of OOB. The ``if (b < PKD)`` guards the
    // store, not the shuffle.
    #pragma unroll
    for (int p = 0; p < BPT_NEW; p++) {
        int b = lane * BPT_NEW + p;
        int safe_b = (b < PKD) ? b : 0;
        int bit_lo = safe_b * 8;
        int L_lo = bit_lo / BITS_PER_LANE;
        int L_hi = (bit_lo + 7) / BITS_PER_LANE;
        // Clamp source lanes — OOB src on __shfl_sync returns the
        // calling lane's value, which we then discard via the store
        // guard. Clamping keeps the address sane for static analysis.
        int safe_L_lo = (L_lo < 32) ? L_lo : 0;
        int safe_L_hi = (L_hi < 32) ? L_hi : safe_L_lo;

        // Pull BOTH producer lanes unconditionally — every lane in the
        // warp must reach every __shfl_sync with the full mask, even
        // when this lane's byte only needs L_lo. Sibling lanes whose
        // byte spans two producers ARE inside the divergent else
        // branch below; gating shfl on (L_lo==L_hi) would skip them
        // on the single-producer path and hang the warp at the
        // straddling shfl. Convergence-safe: 2*LANE_WORDS shfls per byte
        // per lane, unconditional. The arithmetic in the divergent branch is
        // ~free (a few shifts + masks) — the win from skipping it is
        // not worth the divergence risk.
        uint32_t lane_lo_bits[LANE_WORDS];
        uint32_t lane_hi_bits[LANE_WORDS];
        #pragma unroll
        for (int w = 0; w < LANE_WORDS; w++) {
            lane_lo_bits[w] = __shfl_sync(0xffffffff, my_words[w], safe_L_lo);
            lane_hi_bits[w] = __shfl_sync(0xffffffff, my_words[w], safe_L_hi);
        }

        uint8_t byte_val;
        if (L_lo == L_hi) {
            int shift = bit_lo - L_lo * BITS_PER_LANE;
            byte_val = (uint8_t)tq_extract8<LANE_WORDS>(lane_lo_bits, shift);
        } else {
            int shift_lo = bit_lo - L_lo * BITS_PER_LANE;
            int n_lo_bits = BITS_PER_LANE - shift_lo;       // bits taken from L_lo
            int n_hi_bits = 8 - n_lo_bits;                  // bits taken from L_hi
            uint32_t lo_part = tq_extract8<LANE_WORDS>(lane_lo_bits, shift_lo)
                               & ((uint32_t(1) << n_lo_bits) - 1u);
            uint32_t hi_part = tq_extract8<LANE_WORDS>(lane_hi_bits, 0)
                               & ((uint32_t(1) << n_hi_bits) - 1u);
            byte_val = (uint8_t)(lo_part | (hi_part << n_lo_bits));
        }

        if (b < PKD) packed_out[b] = byte_val;
    }
}

// This lane's EPT per-channel scales, 1 past D_STORE: what the body multiplies
// each element by. Loaded apart from the body so a caller can issue the read
// together with its others instead of after them.
__device__ __forceinline__ void tkv_load_scale(
    const float* __restrict__ scale_inv, int lane, float (&sc)[EPT]
) {
    #pragma unroll
    for (int e = 0; e < EPT; e++) {
        int d = lane * EPT + e;
        sc[e] = (d < D_STORE) ? scale_inv[d] : 1.0f;
    }
}

// This lane's EPT elements of a bf16 row, zero past HEAD_DIM.
__device__ __forceinline__ void tkv_load_row(
    const __nv_bfloat16* __restrict__ x_ptr, int lane, float (&y)[EPT]
) {
    #pragma unroll
    for (int e = 0; e < EPT; e++) {
        int d = lane * EPT + e;
        y[e] = (d < HEAD_DIM) ? __bfloat162float(x_ptr[d]) : 0.0f;
    }
}

// ────────────────────────────────────────────────────────────────────
// Pre-transform prologue (``TkvPreArgs.k_raw != nullptr``).
//
// The inputs are the RAW projection outputs, and the launch does the
// per-head work the model would otherwise run as separate passes between
// the projection and this kernel: the cast to bf16, the per-head RMSNorm,
// and NEOX RoPE over the leading ``rot_dim`` channels, all in fp32 with the
// roundings the unfused chain makes (one bf16 rounding after the cast, one
// after the norm -- two in mode 1, where the weight multiplies the rounded
// value -- and one after RoPE). K and V are written to ``k_out`` / ``v_out``
// (the fresh bf16 rows the bypass attends over) and handed to the codec in
// registers, so the codes are those of the rows written. Extra warps past
// the KV heads write Q the same way into ``q_out``; they compress nothing.
//
// Every lane holds EPT CONSECUTIVE channels, the codec's own partition, so
// a RoPE pair (d, d + rot_dim/2) is one shuffle apart whenever rot_dim/2 is
// a multiple of EPT; the host refuses anything else.
struct TkvPreArgs {
    const void* q_raw;          // nullptr => no Q warps
    __nv_bfloat16* q_out;       // (rows, num_q_heads, HEAD_DIM) contiguous
    const void* k_raw;          // nullptr => prologue off, key/value are the rows
    const void* v_raw;
    __nv_bfloat16* k_out;       // (rows, NUM_KV_HEADS, HEAD_DIM) contiguous
    __nv_bfloat16* v_out;       // nullptr => v_raw is already that tensor
    long long q_tok_stride;     // elements
    long long q_head_stride;
    long long k_tok_stride;
    long long v_tok_stride;
    int raw_f16;                // raw rows are fp16 (else bf16)
    int rows;                   // rows the prologue writes (>= compressed N)
    int num_q_heads;
    const void* q_norm_w;       // nullptr => that side is not normed
    const void* k_norm_w;
    int norm_w_f32;             // weights fp32 (else bf16)
    int norm_mode;              // 1: bf16(bf16(x*r)*w)  2: bf16(x*r*w)
    float eps;
    const void* positions;
    int pos_i32;
    const void* cos_t;
    const void* sin_t;
    int cs_f32;
    long long cs_stride;
    int rot_dim;                // 0 => no RoPE
    // nullptr => Q leaves in the model basis. Else (HEAD_DIM,) fp32 c, and Q
    // leaves in the codec basis with c folded in: WHT(q * c) / sqrt(block),
    // the K side's own rotation, so a codec kernel reads it as it reads K.
    const float* q_rot_scale;
};

__device__ __forceinline__ float tkv_bf16_round(float x) {
    return __bfloat162float(__float2bfloat16_rn(x));
}

__device__ __forceinline__ void tkv_pre_load(
    const void* base, int raw_f16, int lane, float (&x)[EPT]
) {
    const unsigned short* u = reinterpret_cast<const unsigned short*>(base) + lane * EPT;
    unsigned short h[EPT];
    if constexpr (EPT == 8) {
        uint4 v = *reinterpret_cast<const uint4*>(u);
        memcpy(h, &v, sizeof(h));
    } else if constexpr (EPT == 4) {
        uint2 v = *reinterpret_cast<const uint2*>(u);
        memcpy(h, &v, sizeof(h));
    } else {
        #pragma unroll
        for (int e = 0; e < EPT; e++) h[e] = u[e];
    }
    #pragma unroll
    for (int e = 0; e < EPT; e++) {
        x[e] = raw_f16 ? tkv_bf16_round(__half2float(__ushort_as_half(h[e])))
                       : __bfloat162float(__ushort_as_bfloat16(h[e]));
    }
}

__device__ __forceinline__ void tkv_pre_store(
    __nv_bfloat16* dst, int lane, const float (&x)[EPT]
) {
    __nv_bfloat16 b[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; e++) b[e] = __float2bfloat16_rn(x[e]);
    __nv_bfloat16* p = dst + lane * EPT;
    if constexpr (EPT == 8) {
        uint4 v;
        memcpy(&v, b, sizeof(v));
        *reinterpret_cast<uint4*>(p) = v;
    } else if constexpr (EPT == 4) {
        uint2 v;
        memcpy(&v, b, sizeof(v));
        *reinterpret_cast<uint2*>(p) = v;
    } else {
        #pragma unroll
        for (int e = 0; e < EPT; e++) p[e] = b[e];
    }
}

__device__ __forceinline__ void tkv_pre_load_bf16_or_f32(
    const void* base, int is_f32, int lane, float (&dst)[EPT]
) {
    if (is_f32) {
        const float* p = reinterpret_cast<const float*>(base) + lane * EPT;
        if constexpr (EPT == 8) {
            if ((reinterpret_cast<uintptr_t>(p) & 15u) == 0u) {
                const float4 v0 = reinterpret_cast<const float4*>(p)[0];
                const float4 v1 = reinterpret_cast<const float4*>(p)[1];
                dst[0] = v0.x; dst[1] = v0.y; dst[2] = v0.z; dst[3] = v0.w;
                dst[4] = v1.x; dst[5] = v1.y; dst[6] = v1.z; dst[7] = v1.w;
                return;
            }
        } else if constexpr (EPT == 4) {
            if ((reinterpret_cast<uintptr_t>(p) & 15u) == 0u) {
                const float4 v0 = reinterpret_cast<const float4*>(p)[0];
                dst[0] = v0.x; dst[1] = v0.y; dst[2] = v0.z; dst[3] = v0.w;
                return;
            }
        }
        #pragma unroll
        for (int e = 0; e < EPT; e++) dst[e] = p[e];
    } else {
        const unsigned short* u = reinterpret_cast<const unsigned short*>(base) + lane * EPT;
        unsigned short h[EPT];
        if constexpr (EPT == 8) {
            if ((reinterpret_cast<uintptr_t>(u) & 15u) == 0u) {
                uint4 v = *reinterpret_cast<const uint4*>(u);
                memcpy(h, &v, sizeof(h));
            } else {
                #pragma unroll
                for (int e = 0; e < EPT; e++) h[e] = u[e];
            }
        } else if constexpr (EPT == 4) {
            if ((reinterpret_cast<uintptr_t>(u) & 7u) == 0u) {
                uint2 v = *reinterpret_cast<const uint2*>(u);
                memcpy(h, &v, sizeof(h));
            } else {
                #pragma unroll
                for (int e = 0; e < EPT; e++) h[e] = u[e];
            }
        } else {
            #pragma unroll
            for (int e = 0; e < EPT; e++) h[e] = u[e];
        }
        #pragma unroll
        for (int e = 0; e < EPT; e++) dst[e] = __bfloat162float(__ushort_as_bfloat16(h[e]));
    }
}

__device__ __forceinline__ void tkv_pre_transform(
    const TkvPreArgs& a, const void* norm_w, int n, int lane, float (&x)[EPT]
) {
    if (norm_w != nullptr) {
        float wv[EPT];
        tkv_pre_load_bf16_or_f32(norm_w, a.norm_w_f32, lane, wv);
        float ss = 0.0f;
        #pragma unroll
        for (int e = 0; e < EPT; e++) ss += x[e] * x[e];
        #pragma unroll
        for (int off = 16; off > 0; off >>= 1) ss += __shfl_xor_sync(0xffffffff, ss, off);
        const float r = rsqrtf(ss * (1.0f / HEAD_DIM) + a.eps);
        #pragma unroll
        for (int e = 0; e < EPT; e++) {
            x[e] = (a.norm_mode == 1) ? tkv_bf16_round(tkv_bf16_round(x[e] * r) * wv[e])
                                      : tkv_bf16_round(x[e] * r * wv[e]);
        }
    }
    if (a.rot_dim > 0) {
        const long long pos = a.pos_i32
            ? (long long) reinterpret_cast<const int*>(a.positions)[n]
            : reinterpret_cast<const long long*>(a.positions)[n];
        const int half = a.rot_dim >> 1;
        const int step = half / EPT;
        const bool lo = lane * EPT < half;
        int src = lo ? lane + step : lane - step;
        src = src < 0 ? 0 : (src > 31 ? 31 : src);
        float px[EPT];
        #pragma unroll
        for (int e = 0; e < EPT; e++) px[e] = __shfl_sync(0xffffffff, x[e], src);
        const long long row = pos * a.cs_stride;
        if (lane * EPT + EPT <= a.rot_dim) {
            float cv[EPT], sv[EPT];
            const void* cbase = a.cs_f32
                ? static_cast<const void*>(reinterpret_cast<const float*>(a.cos_t) + row)
                : static_cast<const void*>(reinterpret_cast<const __nv_bfloat16*>(a.cos_t) + row);
            const void* sbase = a.cs_f32
                ? static_cast<const void*>(reinterpret_cast<const float*>(a.sin_t) + row)
                : static_cast<const void*>(reinterpret_cast<const __nv_bfloat16*>(a.sin_t) + row);
            tkv_pre_load_bf16_or_f32(cbase, a.cs_f32, lane, cv);
            tkv_pre_load_bf16_or_f32(sbase, a.cs_f32, lane, sv);
            #pragma unroll
            for (int e = 0; e < EPT; e++) {
                x[e] = tkv_bf16_round(x[e] * cv[e] + (lo ? -px[e] : px[e]) * sv[e]);
            }
        } else {
            #pragma unroll
            for (int e = 0; e < EPT; e++) {
                const int d = lane * EPT + e;
                if (d < a.rot_dim) {
                    float c, sn;
                    if (a.cs_f32) {
                        c = reinterpret_cast<const float*>(a.cos_t)[row + d];
                        sn = reinterpret_cast<const float*>(a.sin_t)[row + d];
                    } else {
                        c = __bfloat162float(reinterpret_cast<const __nv_bfloat16*>(a.cos_t)[row + d]);
                        sn = __bfloat162float(reinterpret_cast<const __nv_bfloat16*>(a.sin_t)[row + d]);
                    }
                    x[e] = tkv_bf16_round(x[e] * c + (lo ? -px[e] : px[e]) * sn);
                }
            }
        }
    }
}

// Query head hq of token n from its loaded raw row: transformed, rotated when
// q_rot_scale asks, and written to q_out.
__device__ __forceinline__ void tkv_pre_q_finish(const TkvPreArgs& a, int n, int hq, int lane,
                                                 float (&x)[EPT]) {
    tkv_pre_transform(a, a.q_norm_w, n, lane, x);
    if (a.q_rot_scale != nullptr) {
        #pragma unroll
        for (int e = 0; e < EPT; e++) {
            const int d = lane * EPT + e;
            x[e] = d < D_STORE ? x[e] * a.q_rot_scale[d] : 0.0f;
        }
        tkv_wht_normalized(x, lane);
    }
    tkv_pre_store(a.q_out + ((long long) n * a.num_q_heads + hq) * HEAD_DIM, lane, x);
}

__device__ __forceinline__ void tkv_pre_q_head(const TkvPreArgs& a, int n, int hq, int lane) {
    float x[EPT];
    tkv_pre_load(reinterpret_cast<const unsigned short*>(a.q_raw)
                     + n * a.q_tok_stride + hq * a.q_head_stride,
                 a.raw_f16, lane, x);
    tkv_pre_q_finish(a, n, hq, lane, x);
}

// Main kernel: WARPS_PER_BLOCK warps per block, each warp owns one (token, head).
// blockDim = (32, WARPS_PER_BLOCK), grid = ceil_div(N * NUM_KV_HEADS, WARPS_PER_BLOCK).
//
// When WARPS_PER_BLOCK > 1 the per-codec scalar tables (boundaries,
// centroids, scale_inv) are staged in shared memory and loaded
// cooperatively across all warps in the block. Sharing across 2-4 warps
// amortises gmem traffic and lets long-scoreboard stalls on the
// per-element compress path overlap with more in-flight warps.
template <int PS>
__global__ void fused_compress_store_kernel(
    const __nv_bfloat16* __restrict__ key,
    const __nv_bfloat16* __restrict__ value,
    uint8_t* __restrict__ kv_cache,
    const int64_t* __restrict__ slot_mapping,
    const float* __restrict__ k_boundaries,
    const float* __restrict__ v_boundaries,
    const float* __restrict__ k_centroids,  // used only when K_NORM_CORRECT=1
    const float* __restrict__ v_centroids,  // reserved for V norm-correction; currently unused
    const float* __restrict__ k_scale_inv,  // (D_STORE,) per-channel 1/s_k
    const float* __restrict__ v_scale_inv,  // (D_STORE,) per-channel 1/s_v
    // Optional (nullptr => off) rotated-chunk side outputs, (N, H, D)
    // bf16, same layout as key/value — fresh-diagonal prefill consumes
    // these as the codec-basis fresh K/V without a separate rotation.
    __nv_bfloat16* __restrict__ k_rot_out,
    __nv_bfloat16* __restrict__ v_rot_out,
    int N,
    int slot_stride,  // bytes per cache slot — may be > TOTAL_BYTES when the
                     // cache is padded for a larger head_dim (Gemma4 dual).
    int page_size,    // tokens per cache page (page-tail slots, or row slots with page_stride)
    int64_t page_stride,  // bytes between pages; 0: row slots on abutting pages
    // Group-2 VQ codebooks, flat (4**BW * 2,) fp32 each at that side's width.
    // nullptr / unread unless that side's VQ_MODE_* is set.
    const float* __restrict__ vq_k_centroids,
    const float* __restrict__ vq_v_centroids,
    // Optional s8 ring (nullptr => off): ring_q (2, rows, H, D) s8 K then V,
    // ring_s (2, rows, H) fp32, ring_dst (N,) int64 row per token (< 0: none).
    int8_t* __restrict__ ring_q,
    float* __restrict__ ring_s,
    const int64_t* __restrict__ ring_dst,
    int64_t ring_rows,
    const TkvPreArgs pre,
    // 1: a warp owns one side of a (token, head), K warps then V warps per
    // token, so a step's few rows run as twice the warps, each with half
    // the serial work. Works with and without `pre`.
    int split_sides
) {
    int lane = threadIdx.x;  // 0-31
    const bool pre_on = pre.k_raw != nullptr;
    // -1: this warp compresses both sides; 0: K only; 1: V only.
    int side = -1;
    float pk[EPT];
    float pv[EPT];

#if WARPS_PER_BLOCK > 1
    int warp_in_block = threadIdx.y;  // 0..WARPS_PER_BLOCK-1
    int global_warp_id = blockIdx.x * WARPS_PER_BLOCK + warp_in_block;

    // Block-shared codec tables. Loaded cooperatively by ALL warps once per
    // block, then __syncthreads() before any warp consumes them.
    __shared__ float s_k_bounds[K_NUM_BOUNDARIES_C];
    __shared__ float s_v_bounds[V_NUM_BOUNDARIES_C];
    __shared__ float s_k_scale_inv[D_PAD];
    __shared__ float s_v_scale_inv[D_PAD];
#if K_NORM_CORRECT
    __shared__ float s_k_centroids[K_NUM_CENTROIDS];
#endif

    int tid = warp_in_block * 32 + lane;  // flat thread index in block
    int nthreads = WARPS_PER_BLOCK * 32;

    // Stride-loop loads — fewer instructions than per-warp redundant loads,
    // and one gmem fetch per element regardless of WARPS_PER_BLOCK.
    #pragma unroll
    for (int i = tid; i < D_PAD; i += nthreads) {
        s_k_scale_inv[i] = i < D_STORE ? k_scale_inv[i] : 1.0f;
        s_v_scale_inv[i] = i < D_STORE ? v_scale_inv[i] : 1.0f;
    }
    // Stride-loops cover K_NUM_BOUNDARIES > nthreads (BW=8 has 255 bounds,
    // nthreads ≤ 128); a one-thread-per-element load would leave every
    // boundary past nthreads uninitialized in SMEM. Same for centroids (256).
    #pragma unroll
    for (int i = tid; i < K_NUM_BOUNDARIES_C; i += nthreads) s_k_bounds[i] = k_boundaries[i];
    #pragma unroll
    for (int i = tid; i < V_NUM_BOUNDARIES_C; i += nthreads) s_v_bounds[i] = v_boundaries[i];
#if K_NORM_CORRECT
    #pragma unroll
    for (int i = tid; i < K_NUM_CENTROIDS; i += nthreads) s_k_centroids[i] = k_centroids[i];
#endif

    __syncthreads();

    int n = global_warp_id / NUM_KV_HEADS;
    int h = global_warp_id % NUM_KV_HEADS;
    if (split_sides) {
        n = global_warp_id / (2 * NUM_KV_HEADS);
        side = (global_warp_id / NUM_KV_HEADS) & 1;
    }
    tkv_pdl_wait();
    if (pre_on) {
        const int kv_slots = split_sides ? (2 * NUM_KV_HEADS) : NUM_KV_HEADS;
        const int hs = kv_slots + pre.num_q_heads;
        n = global_warp_id / hs;
        const int slot_in_tok = global_warp_id % hs;
        if (n >= pre.rows) return;
        if (slot_in_tok >= kv_slots) {
            tkv_pre_q_head(pre, n, slot_in_tok - kv_slots, lane);
            return;
        }
        if (split_sides) {
            side = slot_in_tok >= NUM_KV_HEADS ? 1 : 0;
            h = slot_in_tok - side * NUM_KV_HEADS;
        } else {
            side = -1;
            h = slot_in_tok;
        }
        const long long o = ((long long) n * NUM_KV_HEADS + h) * HEAD_DIM;
        if (side != 1) {
            tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.k_raw)
                             + n * pre.k_tok_stride + h * HEAD_DIM,
                         pre.raw_f16, lane, pk);
            tkv_pre_transform(pre, pre.k_norm_w, n, lane, pk);
            tkv_pre_store(pre.k_out + o, lane, pk);
        }
        if (side != 0) {
            tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.v_raw)
                             + n * pre.v_tok_stride + h * HEAD_DIM,
                         pre.raw_f16, lane, pv);
            if (pre.v_out != nullptr) tkv_pre_store(pre.v_out + o, lane, pv);
        }
    }

    if (n >= N) return;
    const int64_t slot = slot_mapping[n];

    int kv_offset = n * NUM_KV_HEADS * HEAD_DIM + h * HEAD_DIM;

    const float* k_bounds_p = s_k_bounds;
    const float* v_bounds_p = s_v_bounds;
    const float* k_scale_inv_p = s_k_scale_inv;
    const float* v_scale_inv_p = s_v_scale_inv;
#if K_NORM_CORRECT
    const float* k_centroids_p = s_k_centroids;
#else
    const float* k_centroids_p = k_centroids;  // unread when NC=off
#endif
    const float* v_centroids_p = v_centroids;  // unused (V NC off)
#else  // single-warp path
    int global_warp_id = blockIdx.x;
    int n = global_warp_id / NUM_KV_HEADS;
    int h = global_warp_id % NUM_KV_HEADS;
    bool is_q_warp = false;
    int q_head = 0;
    if (pre_on) {
        const int kv_slots = split_sides ? (2 * NUM_KV_HEADS) : NUM_KV_HEADS;
        const int hs = kv_slots + pre.num_q_heads;
        n = global_warp_id / hs;
        const int slot_in_tok = global_warp_id % hs;
        if (n >= pre.rows) return;
        if (slot_in_tok >= kv_slots) {
            is_q_warp = true;
            q_head = slot_in_tok - kv_slots;
        } else if (split_sides) {
            side = slot_in_tok >= NUM_KV_HEADS ? 1 : 0;
            h = slot_in_tok - side * NUM_KV_HEADS;
        } else {
            side = -1;
            h = slot_in_tok;
        }
    } else if (split_sides) {
        n = global_warp_id / (2 * NUM_KV_HEADS);
        side = (global_warp_id / NUM_KV_HEADS) & 1;
    }

    const float* k_bounds_p = k_boundaries;
    const float* v_bounds_p = v_boundaries;
    const float* k_scale_inv_p = k_scale_inv;
    const float* v_scale_inv_p = v_scale_inv;
    const float* k_centroids_p = k_centroids;
    const float* v_centroids_p = v_centroids;

    // Pre-PDL staging: load input-independent metadata, per-channel scales,
    // and VQ2 codebooks into registers/SMEM BEFORE tkv_pdl_wait() so they
    // overlap completely with the preceding qkv_proj GEMV!
    int64_t slot = -1;
    int64_t rrow = -1;
    float sk[EPT], sv[EPT];
#if (VQ_MODE_K || VQ_MODE_V)
    constexpr int kVqEffK = VQ_MODE_K ? VQ_NCENT_K : 0;
    constexpr int kVqEffV = VQ_MODE_V ? VQ_NCENT_V : 0;
    constexpr int kVqSmemN = (kVqEffK > kVqEffV) ? kVqEffK : kVqEffV;
    __shared__ float4 s_vq_shared[kVqSmemN];
    const float4* s_vq_k = VQ_MODE_K ? s_vq_shared : nullptr;
    const float4* s_vq_v = VQ_MODE_V ? s_vq_shared : nullptr;
#else
    const float4* s_vq_k = nullptr;
    const float4* s_vq_v = nullptr;
#endif
    if (!is_q_warp && n < N) {
        slot = slot_mapping[n];
        rrow = (ring_q != nullptr) ? ring_dst[n] : (int64_t)-1;
        if (side != 1) tkv_load_scale(k_scale_inv_p, lane, sk);
        if (side != 0) tkv_load_scale(v_scale_inv_p, lane, sv);
#if (VQ_MODE_K || VQ_MODE_V)
        if constexpr (VQ_MODE_K != 0) {
            if (side != 1) {
                const float2* vq_k2 = reinterpret_cast<const float2*>(vq_k_centroids);
                #pragma unroll
                for (int i = lane; i < VQ_NCENT_K; i += 32) {
                    float2 c = __ldg(vq_k2 + i);
                    s_vq_shared[i] = make_float4(c.x, c.y, c.x * c.x + c.y * c.y, 0.0f);
                }
            }
        }
        if constexpr (VQ_MODE_V != 0) {
            if (side == 1) {
                const float2* vq_v2 = reinterpret_cast<const float2*>(vq_v_centroids);
                #pragma unroll
                for (int i = lane; i < VQ_NCENT_V; i += 32) {
                    float2 c = __ldg(vq_v2 + i);
                    s_vq_shared[i] = make_float4(c.x, c.y, c.x * c.x + c.y * c.y, 0.0f);
                }
            }
        }
        __syncwarp();
#endif
    }

    tkv_pdl_wait();
    if (is_q_warp) {
        tkv_pre_q_head(pre, n, q_head, lane);
        return;
    }
    if (pre_on) {
        const long long o = ((long long) n * NUM_KV_HEADS + h) * HEAD_DIM;
        if (side != 1) {
            tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.k_raw)
                             + n * pre.k_tok_stride + h * HEAD_DIM,
                         pre.raw_f16, lane, pk);
            tkv_pre_transform(pre, pre.k_norm_w, n, lane, pk);
            tkv_pre_store(pre.k_out + o, lane, pk);
        }
        if (side != 0) {
            tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.v_raw)
                             + n * pre.v_tok_stride + h * HEAD_DIM,
                         pre.raw_f16, lane, pv);
            if (pre.v_out != nullptr) tkv_pre_store(pre.v_out + o, lane, pv);
        }
    }

    if (n >= N) return;

    int kv_offset = n * NUM_KV_HEADS * HEAD_DIM + h * HEAD_DIM;
#endif

    // Every read the compress below depends on is issued here, before the
    // first wait on any of them: the slot (and the early-out it gates), the
    // ring row, the K/V rows, the per-channel scales and the codebook each
    // cost a memory round trip, and at a decode step's handful of warps those
    // round trips taken one after another were the kernel's duration.
#if WARPS_PER_BLOCK > 1
    const int64_t rrow = (ring_q != nullptr) ? ring_dst[n] : (int64_t)-1;
    float xk[EPT], xv[EPT], sk[EPT], sv[EPT];
    if (!pre_on) {
        if (side != 1) tkv_load_row(key + kv_offset, lane, xk);
        if (side != 0) tkv_load_row(value + kv_offset, lane, xv);
    }
    if (side != 1) tkv_load_scale(k_scale_inv_p, lane, sk);
    if (side != 0) tkv_load_scale(v_scale_inv_p, lane, sv);

#if (VQ_MODE_K || VQ_MODE_V)
    // Codebook staged as (cx, cy, |c|^2) so the search is 2 FFMA per
    // candidate and the norm-correction ssq needs no second read.
    // Size inactive sides to 1 (never 4**BW) so mixed scalar+VQ2 configs
    // (e.g. k6_v4_vqv1 with VQ_MODE_K=0, VQ_NCENT_K=4096) do not overflow
    // static SMEM.
    __shared__ float4 s_vq_k_buf[VQ_MODE_K ? VQ_NCENT_K : 1];
    __shared__ float4 s_vq_v_buf[VQ_MODE_V ? VQ_NCENT_V : 1];
    const float4* s_vq_k = VQ_MODE_K ? s_vq_k_buf : nullptr;
    const float4* s_vq_v = VQ_MODE_V ? s_vq_v_buf : nullptr;
    if constexpr (VQ_MODE_K != 0) {
        const float2* vq_k2 = reinterpret_cast<const float2*>(vq_k_centroids);
        #pragma unroll
        for (int i = lane; i < VQ_NCENT_K; i += 32) {
            float2 c = __ldg(vq_k2 + i);
            s_vq_k_buf[i] = make_float4(c.x, c.y, c.x * c.x + c.y * c.y, 0.0f);
        }
    }
    if constexpr (VQ_MODE_V != 0) {
        const float2* vq_v2 = reinterpret_cast<const float2*>(vq_v_centroids);
        #pragma unroll
        for (int i = lane; i < VQ_NCENT_V; i += 32) {
            float2 c = __ldg(vq_v2 + i);
            s_vq_v_buf[i] = make_float4(c.x, c.y, c.x * c.x + c.y * c.y, 0.0f);
        }
    }
    __syncwarp();
#else
    const float4* s_vq_k = nullptr; const float4* s_vq_v = nullptr;
#endif
#else
    float xk[EPT], xv[EPT];
    if (!pre_on) {
        if (side != 1) tkv_load_row(key + kv_offset, lane, xk);
        if (side != 0) tkv_load_row(value + kv_offset, lane, xv);
    }
#endif

    if (slot < 0) return;
    uint8_t* row;
    uint8_t* nrow;
    tkv_slot_rows<PS>(kv_cache, slot, slot_stride, page_size, page_stride, row, nrow);

    int8_t* rk_q = nullptr;
    float* rk_s = nullptr;
    int8_t* rv_q = nullptr;
    float* rv_s = nullptr;
    if (ring_q != nullptr) {
        if (rrow >= 0) {
            const int64_t ri = rrow * NUM_KV_HEADS + h;
            rk_q = ring_q + ri * HEAD_DIM;
            rv_q = ring_q + (ring_rows * NUM_KV_HEADS + ri) * HEAD_DIM;
            rk_s = ring_s + ri;
            rv_s = ring_s + ring_rows * NUM_KV_HEADS + ri;
        }
    }

    if (side != 1) {
        __nv_bfloat16 k_norm;
        if (pre_on)
            warp_compress_regs_sc<K_BIT_WIDTH, K_PACKED_DIM, K_EPB, K_NUM_BOUNDARIES,
                                  (K_NORM_CORRECT != 0), (VQ_MODE_K != 0)>(
                pk, k_bounds_p, k_centroids_p, sk,
                row + h * K_PACKED_DIM,
                &k_norm, lane,
                (k_rot_out != nullptr) ? (k_rot_out + kv_offset) : nullptr,
                vq_k_centroids, s_vq_k, rk_q, rk_s);
        else
            warp_compress_regs_sc<K_BIT_WIDTH, K_PACKED_DIM, K_EPB, K_NUM_BOUNDARIES,
                                  (K_NORM_CORRECT != 0), (VQ_MODE_K != 0)>(
                xk, k_bounds_p, k_centroids_p, sk,
                row + h * K_PACKED_DIM,
                &k_norm, lane,
                (k_rot_out != nullptr) ? (k_rot_out + kv_offset) : nullptr,
                vq_k_centroids, s_vq_k, rk_q, rk_s);

        if (lane == 0) {
            int k_norm_offset = K_NORM_OFF + h * NORM_BYTES;
            *reinterpret_cast<__nv_bfloat16*>(nrow + k_norm_offset) = k_norm;
        }
    }
    if (side == 0) {
        tkv_pdl_launch_dependents();
        return;
    }

    // Compress V at the layout's V_packed / V_norm offsets.
#if (WARPS_PER_BLOCK == 1) && VQ_MODE_V
    // In the unsplit single-warp path (side == -1), K and V share s_vq_shared
    // to keep SMEM at 4 KiB instead of 8 KiB; stage V's codebook now.
    if (side == -1) {
        const float2* vq_v2 = reinterpret_cast<const float2*>(vq_v_centroids);
        #pragma unroll
        for (int i = lane; i < VQ_NCENT_V; i += 32) {
            float2 c = __ldg(vq_v2 + i);
            s_vq_shared[i] = make_float4(c.x, c.y, c.x * c.x + c.y * c.y, 0.0f);
        }
        __syncwarp();
    }
#endif
    int v_packed_offset = V_PACKED_OFF + h * V_PACKED_DIM;
    int v_meta_base = V_NORM_OFF;

    __nv_bfloat16 v_norm;
    if (pre_on)
        warp_compress_regs_sc<V_BIT_WIDTH, V_PACKED_DIM, V_EPB, V_NUM_BOUNDARIES,
                              false, (VQ_MODE_V != 0)>(
            pv, v_bounds_p, v_centroids_p, sv,
            row + v_packed_offset,
            &v_norm, lane,
            (v_rot_out != nullptr) ? (v_rot_out + kv_offset) : nullptr,
            vq_v_centroids, s_vq_v, rv_q, rv_s);
    else
        warp_compress_regs_sc<V_BIT_WIDTH, V_PACKED_DIM, V_EPB, V_NUM_BOUNDARIES,
                              false, (VQ_MODE_V != 0)>(
            xv, v_bounds_p, v_centroids_p, sv,
            row + v_packed_offset,
            &v_norm, lane,
            (v_rot_out != nullptr) ? (v_rot_out + kv_offset) : nullptr,
            vq_v_centroids, s_vq_v, rv_q, rv_s);
    if (lane == 0) {
        int v_norm_offset = v_meta_base + h * NORM_BYTES;
        *reinterpret_cast<__nv_bfloat16*>(nrow + v_norm_offset) = v_norm;
    }
    tkv_pdl_launch_dependents();
}

#include "_oscar_rotate.cuh"

// ────────────────────────────────────────────────────────────────────
// Rotate-then-compress in ONE launch (decode rows, both sides rotated).
//
// The K/V pre-transform and the compress-store are each a decode layer's
// launch whose own work is a fraction of what the launch costs. Here the
// rotation keeps its own grid -- a CTA per (column tile, head, row tile),
// the Q rotation riding along as before -- and the compress of a (side,
// head, row tile) is done by whichever of that tile's column CTAs finishes
// last: each CTA publishes its slab of the rotated rows (fence, then a count
// per tile), and the one that completes the count compresses the tile's
// rows, a warp per row, from the rows just written. So no CTA runs the
// rotation serially and no row waits on a second launch. The rotated rows
// and the stored bytes are those of oscar_pretransform_kv followed by
// fused_compress_store (same rotation, same compress arithmetic).
//
// With the pre-transform prologue (``pre.k_raw != nullptr``) a rotation CTA
// stages its rows from the raw projection outputs through the prologue's
// own per-row transform (tkv_pre_load / tkv_pre_transform), and the
// column-tile-0 CTA of each row writes the prologue's rows (Q, K, V) as
// fused_compress_store's prologue launch does. The rows rotated are the
// rows that launch writes, so nothing moves but the launch.
struct TkvRcArgs {
    uint8_t* kv_cache;
    const int64_t* slot_mapping;
    const float* k_bounds;
    const float* v_bounds;
    const float* k_cents;
    const float* v_cents;
    const float* k_scale_inv;
    const float* v_scale_inv;
    const float* vq_k;
    const float* vq_v;
    int8_t* ring_q;
    float* ring_s;
    const int64_t* ring_dst;
    int64_t ring_rows;
    int slot_stride;
    int page_size;
    int64_t page_stride;
    int n_rows;
    // (2, H, row tiles) arrival counts; zero between launches (the finishing
    // CTA resets its own, so a CUDA graph replays from zero).
    int* counters;
    // k_raw == nullptr => the rows are read from the problems' x.
    TkvPreArgs pre;
};

static constexpr int TKV_RC_VQ_K = VQ_MODE_K ? VQ_NCENT_K : 0;
static constexpr int TKV_RC_VQ_V = VQ_MODE_V ? VQ_NCENT_V : 0;
static constexpr int TKV_RC_VQ = TKV_RC_VQ_K > TKV_RC_VQ_V ? TKV_RC_VQ_K : TKV_RC_VQ_V;
// The one-launch form stages a side's vq2 codebook in SMEM; it serves widths
// whose codebook fits (the host refuses the rest).
static constexpr int TKV_RC_VQ_SM = (TKV_RC_VQ > 0 && TKV_RC_VQ <= 256) ? TKV_RC_VQ : 1;

// Codebook staging for the side this CTA rotates, sharing the rotation's
// barrier (every CTA of a K/V head stages it: whichever finishes last needs it).
struct TkvRcStage {
    float4* s_vq;
    const float* vq_k;
    const float* vq_v;
    const TkvPreArgs& pre;
    // K is problem 0, V 1 and the query 2; a query problem's row o is query
    // head h * row_mult + o % row_mult of token o / row_mult.
    template <class Put>
    __device__ __forceinline__ bool row(const TqOscarProblem& pr, int pi, int o, int h, int lane,
                                        const Put& put) const
    {
        if (pre.k_raw == nullptr) return false;
        const bool write = blockIdx.x == 0;
        float x[EPT];
        if (pi == 2) {
            const int n = o / pr.row_mult;
            const int hq = h * pr.row_mult + (o - n * pr.row_mult);
            tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.q_raw)
                             + n * pre.q_tok_stride + hq * pre.q_head_stride,
                         pre.raw_f16, lane, x);
            tkv_pre_transform(pre, pre.q_norm_w, n, lane, x);
            if (write) {
                tkv_pre_store(pre.q_out + ((long long)n * pre.num_q_heads + hq) * HEAD_DIM, lane, x);
            }
        } else {
            const long long out = ((long long)o * NUM_KV_HEADS + h) * HEAD_DIM;
            if (pi == 0) {
                tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.k_raw)
                                 + o * pre.k_tok_stride + h * HEAD_DIM,
                             pre.raw_f16, lane, x);
                tkv_pre_transform(pre, pre.k_norm_w, o, lane, x);
                if (write) tkv_pre_store(pre.k_out + out, lane, x);
            } else {
                tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.v_raw)
                                 + o * pre.v_tok_stride + h * HEAD_DIM,
                             pre.raw_f16, lane, x);
                if (write && pre.v_out != nullptr) tkv_pre_store(pre.v_out + out, lane, x);
            }
        }
        #pragma unroll
        for (int e = 0; e < EPT; e++) put(lane * EPT + e, x[e]);
        return true;
    }
    __device__ __forceinline__ void operator()(int pi, int tid) const {
        if (TKV_RC_VQ_SM == 1) return;
        const float* src = pi == 0 ? (VQ_MODE_K ? vq_k : nullptr)
                         : (pi == 1 ? (VQ_MODE_V ? vq_v : nullptr) : nullptr);
        const int n = pi == 0 ? TKV_RC_VQ_K : TKV_RC_VQ_V;
        if (src == nullptr) return;
        for (int i = tid; i < n; i += 256) {
            float cx = src[2 * i], cy = src[2 * i + 1];
            s_vq[i] = make_float4(cx, cy, cx * cx + cy * cy, 0.0f);
        }
    }
};

template <int SIDE>
__device__ __forceinline__ void tkv_rc_compress_row(
    const TkvRcArgs& a, const TqOscarProblem& pr, int o, int h, int lane, const float4* s_vq)
{
    const int64_t slot = a.slot_mapping[o];
    const int64_t rrow = (a.ring_q != nullptr) ? a.ring_dst[o] : (int64_t)-1;
    // The rotated row: other CTAs of this launch wrote it, so read it at L2.
    const unsigned short* x =
        reinterpret_cast<const unsigned short*>(pr.y + pr.y_addr.at(o, h));
    float y[EPT], sc[EPT];
    if constexpr (HEAD_DIM % EPT == 0 && HEAD_DIM == 32 * EPT && EPT == 4) {
        if ((reinterpret_cast<uintptr_t>(x) & 7u) == 0u) {
            const uint2 v = __ldcg(reinterpret_cast<const uint2*>(x) + lane);
            y[0] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.x & 0xffffu)));
            y[1] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.x >> 16)));
            y[2] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.y & 0xffffu)));
            y[3] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.y >> 16)));
        } else {
            #pragma unroll
            for (int e = 0; e < EPT; e++)
                y[e] = __bfloat162float(__ushort_as_bfloat16(__ldcg(x + lane * EPT + e)));
        }
    } else if constexpr (HEAD_DIM % EPT == 0 && HEAD_DIM == 32 * EPT && EPT == 8) {
        if ((reinterpret_cast<uintptr_t>(x) & 15u) == 0u) {
            const uint4 v = __ldcg(reinterpret_cast<const uint4*>(x) + lane);
            y[0] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.x & 0xffffu)));
            y[1] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.x >> 16)));
            y[2] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.y & 0xffffu)));
            y[3] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.y >> 16)));
            y[4] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.z & 0xffffu)));
            y[5] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.z >> 16)));
            y[6] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.w & 0xffffu)));
            y[7] = __bfloat162float(__ushort_as_bfloat16((unsigned short)(v.w >> 16)));
        } else {
            #pragma unroll
            for (int e = 0; e < EPT; e++)
                y[e] = __bfloat162float(__ushort_as_bfloat16(__ldcg(x + lane * EPT + e)));
        }
    } else {
        #pragma unroll
        for (int e = 0; e < EPT; e++) {
            int d = lane * EPT + e;
            y[e] = (d < HEAD_DIM) ? __bfloat162float(__ushort_as_bfloat16(__ldcg(x + d))) : 0.0f;
        }
    }
    tkv_load_scale(SIDE == 0 ? a.k_scale_inv : a.v_scale_inv, lane, sc);
    if (slot < 0) return;
    uint8_t* row;
    uint8_t* nrow;
    tkv_slot_rows(a.kv_cache, slot, a.slot_stride, a.page_size, a.page_stride, row, nrow);
    int8_t* rq = nullptr;
    float* rs = nullptr;
    if (a.ring_q != nullptr && rrow >= 0) {
        const int64_t ri = rrow * NUM_KV_HEADS + h;
        rq = SIDE == 0 ? a.ring_q + ri * HEAD_DIM
                       : a.ring_q + (a.ring_rows * NUM_KV_HEADS + ri) * HEAD_DIM;
        rs = SIDE == 0 ? a.ring_s + ri : a.ring_s + a.ring_rows * NUM_KV_HEADS + ri;
    }
    __nv_bfloat16 nrm;
    if constexpr (SIDE == 0) {
        warp_compress_regs_sc<K_BIT_WIDTH, K_PACKED_DIM, K_EPB, K_NUM_BOUNDARIES,
                              (K_NORM_CORRECT != 0), (VQ_MODE_K != 0)>(
            y, a.k_bounds, a.k_cents, sc, row + h * K_PACKED_DIM, &nrm, lane,
            nullptr, a.vq_k, s_vq, rq, rs);
        if (lane == 0)
            *reinterpret_cast<__nv_bfloat16*>(nrow + K_NORM_OFF + h * NORM_BYTES) = nrm;
    } else {
        warp_compress_regs_sc<V_BIT_WIDTH, V_PACKED_DIM, V_EPB, V_NUM_BOUNDARIES,
                              false, (VQ_MODE_V != 0)>(
            y, a.v_bounds, a.v_cents, sc, row + V_PACKED_OFF + h * V_PACKED_DIM, &nrm, lane,
            nullptr, a.vq_v, s_vq, rq, rs);
        if (lane == 0)
            *reinterpret_cast<__nv_bfloat16*>(nrow + V_NORM_OFF + h * NORM_BYTES) = nrm;
    }
}

template <int D, bool WIDE>
__global__ void __launch_bounds__(256)
tkv_rotate_compress_kernel(const TqOscarProblems ps, const int n_outer, const TkvRcArgs a)
{
    __shared__ float4 s_vq[TKV_RC_VQ_SM];
    __shared__ int s_last;
    const TkvRcStage stage{s_vq, a.vq_k, a.vq_v, a.pre};
    tkv_pdl_wait();
    if constexpr (WIDE) {
        tq_oscar_rotate_rows_wide_body<D>(ps, n_outer, stage);
    } else {
        tq_oscar_rotate_rows_body<D>(ps, n_outer, stage);
    }
    // K is problem 0 and V problem 1 here (both sides rotate); the query, if
    // it rides the launch, is problem 2 and has nothing to compress.
    const int heads_kv = ps.p[0].num_heads;
    int h = blockIdx.y;
    if (h >= 2 * heads_kv) return;
    const int pi = h >= heads_kv ? 1 : 0;
    h -= pi * heads_kv;

    // The grid's row tiles cover the query's rows too (a KV head's query
    // heads are rows of one problem); a K/V tile past the K/V rows has
    // nothing to count or compress.
    constexpr int ROWS = WIDE ? TqOscarWideTile<D <= 256 ? D : 256>::TILE_R : TQ_OSCAR_ROWS;
    if ((int)blockIdx.z * ROWS >= a.n_rows) return;
    const int kv_tiles = (a.n_rows + ROWS - 1) / ROWS;

    __threadfence();
    __syncthreads();
    int* cnt = a.counters + ((pi * heads_kv + h) * kv_tiles + (int)blockIdx.z);
    if (threadIdx.x == 0 && threadIdx.y == 0) {
        const int done = atomicAdd(cnt, 1);
        s_last = done == (int)gridDim.x - 1;
        if (s_last) *cnt = 0;
    }
    __syncthreads();
    if (!s_last) return;
    __threadfence();

    const TqOscarProblem& pr = pi == 0 ? ps.p[0] : ps.p[1];
    const int o_end = min(((int)blockIdx.z + 1) * ROWS, a.n_rows);
    for (int o = (int)blockIdx.z * ROWS + (int)threadIdx.y; o < o_end; o += (int)blockDim.y) {
        if (pi == 0) tkv_rc_compress_row<0>(a, pr, o, h, threadIdx.x, s_vq);
        else tkv_rc_compress_row<1>(a, pr, o, h, threadIdx.x, s_vq);
    }
    tkv_pdl_launch_dependents();
}

#include "_oscar_prefill_compress.cuh"

#include "_cuda_compress_store_kernels.cuh"

#ifndef TQ_DEVICE_ONLY
// ---------------------------------------------------------------------------
// Host entries: the shared launch pipeline over this build's own constants and
// the host stubs of its kernels.
// ---------------------------------------------------------------------------
#include "_cuda_compress_store_host.h"

static const cs_host::Variant& cs_in_process_variant()
{
    static const cs_host::Variant* const v = [] {
        auto* p = new cs_host::Variant();
        p->m = cs_meta_value();
        p->k = cs_kernel_table();
        p->stubs = true;
        p->file = "in-process compress-store extension";
        return p;
    }();
    return *v;
}

void fused_compress_store(
    torch::Tensor key, torch::Tensor value, torch::Tensor kv_cache, torch::Tensor slot_mapping,
    torch::Tensor k_boundaries, torch::Tensor v_boundaries,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor k_scale_inv, torch::Tensor v_scale_inv, int64_t slot_stride,
    c10::optional<torch::Tensor> k_rot_out, c10::optional<torch::Tensor> v_rot_out,
    c10::optional<torch::Tensor> vq_k_centroids, c10::optional<torch::Tensor> vq_v_centroids,
    c10::optional<torch::Tensor> ring_q, c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_dst,
    c10::optional<torch::Tensor> pre_k_raw, c10::optional<torch::Tensor> pre_v_raw,
    c10::optional<torch::Tensor> pre_q_raw, c10::optional<torch::Tensor> pre_q_out,
    c10::optional<torch::Tensor> pre_q_norm_w, c10::optional<torch::Tensor> pre_k_norm_w,
    int64_t pre_norm_mode, double pre_eps, c10::optional<torch::Tensor> pre_positions,
    c10::optional<torch::Tensor> pre_cos, c10::optional<torch::Tensor> pre_sin,
    int64_t pre_rot_dim, c10::optional<torch::Tensor> pre_q_rot_scale, bool split_sides)
{
    cs_host::fused_compress_store(
        cs_in_process_variant(), key, value, kv_cache, slot_mapping, k_boundaries, v_boundaries,
        k_centroids, v_centroids, k_scale_inv, v_scale_inv, slot_stride, k_rot_out, v_rot_out,
        vq_k_centroids, vq_v_centroids, ring_q, ring_s, ring_dst, pre_k_raw, pre_v_raw, pre_q_raw,
        pre_q_out, pre_q_norm_w, pre_k_norm_w, pre_norm_mode, pre_eps, pre_positions, pre_cos,
        pre_sin, pre_rot_dim, pre_q_rot_scale, split_sides);
}

void oscar_pretransform_kv(
    torch::Tensor key, torch::Tensor value, torch::Tensor k_out, torch::Tensor v_out,
    c10::optional<torch::Tensor> k_mats, c10::optional<torch::Tensor> v_mats,
    c10::optional<torch::Tensor> q, c10::optional<torch::Tensor> q_mats,
    c10::optional<torch::Tensor> q_out)
{
    cs_host::oscar_pretransform_kv(cs_in_process_variant(), key, value, k_out, v_out, k_mats,
                                   v_mats, q, q_mats, q_out);
}

void oscar_rotate_compress(
    torch::Tensor key, torch::Tensor value, torch::Tensor k_out, torch::Tensor v_out,
    torch::Tensor k_mats, torch::Tensor v_mats,
    c10::optional<torch::Tensor> q, c10::optional<torch::Tensor> q_mats,
    c10::optional<torch::Tensor> q_out,
    torch::Tensor kv_cache, torch::Tensor slot_mapping,
    torch::Tensor k_boundaries, torch::Tensor v_boundaries,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor k_scale_inv, torch::Tensor v_scale_inv, int64_t slot_stride,
    c10::optional<torch::Tensor> vq_k_centroids, c10::optional<torch::Tensor> vq_v_centroids,
    c10::optional<torch::Tensor> ring_q, c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_dst, torch::Tensor counters,
    c10::optional<torch::Tensor> pre_k_raw, c10::optional<torch::Tensor> pre_v_raw,
    c10::optional<torch::Tensor> pre_q_raw, c10::optional<torch::Tensor> pre_q_out,
    c10::optional<torch::Tensor> pre_q_norm_w, c10::optional<torch::Tensor> pre_k_norm_w,
    int64_t pre_norm_mode, double pre_eps, c10::optional<torch::Tensor> pre_positions,
    c10::optional<torch::Tensor> pre_cos, c10::optional<torch::Tensor> pre_sin,
    int64_t pre_rot_dim, c10::optional<torch::Tensor> pre_q_rot_scale)
{
    cs_host::oscar_rotate_compress(
        cs_in_process_variant(), key, value, k_out, v_out, k_mats, v_mats, q, q_mats, q_out,
        kv_cache, slot_mapping, k_boundaries, v_boundaries, k_centroids, v_centroids,
        k_scale_inv, v_scale_inv, slot_stride, vq_k_centroids, vq_v_centroids, ring_q, ring_s,
        ring_dst, counters, CS_PRE_ARGS);
}
void oscar_prefill_compress(
    torch::Tensor key, torch::Tensor value, c10::optional<torch::Tensor> k_mats,
    c10::optional<torch::Tensor> v_mats,
    torch::Tensor kv_cache, torch::Tensor slot_mapping,
    torch::Tensor k_boundaries, torch::Tensor v_boundaries,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor k_scale_inv, torch::Tensor v_scale_inv, int64_t slot_stride,
    c10::optional<torch::Tensor> k_rot_out, c10::optional<torch::Tensor> v_rot_out,
    c10::optional<torch::Tensor> vq_k_centroids, c10::optional<torch::Tensor> vq_v_centroids,
    c10::optional<torch::Tensor> ring_q, c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_dst,
    c10::optional<torch::Tensor> pre_k_raw, c10::optional<torch::Tensor> pre_v_raw,
    c10::optional<torch::Tensor> pre_q_raw, c10::optional<torch::Tensor> pre_q_out,
    c10::optional<torch::Tensor> pre_q_norm_w, c10::optional<torch::Tensor> pre_k_norm_w,
    int64_t pre_norm_mode, double pre_eps, c10::optional<torch::Tensor> pre_positions,
    c10::optional<torch::Tensor> pre_cos, c10::optional<torch::Tensor> pre_sin,
    int64_t pre_rot_dim, c10::optional<torch::Tensor> pre_q_rot_scale)
{
    cs_host::oscar_prefill_compress(
        cs_in_process_variant(), key, value, k_mats, v_mats, kv_cache, slot_mapping, k_boundaries,
        v_boundaries, k_centroids, v_centroids, k_scale_inv, v_scale_inv, slot_stride, k_rot_out,
        v_rot_out, vq_k_centroids, vq_v_centroids, ring_q, ring_s, ring_dst, CS_PRE_ARGS);
}
#endif  // !TQ_DEVICE_ONLY
