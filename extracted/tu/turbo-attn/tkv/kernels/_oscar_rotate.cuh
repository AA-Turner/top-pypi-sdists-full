// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// OSCAR per-head rotation of batches of D-wide bf16 rows:
//
//   y[o, h, c] = bf16( sum_{r=0..D-1} x[o, h, r] * M[h, r, c] )
//
// The decode applies OSCAR's Q and output rotations, and the compress-store
// its K/V pre-transform at decode row counts, as launches of this kernel
// rather than inside the split-K, reduce or compress kernels, or as a GEMM
// plus copies per side. The split-K and reduce CTAs hold one row each: a
// rotation inside them walks each head's whole D x D matrix per split, or
// serially on one warp, with the device idle at small batch. A split-K
// prologue rotation also reads the matrix once per CTA, and at the served
// split counts that is more bytes per CTA than its share of the cache. At a
// handful of rows the GEMM form's launches are the cost.
//
// Here a CTA owns one TQ_OSCAR_TILE_C-column slab of one head's matrix,
// stages it in SMEM with 16-byte loads that are all in flight at once, and
// applies it to up to TQ_OSCAR_ROWS rows of that head, so the matrix is read
// once per TQ_OSCAR_ROWS rows instead of once per row per split.
//
// At batch rows that layout is SMEM-issue bound: every FMA takes two SMEM
// reads. tq_oscar_rotate_rows_wide_kernel instead gives each thread a block
// of rows x columns, so one read of a matrix row slice and one broadcast read
// of the rows' inputs feed several FMAs, over a tile of rows the matrix slab
// is staged once for. It makes fewer CTAs, so the launcher takes it where
// that reuse pays (a batch of rows) or its grid still covers the device; a
// lone row stays one output per thread, where CTA count is the latency.
//
// One launch serves up to three independent problems over the same rows (the
// compress-store's K and V pre-transforms, and the decode step's Q rotation
// with them: a launch of its own costs a decode layer more than its work),
// laid out along grid.y after one another.
//
// Every output accumulates r = 0..D-1 in order with fmaf from +0 and rounds
// once to bf16, so a row's result does not depend on which kernel, launch,
// problem or tile position computed it.
//
// Rows are addressed as o = o0 * inner + o1 with separate strides for o0 and
// o1, which covers (N, H, D) and (S, M, H, D) tensors with arbitrary outer
// strides. Input rows at r >= x_logical read as zero (a Q row's padding
// lanes); output columns c >= y_logical are not written (an output tensor's
// padding lanes).

#pragma once

#include <cuda_bf16.h>
#include <cuda_runtime.h>
#include <cstdint>
#include <type_traits>

static constexpr int TQ_OSCAR_TILE_C = 32;
static constexpr int TQ_OSCAR_ROWS = 8;

struct TqOscarRowAddr {
    int inner;
    int stride_o0, stride_o1, stride_h;
    __device__ __forceinline__ long long at(int o, int h) const {
        return (long long)(o / inner) * stride_o0
             + (long long)(o % inner) * stride_o1
             + (long long)h * stride_h;
    }
};

struct TqOscarProblem {
    const __nv_bfloat16* x;
    TqOscarRowAddr x_addr;
    const __nv_bfloat16* mats;  // (num_heads, D, D), contiguous, 16-byte aligned
    __nv_bfloat16* y;
    TqOscarRowAddr y_addr;
    int num_heads;
    int x_logical;
    int y_logical;
    // Heads sharing one matrix: head h uses mats[h / mat_group]. A GQA
    // query-side matrix is one per KV head, and an expanded copy would make
    // every reader pull mat_group identical matrices through L2.
    int mat_group = 1;
    // Rows per launch row: this problem rotates n_outer * row_mult rows. A
    // KV head's `mat_group` query heads taken as the rows of one matrix ride
    // a launch beside K/V problems of n_outer rows this way.
    int row_mult = 1;
    // Matrix index of head h, without an integer divide for the usual
    // power-of-two group.
    __device__ __forceinline__ int mat_of(int h) const {
        return (mat_group & (mat_group - 1)) == 0 ? h >> (__ffs(mat_group) - 1) : h / mat_group;
    }
};

// Up to three problems per launch: the compress-store's K and V
// pre-transforms and, on a decode step, the query's rotation with them.
struct TqOscarProblems {
    TqOscarProblem p[3];
    int count;
};

// No extra staging: the rotation launches' own hook. ``row`` is a caller's
// own source for row ``o`` of head ``h`` of problem ``pi``, run by the whole
// warp that stages the row: false reads it from ``pr.x``; true has put(r, v)
// every dim r < D of it, each value a bf16 one.
struct TqOscarNoStage {
    __device__ __forceinline__ void operator()(int /*pi*/, int /*tid*/) const {}
    template <class Put>
    __device__ __forceinline__ bool row(const TqOscarProblem&, int, int, int, int,
                                        const Put&) const
    {
        return false;
    }
};

// The rotation of one CTA of tq_oscar_rotate_rows_kernel, as a function a
// kernel can follow with more work. ``stage(pi, tid)`` runs on every thread
// before the CTA's barrier, for a caller's own staging to share it; threads
// with no row return early, so a caller's barrier after this one is
// reached by all of them.
template <int D, class Stage>
__device__ __forceinline__ void tq_oscar_rotate_rows_body(
    const TqOscarProblems& ps, const int n_outer, const Stage& stage)
{
    static_assert(D % TQ_OSCAR_TILE_C == 0, "D must be a multiple of the column tile");
    static_assert(D * TQ_OSCAR_TILE_C * 2 + TQ_OSCAR_ROWS * D * 4 <= 48 * 1024,
                  "the rotation tile must fit static SMEM");
    constexpr int CHUNKS_PER_ROW = TQ_OSCAR_TILE_C * 2 / 16;  // 16-byte loads
    constexpr int NTHREADS = TQ_OSCAR_TILE_C * TQ_OSCAR_ROWS;
    __shared__ __align__(16) __nv_bfloat16 m_tile[D * TQ_OSCAR_TILE_C];
    __shared__ float x_rows[TQ_OSCAR_ROWS][D];

    // Select the problem without indexing the parameter array dynamically,
    // which would copy it to local memory.
    int h = blockIdx.y;
    int pi = 0;
    if (ps.count > 1 && h >= ps.p[0].num_heads) {
        h -= ps.p[0].num_heads;
        pi = 1;
        if (ps.count > 2 && h >= ps.p[1].num_heads) {
            h -= ps.p[1].num_heads;
            pi = 2;
        }
    }
    const TqOscarProblem& pr = pi == 0 ? ps.p[0] : (pi == 1 ? ps.p[1] : ps.p[2]);
    const int n_rows = n_outer * pr.row_mult;
    // A row tile past this problem's rows (the launch's tiles cover its
    // largest problem): nothing to stage, every thread leaves together.
    if ((int)blockIdx.z * TQ_OSCAR_ROWS >= n_rows) return;

    const int c0 = blockIdx.x * TQ_OSCAR_TILE_C;
    const int lane = threadIdx.x;
    const int w = threadIdx.y;
    const int tid = w * TQ_OSCAR_TILE_C + lane;

    const __nv_bfloat16* m_head = pr.mats + (long long)pr.mat_of(h) * D * D + c0;
    for (int idx = tid; idx < D * CHUNKS_PER_ROW; idx += NTHREADS) {
        const int r = idx / CHUNKS_PER_ROW;
        const int part = idx % CHUNKS_PER_ROW;
        *reinterpret_cast<uint4*>(&m_tile[r * TQ_OSCAR_TILE_C + part * 8]) =
            *reinterpret_cast<const uint4*>(m_head + (long long)r * D + part * 8);
    }

    const int o = blockIdx.z * TQ_OSCAR_ROWS + w;
    if (o < n_rows && !stage.row(pr, pi, o, h, lane, [&](int r, float v) { x_rows[w][r] = v; })) {
        const __nv_bfloat16* x_row = pr.x + pr.x_addr.at(o, h);
        for (int r = lane; r < D; r += TQ_OSCAR_TILE_C) {
            x_rows[w][r] = (r < pr.x_logical) ? __bfloat162float(x_row[r]) : 0.0f;
        }
    }
    stage(pi, tid);
    __syncthreads();
    if (o >= n_rows) return;

    float acc = 0.0f;
    #pragma unroll 16
    for (int r = 0; r < D; ++r) {
        acc = fmaf(x_rows[w][r], __bfloat162float(m_tile[r * TQ_OSCAR_TILE_C + lane]), acc);
    }
    const int c = c0 + lane;
    if (c < pr.y_logical) pr.y[pr.y_addr.at(o, h) + c] = __float2bfloat16(acc);
}

template <int D>
__global__ void __launch_bounds__(TQ_OSCAR_TILE_C * TQ_OSCAR_ROWS)
tq_oscar_rotate_rows_kernel(const TqOscarProblems ps, const int n_outer)
{
    tq_oscar_rotate_rows_body<D>(ps, n_outer, TqOscarNoStage{});
}

// Tile of tq_oscar_rotate_rows_wide_kernel: 256 threads as 32 lanes x 8
// warps; a lane owns COLS_PER_LANE adjacent columns, a warp ROWS_PER_WARP
// adjacent rows. The matrix slab (D x TILE_C bf16) and the transposed input
// tile (D x X_STRIDE) fit static SMEM at every head_dim up to 256.
template <int D>
struct TqOscarWideTile {
    static constexpr int COLS_PER_LANE = (D <= 128) ? 2 : 1;
    static constexpr int ROWS_PER_WARP = 4;
    static constexpr int TILE_C = 32 * COLS_PER_LANE;
    static constexpr int TILE_R = 8 * ROWS_PER_WARP;
    // Padded so a warp staging consecutive r of one row spreads over banks,
    // and a warp's ROWS_PER_WARP inputs stay one aligned vector.
    static constexpr int X_STRIDE = TILE_R + 4;
    static constexpr int THREADS = 256;
    // The input tile holds fp32 (converted once at staging) where that fits.
    static constexpr bool X_F32 = D * TILE_C * 2 + D * X_STRIDE * 4 <= 48 * 1024;
    using XElem = typename std::conditional<X_F32, float, __nv_bfloat16>::type;
};

// tq_oscar_rotate_rows_wide_kernel's CTA as a function; ``stage`` as in
// tq_oscar_rotate_rows_body.
template <int D, class Stage>
__device__ __forceinline__ void tq_oscar_rotate_rows_wide_body(
    const TqOscarProblems& ps, const int n_outer, const Stage& stage)
{
    using T = TqOscarWideTile<D>;
    constexpr int CPL = T::COLS_PER_LANE;
    constexpr int RPW = T::ROWS_PER_WARP;
    static_assert(D % T::TILE_C == 0, "D must be a multiple of the column tile");
    using XElem = typename T::XElem;
    static_assert(D * T::TILE_C * 2 + D * T::X_STRIDE * (int)sizeof(XElem) <= 48 * 1024,
                  "the rotation tile must fit static SMEM");
    constexpr int CHUNKS_PER_ROW = T::TILE_C * 2 / 16;  // 16-byte loads
    __shared__ __align__(16) __nv_bfloat16 m_tile[D * T::TILE_C];
    __shared__ __align__(16) XElem x_t[D * T::X_STRIDE];

    // Select the problem without indexing the parameter array dynamically,
    // which would copy it to local memory.
    int h = blockIdx.y;
    int pi = 0;
    if (ps.count > 1 && h >= ps.p[0].num_heads) {
        h -= ps.p[0].num_heads;
        pi = 1;
        if (ps.count > 2 && h >= ps.p[1].num_heads) {
            h -= ps.p[1].num_heads;
            pi = 2;
        }
    }
    const TqOscarProblem& pr = pi == 0 ? ps.p[0] : (pi == 1 ? ps.p[1] : ps.p[2]);
    const int n_rows = n_outer * pr.row_mult;
    if ((int)blockIdx.z * T::TILE_R >= n_rows) return;

    const int c0 = blockIdx.x * T::TILE_C;
    const int lane = threadIdx.x;
    const int w = threadIdx.y;
    const int tid = w * 32 + lane;
    const int o0 = blockIdx.z * T::TILE_R;

    const __nv_bfloat16* m_head = pr.mats + (long long)pr.mat_of(h) * D * D + c0;
    for (int idx = tid; idx < D * CHUNKS_PER_ROW; idx += T::THREADS) {
        const int r = idx / CHUNKS_PER_ROW;
        const int part = idx % CHUNKS_PER_ROW;
        *reinterpret_cast<uint4*>(&m_tile[r * T::TILE_C + part * 8]) =
            *reinterpret_cast<const uint4*>(m_head + (long long)r * D + part * 8);
    }
    // Inputs transposed to x_t[r][row], a warp per row; dims past x_logical
    // and rows past n_rows stage as zero. Only the row groups some warp
    // computes are staged.
    const int rows_live = min(T::TILE_R, (n_rows - o0 + RPW - 1) / RPW * RPW);
    for (int row = w; row < rows_live; row += T::THREADS / 32) {
        const int o = o0 + row;
        const auto put = [&](int r, float v) {
            if constexpr (T::X_F32) x_t[r * T::X_STRIDE + row] = v;
            else x_t[r * T::X_STRIDE + row] = __float2bfloat16(v);
        };
        if (o < n_rows && stage.row(pr, pi, o, h, lane, put)) continue;
        const __nv_bfloat16* x_row = (o < n_rows) ? pr.x + pr.x_addr.at(o, h) : nullptr;
        for (int r = lane; r < D; r += 32) {
            put(r, (x_row != nullptr && r < pr.x_logical) ? __bfloat162float(x_row[r]) : 0.0f);
        }
    }
    stage(pi, tid);
    __syncthreads();
    if (o0 + w * RPW >= n_rows) return;

    float acc[RPW][CPL];
    #pragma unroll
    for (int j = 0; j < RPW; ++j) {
        #pragma unroll
        for (int k = 0; k < CPL; ++k) acc[j][k] = 0.0f;
    }
    #pragma unroll 16
    for (int r = 0; r < D; ++r) {
        float m[CPL], x[RPW];
        const __nv_bfloat16* mp = &m_tile[r * T::TILE_C + lane * CPL];
        const XElem* xp = &x_t[r * T::X_STRIDE + w * RPW];
        if constexpr (CPL == 2) {
            const __nv_bfloat162 m2 = *reinterpret_cast<const __nv_bfloat162*>(mp);
            m[0] = __low2float(m2);
            m[1] = __high2float(m2);
        } else {
            m[0] = __bfloat162float(mp[0]);
        }
        if constexpr (RPW == 4 && T::X_F32) {
            const float4 xv = *reinterpret_cast<const float4*>(xp);
            x[0] = xv.x;
            x[1] = xv.y;
            x[2] = xv.z;
            x[3] = xv.w;
        } else if constexpr (RPW == 4) {
            const uint2 xv = *reinterpret_cast<const uint2*>(xp);
            const __nv_bfloat162 x01 = *reinterpret_cast<const __nv_bfloat162*>(&xv.x);
            const __nv_bfloat162 x23 = *reinterpret_cast<const __nv_bfloat162*>(&xv.y);
            x[0] = __low2float(x01);
            x[1] = __high2float(x01);
            x[2] = __low2float(x23);
            x[3] = __high2float(x23);
        } else {
            #pragma unroll
            for (int j = 0; j < RPW; ++j) {
                if constexpr (T::X_F32) x[j] = xp[j];
                else x[j] = __bfloat162float(xp[j]);
            }
        }
        #pragma unroll
        for (int j = 0; j < RPW; ++j) {
            #pragma unroll
            for (int k = 0; k < CPL; ++k) acc[j][k] = fmaf(x[j], m[k], acc[j][k]);
        }
    }
    #pragma unroll
    for (int j = 0; j < RPW; ++j) {
        const int o = o0 + w * RPW + j;
        if (o >= n_rows) break;
        __nv_bfloat16* y_row = pr.y + pr.y_addr.at(o, h);
        #pragma unroll
        for (int k = 0; k < CPL; ++k) {
            const int c = c0 + lane * CPL + k;
            if (c < pr.y_logical) y_row[c] = __float2bfloat16(acc[j][k]);
        }
    }
}

template <int D>
__global__ void __launch_bounds__(TqOscarWideTile<D>::THREADS)
tq_oscar_rotate_rows_wide_kernel(const TqOscarProblems ps, const int n_outer)
{
    tq_oscar_rotate_rows_wide_body<D>(ps, n_outer, TqOscarNoStage{});
}

// Whether a launch over `heads` heads of `n_outer` rows takes the blocked
// (wide) body. Blocked rows pay once a tile's matrix slab serves several rows
// (a decode batch of 8: 3.9 vs 5.1 µs on an RTX 4000 Ada), or once the grid
// covers the device anyway; one row stays one output per thread.
template <int D>
static bool tq_oscar_use_wide(int heads, int n_outer)
{
    if constexpr (D <= 256) {
        using W = TqOscarWideTile<D>;
        static thread_local int cached_dev = -1, cached_sms = 0;
        int dev = 0;
        cudaGetDevice(&dev);
        if (dev != cached_dev) {
            cudaDeviceGetAttribute(&cached_sms, cudaDevAttrMultiProcessorCount, dev);
            cached_dev = dev;
        }
        const int row_tiles = (n_outer + W::TILE_R - 1) / W::TILE_R;
        return n_outer >= 8 || (long long)(D / W::TILE_C) * heads * row_tiles >= cached_sms;
    } else {
        return false;
    }
}

// Launch one rotation over `n_outer` rows of every head of every problem.
// Returns false (and launches nothing) when a matrix is not 16-byte aligned.
template <int D>
static bool tq_launch_oscar_rotate(const TqOscarProblems& ps, int n_outer,
                                   cudaStream_t stream)
{
    int heads = 0, rows = 0;
    for (int i = 0; i < ps.count; ++i) {
        if ((reinterpret_cast<uintptr_t>(ps.p[i].mats) % 16) != 0) return false;
        heads += ps.p[i].num_heads;
        const int r = n_outer * ps.p[i].row_mult;
        rows = r > rows ? r : rows;
    }
    if (rows <= 0 || heads == 0) return true;
    if constexpr (D <= 256) {
        using W = TqOscarWideTile<D>;
        const int row_tiles = (rows + W::TILE_R - 1) / W::TILE_R;
        if (tq_oscar_use_wide<D>(heads, rows)) {
            dim3 grid(D / W::TILE_C, heads, row_tiles);
            tq_oscar_rotate_rows_wide_kernel<D>
                <<<grid, dim3(32, W::THREADS / 32), 0, stream>>>(ps, n_outer);
            return true;
        }
    }
    dim3 grid(D / TQ_OSCAR_TILE_C, heads,
              (rows + TQ_OSCAR_ROWS - 1) / TQ_OSCAR_ROWS);
    dim3 block(TQ_OSCAR_TILE_C, TQ_OSCAR_ROWS);
    tq_oscar_rotate_rows_kernel<D><<<grid, block, 0, stream>>>(ps, n_outer);
    return true;
}
