// SPDX-License-Identifier: Apache-2.0
//
// Prefill rotate-then-compress in ONE launch (a chunk's rows, both sides OSCAR).
//
// The chain this replaces over a chunk -- the prologue over zero compressed
// rows, a cuBLAS product per side for the pre-transform, and the compress-store
// over the products -- is four launches, each a pass over the chunk's rows in
// global memory. Here a CTA owns kCsPrcRows rows of one (side, KV head):
//
//   1. it stages them in SMEM as bf16, through the prologue's own per-row
//      transform (tkv_pre_load / tkv_pre_transform) when the prologue is on,
//      writing the prologue's K/V rows as its launch does;
//   2. it multiplies them by the head's matrix with bf16 tensor-core MMAs
//      (fp32 accumulate, rounded to bf16 once, as the cuBLAS product is) and
//      puts the products back in the same tile;
//   3. it compresses the products a warp per row with the store's codec
//      (warp_compress_regs_sc), the rotated-chunk and s8-ring outputs included.
//
// The prologue's query rows are CTAs of the same grid after the K/V ones, so
// the chunk's memory-bound query pass overlaps the K/V tiles' MMA and codec.
//
// The products are the cuBLAS ones up to fp32 summation order, so a chunk's
// codes are not bitwise those of the four-launch chain. Rows the decode and
// verify write (up to OSCAR_ROTATE_MAX_ROWS) keep the in-order kernels of
// _oscar_rotate.cuh, whose sums are fixed.
//
// Included by _cuda_compress_store.cu after the codec and the decode
// rotate+compress (TkvRcArgs, TkvRcStage).
#pragma once

#include "_cuda_compress_store_meta.h"

// The matrices are packed per m16n8k16 B fragment (oscar_prefill_pack in
// cuda_compress_store.py): (H, D/16, kCsPrcWarps, 32, D/64, 2) bf16x2 words,
// where for k-step ks, warp w and lane (g, t) = (lane / 4, lane % 4), word
// (nt, r) holds M[16 ks + 8 r + 2 t + {0, 1}][w D/8 + 8 nt + g] (low half
// first). A warp's fragments for one k-step are then one contiguous run.
struct TkvPrcArgs {
    // Codec, cache, ring and prologue; n_rows is the compressed rows,
    // counters is unused.
    TkvRcArgs rc;
    const uint32_t* mats_k;
    const uint32_t* mats_v;
    // The rows when the prologue is off: (rows, H, D), heads packed.
    const __nv_bfloat16* key;
    const __nv_bfloat16* value;
    long long key_tok_stride;  // elements
    long long value_tok_stride;
    // nullptr => no rotated-chunk output; else (n_rows, H, D) contiguous.
    __nv_bfloat16* k_rot_out;
    __nv_bfloat16* v_rot_out;
    int rows;     // rows read: the prologue's when it is on, else rc.n_rows
    int kv_ctas;  // CTAs [0, kv_ctas) take K/V tiles, the rest query rows
};

static constexpr int TKV_PRC_NT = HEAD_DIM >= 64 ? HEAD_DIM / 64 : 1;  // n-tiles per warp
static constexpr int TKV_PRC_KS = HEAD_DIM / 16;                       // k-steps
static constexpr int TKV_PRC_CHUNKS = HEAD_DIM / 8;                    // 16-byte chunks per row

// The tile's 16-byte chunk c of row r. Chunks are XOR-swizzled by the row's
// low three bits, so ldmatrix's eight rows and the fragment stores each hit
// eight distinct bank groups.
__device__ __forceinline__ int tkv_prc_at(int r, int c)
{
    return r * TKV_PRC_CHUNKS + (c ^ (r & 7));
}

// This lane's EPT elements of tile row r (one chunk holds them: EPT divides 8).
__device__ __forceinline__ __nv_bfloat16* tkv_prc_lane(uint4* tile, int r, int lane)
{
    const int d0 = lane * EPT;
    return reinterpret_cast<__nv_bfloat16*>(tile + tkv_prc_at(r, d0 / 8)) + (d0 % 8);
}

__device__ __forceinline__ void tkv_prc_put_row(uint4* tile, int r, int lane, const float (&x)[EPT])
{
    __nv_bfloat16 b[EPT];
    #pragma unroll
    for (int e = 0; e < EPT; e++) b[e] = __float2bfloat16_rn(x[e]);
    __nv_bfloat16* p = tkv_prc_lane(tile, r, lane);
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

__device__ __forceinline__ void tkv_prc_get_row(uint4* tile, int r, int lane, float (&y)[EPT])
{
    __nv_bfloat16 b[EPT];
    const __nv_bfloat16* p = tkv_prc_lane(tile, r, lane);
    if constexpr (EPT == 8) {
        const uint4 v = *reinterpret_cast<const uint4*>(p);
        memcpy(b, &v, sizeof(v));
    } else if constexpr (EPT == 4) {
        const uint2 v = *reinterpret_cast<const uint2*>(p);
        memcpy(b, &v, sizeof(v));
    } else {
        #pragma unroll
        for (int e = 0; e < EPT; e++) b[e] = p[e];
    }
    #pragma unroll
    for (int e = 0; e < EPT; e++) y[e] = __bfloat162float(b[e]);
}

__device__ __forceinline__ void tkv_prc_ldsm_x4(uint32_t (&a)[4], const void* p)
{
#if !defined(__CUDA_ARCH__) || __CUDA_ARCH__ >= 800
    const unsigned s = static_cast<unsigned>(__cvta_generic_to_shared(p));
    asm volatile("ldmatrix.sync.aligned.m8n8.x4.shared.b16 {%0, %1, %2, %3}, [%4];\n"
                 : "=r"(a[0]), "=r"(a[1]), "=r"(a[2]), "=r"(a[3])
                 : "r"(s));
#else
    __trap();
#endif
}

__device__ __forceinline__ void tkv_prc_mma(float (&c)[4], const uint32_t (&a)[4], uint32_t b0,
                                            uint32_t b1)
{
#if !defined(__CUDA_ARCH__) || __CUDA_ARCH__ >= 800
    asm volatile(
        "mma.sync.aligned.m16n8k16.row.col.f32.bf16.bf16.f32 "
        "{%0, %1, %2, %3}, {%4, %5, %6, %7}, {%8, %9}, {%0, %1, %2, %3};\n"
        : "+f"(c[0]), "+f"(c[1]), "+f"(c[2]), "+f"(c[3])
        : "r"(a[0]), "r"(a[1]), "r"(a[2]), "r"(a[3]), "r"(b0), "r"(b1));
#else
    __trap();
#endif
}

// A lane's B fragments of one k-step: 2 * TKV_PRC_NT words.
__device__ __forceinline__ void tkv_prc_load_b(uint32_t (&b)[2 * TKV_PRC_NT], const uint32_t* p)
{
    if constexpr (TKV_PRC_NT % 2 == 0) {
        #pragma unroll
        for (int i = 0; i < TKV_PRC_NT / 2; i++) {
            const uint4 v = __ldg(reinterpret_cast<const uint4*>(p) + i);
            b[4 * i] = v.x;
            b[4 * i + 1] = v.y;
            b[4 * i + 2] = v.z;
            b[4 * i + 3] = v.w;
        }
    } else {
        #pragma unroll
        for (int i = 0; i < TKV_PRC_NT; i++) {
            const uint2 v = __ldg(reinterpret_cast<const uint2*>(p) + i);
            b[2 * i] = v.x;
            b[2 * i + 1] = v.y;
        }
    }
}

// Row r of (side, h), in bf16-exact fp32: the prologue's row when it is on
// (written to its output as the prologue launch writes it), else the row given.
__device__ __forceinline__ void tkv_prc_load_row(const TkvPrcArgs& a, int side, int r, int h,
                                                 int lane, float (&x)[EPT])
{
    const TkvPreArgs& pre = a.rc.pre;
    if (pre.k_raw == nullptr) {
        const __nv_bfloat16* src = side == 0 ? a.key + r * a.key_tok_stride
                                             : a.value + r * a.value_tok_stride;
        tkv_pre_load(src + h * HEAD_DIM, 0, lane, x);
        return;
    }
    const long long out = ((long long)r * NUM_KV_HEADS + h) * HEAD_DIM;
    if (side == 0) {
        tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.k_raw) + r * pre.k_tok_stride
                         + h * HEAD_DIM,
                     pre.raw_f16, lane, x);
        tkv_pre_transform(pre, pre.k_norm_w, r, lane, x);
        tkv_pre_store(pre.k_out + out, lane, x);
    } else {
        tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.v_raw) + r * pre.v_tok_stride
                         + h * HEAD_DIM,
                     pre.raw_f16, lane, x);
        if (pre.v_out != nullptr) tkv_pre_store(pre.v_out + out, lane, x);
    }
}

// The query rows of one token's heads [h0, h0 + kCsPrcQHeads): every raw row
// is read before the first is transformed, so the warp's loads overlap, and
// the heads share the token's RoPE row.
__device__ __forceinline__ void tkv_prc_query_rows(const TkvPreArgs& pre, int item, int lane)
{
    const int groups = (pre.num_q_heads + kCsPrcQHeads - 1) / kCsPrcQHeads;
    const int n = item / groups;
    if (n >= pre.rows) return;
    const int h0 = (item - n * groups) * kCsPrcQHeads;
    float x[kCsPrcQHeads][EPT];
    #pragma unroll
    for (int j = 0; j < kCsPrcQHeads; j++) {
        if (h0 + j < pre.num_q_heads) {
            tkv_pre_load(reinterpret_cast<const unsigned short*>(pre.q_raw) + n * pre.q_tok_stride
                             + (h0 + j) * pre.q_head_stride,
                         pre.raw_f16, lane, x[j]);
        }
    }
    #pragma unroll
    for (int j = 0; j < kCsPrcQHeads; j++) {
        if (h0 + j < pre.num_q_heads) tkv_pre_q_finish(pre, n, h0 + j, lane, x[j]);
    }
}

template <int SIDE>
__device__ __forceinline__ void tkv_prc_compress_row(const TkvPrcArgs& p, int o, int h, int lane,
                                                     float (&y)[EPT], const float4* s_vq)
{
    const TkvRcArgs& a = p.rc;
    const int64_t slot = a.slot_mapping[o];
    const int64_t rrow = (a.ring_q != nullptr) ? a.ring_dst[o] : (int64_t)-1;
    float sc[EPT];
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
    __nv_bfloat16* rot = SIDE == 0 ? p.k_rot_out : p.v_rot_out;
    if (rot != nullptr) rot += ((long long)o * NUM_KV_HEADS + h) * HEAD_DIM;
    __nv_bfloat16 nrm;
    if constexpr (SIDE == 0) {
        warp_compress_regs_sc<K_BIT_WIDTH, K_PACKED_DIM, K_EPB, K_NUM_BOUNDARIES,
                              (K_NORM_CORRECT != 0), (VQ_MODE_K != 0), false>(
            y, a.k_bounds, a.k_cents, sc, row + h * K_PACKED_DIM, &nrm, lane, rot, a.vq_k, s_vq,
            rq, rs);
        if (lane == 0)
            *reinterpret_cast<__nv_bfloat16*>(nrow + K_NORM_OFF + h * NORM_BYTES) = nrm;
    } else {
        warp_compress_regs_sc<V_BIT_WIDTH, V_PACKED_DIM, V_EPB, V_NUM_BOUNDARIES, false,
                              (VQ_MODE_V != 0), false>(
            y, a.v_bounds, a.v_cents, sc, row + V_PACKED_OFF + h * V_PACKED_DIM, &nrm, lane, rot,
            a.vq_v, s_vq, rq, rs);
        if (lane == 0)
            *reinterpret_cast<__nv_bfloat16*>(nrow + V_NORM_OFF + h * NORM_BYTES) = nrm;
    }
}

template <int D>
__global__ void __launch_bounds__(32 * kCsPrcWarps, 2)
tkv_prefill_rotate_compress_kernel(const TkvPrcArgs a)
{
    static_assert(D == HEAD_DIM && D == D_PAD && D >= 64 && D <= 256,
                  "the prefill rotate+compress tiles a power-of-two head of 64..256");
    static_assert(kCsPrcRows % 16 == 0 && kCsPrcWarps == 8, "a warp per D/8 columns of 16-row tiles");
    __shared__ uint4 s_tile[kCsPrcRows * TKV_PRC_CHUNKS];
    __shared__ float4 s_vq[TKV_RC_VQ_SM];
    const int lane = threadIdx.x & 31;
    const int warp = threadIdx.x >> 5;
    tkv_pdl_wait();
    if ((int)blockIdx.x >= a.kv_ctas) {
        tkv_prc_query_rows(a.rc.pre, ((int)blockIdx.x - a.kv_ctas) * kCsPrcWarps + warp, lane);
        return;
    }
    int h = (int)blockIdx.x % (2 * NUM_KV_HEADS);
    const int r0 = ((int)blockIdx.x / (2 * NUM_KV_HEADS)) * kCsPrcRows;
    const int side = h >= NUM_KV_HEADS ? 1 : 0;
    h -= side * NUM_KV_HEADS;
    const TkvRcStage stage{s_vq, a.rc.vq_k, a.rc.vq_v, a.rc.pre};
    stage(side, (int)threadIdx.x);

    const uint32_t* mats = side == 0 ? a.mats_k : a.mats_v;
    if (mats == nullptr) {
        // Hadamard side (no dense pre-transform): load each row (through the
        // prologue when on) and compress directly in registers via
        // warp_compress_regs_sc (which runs the WHT), skipping the SMEM tile
        // and tensor-core MMA.
        if constexpr (TKV_RC_VQ_SM > 1) __syncthreads();
        #pragma unroll 1
        for (int i = 0; i < kCsPrcRows / kCsPrcWarps; i++) {
            const int lr = i * kCsPrcWarps + warp;
            if (r0 + lr >= a.rows) break;
            float x[EPT];
            tkv_prc_load_row(a, side, r0 + lr, h, lane, x);
            if (r0 + lr < a.rc.n_rows) {
                if (side == 0) {
                    tkv_prc_compress_row<0>(a, r0 + lr, h, lane, x, s_vq);
                } else {
                    tkv_prc_compress_row<1>(a, r0 + lr, h, lane, x, s_vq);
                }
            }
        }
        tkv_pdl_launch_dependents();
        return;
    }

    // 1. The tile's rows (zero past the chunk).
    #pragma unroll 2
    for (int i = 0; i < kCsPrcRows / kCsPrcWarps; i++) {
        const int lr = i * kCsPrcWarps + warp;
        float x[EPT];
        if (r0 + lr < a.rows) {
            tkv_prc_load_row(a, side, r0 + lr, h, lane, x);
        } else {
            #pragma unroll
            for (int e = 0; e < EPT; e++) x[e] = 0.0f;
        }
        tkv_prc_put_row(s_tile, lr, lane, x);
    }
    __syncthreads();

    // 2. The tile times the head's matrix: warp w makes columns
    //    [w D/8, (w + 1) D/8) of every row, its B fragments read from L2 a
    //    k-step ahead of the MMAs that take them.
    constexpr int NT = TKV_PRC_NT;
    constexpr int KS = TKV_PRC_KS;
    constexpr int MT = kCsPrcRows / 16;
    constexpr int KS_WORDS = kCsPrcWarps * 32 * 2 * NT;
    const uint32_t* bp = mats + (size_t)h * KS * KS_WORDS + (warp * 32 + lane) * 2 * NT;
    float acc[MT][NT][4];
    #pragma unroll
    for (int mt = 0; mt < MT; mt++) {
        #pragma unroll
        for (int nt = 0; nt < NT; nt++) {
            #pragma unroll
            for (int i = 0; i < 4; i++) acc[mt][nt][i] = 0.0f;
        }
    }
    uint32_t b[2][2 * NT];
    tkv_prc_load_b(b[0], bp);
    if (KS > 1) tkv_prc_load_b(b[1], bp + KS_WORDS);
    #pragma unroll
    for (int ks = 0; ks < KS; ks++) {
        #pragma unroll
        for (int mt = 0; mt < MT; mt++) {
            uint32_t af[4];
            tkv_prc_ldsm_x4(af, s_tile + tkv_prc_at(mt * 16 + (lane & 15), 2 * ks + (lane >> 4)));
            #pragma unroll
            for (int nt = 0; nt < NT; nt++) {
                tkv_prc_mma(acc[mt][nt], af, b[ks & 1][2 * nt], b[ks & 1][2 * nt + 1]);
            }
        }
        if (ks + 2 < KS) tkv_prc_load_b(b[ks & 1], bp + (ks + 2) * KS_WORDS);
    }
    __syncthreads();  // every warp is done reading the rows
    #pragma unroll
    for (int mt = 0; mt < MT; mt++) {
        const int row = mt * 16 + (lane >> 2);
        #pragma unroll
        for (int nt = 0; nt < NT; nt++) {
            const int c = warp * NT + nt;
            const __nv_bfloat162 lo = __floats2bfloat162_rn(acc[mt][nt][0], acc[mt][nt][1]);
            const __nv_bfloat162 hi = __floats2bfloat162_rn(acc[mt][nt][2], acc[mt][nt][3]);
            reinterpret_cast<__nv_bfloat162*>(s_tile + tkv_prc_at(row, c))[lane & 3] = lo;
            reinterpret_cast<__nv_bfloat162*>(s_tile + tkv_prc_at(row + 8, c))[lane & 3] = hi;
        }
    }
    __syncthreads();

    // 3. The products, compressed a warp per row.
    #pragma unroll 1
    for (int i = 0; i < kCsPrcRows / kCsPrcWarps; i++) {
        const int lr = i * kCsPrcWarps + warp;
        if (r0 + lr >= a.rc.n_rows) break;
        float y[EPT];
        tkv_prc_get_row(s_tile, lr, lane, y);
        if (side == 0) {
            tkv_prc_compress_row<0>(a, r0 + lr, h, lane, y, s_vq);
        } else {
            tkv_prc_compress_row<1>(a, r0 + lr, h, lane, y, s_vq);
        }
    }
    tkv_pdl_launch_dependents();
}
