// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Page metadata: the paged-KV CSR (indptr / indices / last-page lengths) of a
// step, and its length-balanced decode work list (tkv/kernels/page_metadata.py).
//
// Built two ways from this one unit (tkv/kernels/_devmod.py): device-only
// (-DTQ_DEVICE_ONLY, no torch) into a fatbin the once-per-torch launch
// pipeline (_tkv_aux_host.h, _tkv_aux_adapter.cpp) loads, and in process,
// where the same pipeline launches these kernels' host stubs. The in-process
// build is the reference its device-only twin's machine code is held to
// (tests/kernels/test_aux_devmod_sass.py).
#ifndef TQ_DEVICE_ONLY
#include <torch/extension.h>
#include <c10/cuda/CUDAStream.h>
#endif
#include <cuda_runtime.h>
#include "_tkv_pdl.cuh"

// The length-balanced decode work list (tkv.kernels.page_metadata.
// compute_decode_plan): one block. Sequence i of length L_i gets
// n_i = ceil(L_i * W / T - 1/4) chunks (T the batch's total, W = batch x
// num_splits), at least one; a batch of equal lengths so gets num_splits
// each, and so does a served batch whose lengths differ by the few hundred
// tokens its admissions put between them: without the quarter, a sequence a
// token longer than the mean took one more chunk than the rest (+9% TPOT,
// vLLM, MiniCPM5-2B K4V4, 64 x 12000). Counts that do not sum to W (a skewed
// batch) are then raised to spend the work list's slack (see below), so no
// chunk is longer than T / W there; the counts sum to at most W + batch = G,
// the work list's length. Item w is {i | j << 16, n_i, first page of i, L_i} for chunk j of
// sequence i, in sequence order; items past the last are {-1, 0, 0, 0}.
// Row G + i is {first item of i, n_i, 0, 0}, what the planned reduce reads;
// the 16 batch rows after them are a one-split launch's merge counters (64
// KV heads a sequence), zeroed here. decode_plan_block computes it by one
// block whose size is a multiple of 32: L (the batch's lengths) is filled and
// published by the caller; P (batch + 1 ints) is scratch.
__device__ void decode_plan_block(
    const int* __restrict__ indptr, const int* L, int* P,
    int4* __restrict__ plan, int batch_size, int W, int G
) {
    __shared__ long long s_part[32];
    __shared__ int s_scan[1024];
    const int t = threadIdx.x, nt = blockDim.x;
    long long part = 0;
    for (int i = t; i < batch_size; i += nt) part += L[i];
    for (int o = 16; o > 0; o >>= 1) part += __shfl_xor_sync(0xffffffffu, part, o);
    if ((t & 31) == 0) s_part[t >> 5] = part;
    __syncthreads();
    long long T = 0;
    for (int k = 0; k < (nt + 31) / 32; ++k) T += s_part[k];
    // Each thread's contiguous run of sequences, then a scan of the runs.
    const int per = (batch_size + nt - 1) / nt;
    const int lo = min(batch_size, t * per), hi = min(batch_size, lo + per);
    int run = 0;
    for (int i = lo; i < hi; ++i) {
        const long long len = L[i];
        const int n = (len > 0 && T > 0) ? (int)max(1LL, (4 * len * W + 3 * T - 1) / (4 * T)) : 1;
        P[i + 1] = n;
        run += n;
    }
    // Block-wide sum (every thread calls it; s_part is free again here).
    auto block_sum = [&](long long v) -> long long {
        for (int o = 16; o > 0; o >>= 1) v += __shfl_xor_sync(0xffffffffu, v, o);
        __syncthreads();
        if ((t & 31) == 0) s_part[t >> 5] = v;
        __syncthreads();
        long long s = 0;
        for (int k = 0; k < (nt + 31) / 32; ++k) s += s_part[k];
        return s;
    };
    // A skewed batch spends the list's slack. The counts above leave a chunk
    // of up to 1.25 T / W (a sequence just past a whole number of shares
    // keeps the lower count), and in a batch of mixed lengths that longest
    // chunk is what the launch waits for. Every count is raised to
    // ceil(L_i / c) for the smallest chunk size c whose counts still fit the
    // G work items the launch has anyway: no chunk is then longer than T / W
    // (c = T / W fits, since the counts are at most L_i W / T + 1). A batch
    // whose counts sum to exactly W -- every sequence at num_splits, equal
    // lengths and the near-equal ones a served decode batch carries -- keeps
    // them, and with them the unplanned split's bits.
    const long long S = block_sum(run);
    if (S != W && T > 0) {
        // c = ceil(T / W) fits (see above); no c below T / G can, since the
        // counts are at least L_i / c.
        long long c_lo = max(1LL, T / G), c_hi = (T + W - 1) / W;
        while (c_lo < c_hi) {
            const long long c = (c_lo + c_hi) >> 1;
            long long cnt = 0;
            for (int i = lo; i < hi; ++i)
                cnt += max((long long)P[i + 1], (L[i] + c - 1) / c);
            if (block_sum(cnt) <= G) c_hi = c; else c_lo = c + 1;
        }
        run = 0;
        for (int i = lo; i < hi; ++i) {
            const int n = (int)max((long long)P[i + 1], (L[i] + c_lo - 1) / c_lo);
            P[i + 1] = n;
            run += n;
        }
    }
    // Work items go out longest chunk first. A CTA takes the next item as a
    // slot frees, so past one wave the item order is the queue order, and
    // longest-first is the greedy schedule that finishes soonest (the short
    // tail fills in behind the long chunks instead of waiting on them). The
    // order is by sequence (a sequence's items stay adjacent: its partials are
    // one run of slots for the reduce), ties by sequence index; Rk/Inv map
    // sequence <-> position. A batch that keeps W counts keeps sequence order,
    // the unplanned split's slots. Rk, Inv and the counts park in the merge
    // counters' rows (16 x batch int4 = 64 x batch ints), zeroed below once
    // read.
    int* Rk = reinterpret_cast<int*>(plan + G + batch_size);
    int* Inv = Rk + batch_size;
    int* Cn = Inv + batch_size;
    for (int i = lo; i < hi; ++i) Cn[i] = P[i + 1];
    __syncthreads();
    if (S != W && T > 0) {
        for (int i = t; i < batch_size; i += nt) {
            const long long li = L[i], ni = Cn[i];
            int r = 0;
            for (int j = 0; j < batch_size; ++j) {
                const long long lhs = (long long)L[j] * ni, rhs = li * (long long)Cn[j];
                r += (lhs > rhs) || (lhs == rhs && j < i);
            }
            Rk[i] = r;
            Inv[r] = i;
        }
    } else {
        for (int i = t; i < batch_size; i += nt) {
            Rk[i] = i;
            Inv[i] = i;
        }
    }
    __syncthreads();
    run = 0;
    for (int r = lo; r < hi; ++r) {
        P[r + 1] = Cn[Inv[r]];
        run += P[r + 1];
    }
    s_scan[t] = run;
    __syncthreads();
    for (int o = 1; o < nt; o <<= 1) {
        const int v = t >= o ? s_scan[t - o] : 0;
        __syncthreads();
        s_scan[t] += v;
        __syncthreads();
    }
    int acc = t > 0 ? s_scan[t - 1] : 0;
    if (t == 0) P[0] = 0;
    for (int i = lo; i < hi; ++i) {
        acc += P[i + 1];
        P[i + 1] = acc;
    }
    __syncthreads();
    const int total = P[batch_size];
    for (int i = t; i < batch_size; i += nt) {
        const int r = Rk[i];
        plan[G + i] = make_int4(P[r], P[r + 1] - P[r], 0, 0);
    }
    for (int w = t; w < G; w += nt) {
        if (w >= total) {
            plan[w] = make_int4(-1, 0, 0, 0);
            continue;
        }
        int a = 0, b = batch_size;  // P[a] <= w < P[b]
        while (a + 1 < b) {
            const int m = (a + b) >> 1;
            if (P[m] <= w) a = m; else b = m;
        }
        const int seq = Inv[a];
        plan[w] = make_int4(seq | ((w - P[a]) << 16), P[a + 1] - P[a], indptr[seq], L[seq]);
    }
    __syncthreads();
    for (int i = t; i < 16 * batch_size; i += nt)
        plan[G + batch_size + i] = make_int4(0, 0, 0, 0);
}

__global__ void compute_decode_plan_kernel(
    const int* __restrict__ indptr,
    const int* __restrict__ lpl,
    int4* __restrict__ plan,
    int batch_size, int page_size, int W, int G
) {
    extern __shared__ int sm[];
    int* P = sm;                      // batch + 1: chunk prefix
    int* L = sm + batch_size + 1;     // batch: lengths
    tkv_pdl_wait();
    for (int i = threadIdx.x; i < batch_size; i += blockDim.x) {
        const int np = indptr[i + 1] - indptr[i];
        L[i] = np > 0 ? (np - 1) * page_size + lpl[i] : 0;
    }
    __syncthreads();
    decode_plan_block(indptr, L, P, plan, batch_size, W, G);
    tkv_pdl_launch_dependents();
}

// Block-wide exclusive prefix sum of one int per thread; blockDim.x a
// multiple of 32 (every lane of every warp calls it). s_warp: 32 ints.
__device__ __forceinline__ int block_exclusive_scan(int v, int* s_warp) {
    const int t = threadIdx.x, lane = t & 31, wid = t >> 5, nw = blockDim.x >> 5;
    int x = v;
    for (int o = 1; o < 32; o <<= 1) {
        const int y = __shfl_up_sync(0xffffffffu, x, o);
        if (lane >= o) x += y;
    }
    if (lane == 31) s_warp[wid] = x;
    __syncthreads();
    if (wid == 0) {
        int w = lane < nw ? s_warp[lane] : 0;
        for (int o = 1; o < 32; o <<= 1) {
            const int y = __shfl_up_sync(0xffffffffu, w, o);
            if (lane >= o) w += y;
        }
        s_warp[lane] = w;
    }
    __syncthreads();
    return (wid > 0 ? s_warp[wid - 1] : 0) + x - v;
}

// Kernel A: one block of a whole number of warps, at most 1024 threads. Each
// thread takes a contiguous run of ceil(batch / blockDim) sequences (one when
// the batch fits the block): nb/lpl for each, then a block scan of the runs'
// page counts places every run in indptr. Nothing here is sized by the batch,
// so one launch covers any batch: a sparse-attention prefill that presents
// each query token as its own sequence brings thousands.
__global__ void compute_page_meta_header_kernel(
    const int* __restrict__ seq_lens,
    int* __restrict__ indptr,
    int* __restrict__ lpl,
    int batch_size,
    int page_size,
    // The step's decode work list for num_splits (compute_decode_plan_kernel),
    // computed in this launch; nullptr: none.
    int4* __restrict__ plan = nullptr,
    int num_splits = 0
) {
    __shared__ int s_warp[32];
    const int t = threadIdx.x, nt = blockDim.x;
    const int per = (batch_size + nt - 1) / nt;
    const int lo = min(batch_size, t * per), hi = min(batch_size, lo + per);
    tkv_pdl_wait();
    int run = 0;
    for (int i = lo; i < hi; ++i) {
        const int sl = seq_lens[i];
        run += (sl + page_size - 1) / page_size;
        const int rem = sl % page_size;
        lpl[i] = (rem == 0 && sl > 0) ? page_size : rem;
    }
    int acc = block_exclusive_scan(run, s_warp);
    if (t == 0) indptr[0] = 0;
    for (int i = lo; i < hi; ++i) {
        acc += (seq_lens[i] + page_size - 1) / page_size;
        indptr[i + 1] = acc;
    }
    if (plan == nullptr) {
        tkv_pdl_launch_dependents();
        return;
    }
    // The plan's scratch: lengths, then the chunk prefix (batch + 1).
    extern __shared__ int plan_shared[];
    int* L = plan_shared;
    int* P = L + batch_size;
    for (int i = t; i < batch_size; i += nt) L[i] = seq_lens[i];
    __syncthreads();
    const int W = batch_size * num_splits;
    decode_plan_block(indptr, L, P, plan, batch_size, W, W + batch_size);
    tkv_pdl_launch_dependents();
}

// Kernel B: grid-stride copy of every (seq, page) cell in parallel.
//
// WHY TWO KERNELS: one thread per PAGE, not per SEQUENCE. A
// per-sequence thread copies its page indices serially, so its cost is
// the sequence's page count in dependent global-memory iterations —
// and this launch repeats per attention layer per step. At page_size=1
// (SGLang's pool) that page count is the whole context length; engines
// with multi-token pages (vLLM's 16) divide the same loop by the page
// size. The per-page mapping makes the copy width-parallel instead,
// with identical outputs.
// Row addressing honours the TENSOR's row stride, not its width:
// engines routinely pass a narrow view of a wide persistent buffer
// (``pb.block_table[:B, :max_pages]`` — size(1)=max_pages, stride(0)=
// buffer width). Indexing by size(1) walks row 0's padding columns for
// every row > 0, silently pointing all non-first sequences at page 0
// (the reserved null page) — zero dequant norms -> 0/0 NaN attention.
__global__ void compute_page_meta_copy_kernel(
    const int32_t* __restrict__ block_table,
    const int* __restrict__ indptr,
    int* __restrict__ indices,
    int batch_size,
    long bt_row_stride
) {
    tkv_pdl_wait();
    int total = indptr[batch_size];
    for (int pos = blockIdx.x * blockDim.x + threadIdx.x; pos < total;
         pos += gridDim.x * blockDim.x) {
        // upper_bound(indptr, pos): seq i s.t. indptr[i] <= pos < indptr[i+1]
        int lo = 0, hi = batch_size;
        while (lo + 1 < hi) {
            int mid = (lo + hi) >> 1;
            if (indptr[mid] <= pos) lo = mid; else hi = mid;
        }
        int j = pos - indptr[lo];
        indices[pos] = block_table[(long)lo * bt_row_stride + j];
    }
    tkv_pdl_launch_dependents();
}

#ifdef TQ_DEVICE_ONLY
#include "_tkv_aux_meta.h"

// The constants ride in the fatbin as the template arguments of this empty,
// never-launched kernel; the host reads them off its name.
template <int... V>
__global__ void tkv_page_metadata_meta_kernel() {}
constexpr TkvPageMetaMeta kTkvPageMeta{TKV_AUX_META_ABI};
#define TKV_PAGE_META_ARG(name) kTkvPageMeta.name,
template __global__ void
tkv_page_metadata_meta_kernel<TKV_PAGE_META_FIELDS(TKV_PAGE_META_ARG) TKV_AUX_META_END>();
#undef TKV_PAGE_META_ARG
#else
#include "_tkv_aux_host.h"

namespace {

const tkv_aux::PageMetaKernels& page_meta_stubs()
{
    static const tkv_aux::PageMetaKernels* v = [] {
        auto* k = new tkv_aux::PageMetaKernels;
        k->k[kPmHeader] = (const void*)compute_page_meta_header_kernel;
        k->k[kPmCopy] = (const void*)compute_page_meta_copy_kernel;
        k->k[kPmPlan] = (const void*)compute_decode_plan_kernel;
        k->stubs = true;
        k->file = "tq_page_metadata (in process)";
        return k;
    }();
    return *v;
}

}  // namespace

void compute_decode_plan(
    torch::Tensor indptr,
    torch::Tensor lpl,
    torch::Tensor plan,
    int batch_size,
    int page_size,
    int num_splits
) {
    tkv_aux::compute_decode_plan(page_meta_stubs(), indptr, lpl, plan, batch_size, page_size,
                                 num_splits);
}

void compute_page_metadata(
    torch::Tensor seq_lens,
    torch::Tensor block_table,
    torch::Tensor indptr,
    torch::Tensor indices,
    torch::Tensor lpl,
    int batch_size,
    int page_size,
    c10::optional<torch::Tensor> plan_opt,
    int num_splits
) {
    tkv_aux::compute_page_metadata(page_meta_stubs(), seq_lens, block_table, indptr, indices, lpl,
                                   batch_size, page_size, plan_opt, num_splits);
}
#endif
