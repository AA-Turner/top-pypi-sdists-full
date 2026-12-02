// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Sparse-indexer selection: masked top-k over per-row scores, emitted as
// addressable entry ids, and the paged indexer's fused score-select.
//
// Three kernels, one module:
//
// * tq_sparse_topk_kernel — the generic selection over a dense score matrix.
//   One CTA owns one row; the threshold comes from the radix descent in
//   _tkv_radix_select.cuh. A per-row live width bounds the columns a row
//   reads, and in index order a row whose live width does not exceed k is
//   non-binding: every live entry is kept, so it is emitted without a score
//   being read.
// * tq_sparse_index_plan_kernel — one step's per-token geometry, once per
//   step: every query token becomes one row of a decode-shaped sparse call
//   over its selected complete pages plus its trailing partial page, with the
//   CSR row starts, lengths and last-page lengths derived on device.
// * tq_sparse_index_score_kernel — per layer: gather each token's complete
//   pages' pooled keys through the block table, rotate them at the page's
//   position, score q.k over the index heads (ReLU, head weights, scale),
//   select the top k in index order and write the CSR page list directly. A
//   CTA scores one column tile for a group of tokens of one sequence on the
//   tensor cores; the last tile of a group to finish selects for the group.
//   Non-binding tokens are never scored.
//
// Built two ways (tkv/kernels/_devmod.py): device-only (-DTQ_DEVICE_ONLY, no
// torch) into a fatbin the once-per-torch launch pipeline (_tkv_aux_host.h,
// _tkv_aux_adapter.h) loads, and in process, where the same pipeline launches
// this unit's host stubs as the device-only build's reference
// (tests/kernels/test_aux_devmod_sass.py).
#ifndef TQ_DEVICE_ONLY
#include <torch/extension.h>
#endif
#include <cuda_bf16.h>
#include <cuda_fp16.h>
#include <cuda_runtime.h>
#include <mma.h>

#include "_tkv_aux_meta.h"
#include "_tkv_radix_select.cuh"
#include "_tkv_sparse_index_args.h"

// The fused score-select's tile: key columns per CTA, the widest index head,
// and the most (token, head) rows one CTA stages.
#define TQ_INDEX_COLS 64
#define TQ_INDEX_MAX_DIM 128
#define TQ_INDEX_MAX_ROWS 64
// Row padding of the staged tiles: keeps the wmma leading dimensions a
// multiple of 8 elements (16 bytes) and off a shared-memory bank stride.
#define TQ_INDEX_PAD 8
#define TQ_INDEX_ACC_LD (TQ_INDEX_COLS + 4)

namespace {

using tq_select::Entry;

// ── the generic top-k ──────────────────────────────────────────────────

struct DenseEntries {
    const float* srow;
    const bool* vrow;
    bool index_order;

    __device__ __forceinline__ Entry operator()(int i) const
    {
        const bool v = vrow == nullptr || vrow[i];
        Entry e;
        if (index_order) {
            // In index order a cleared bit removes the entry from the
            // competition altogether.
            e.ok = v;
            e.key = v ? tq_select::key_of(srow[i]) : 0u;
        } else {
            // In score order it competes at -inf and consumes a slot.
            e.ok = true;
            e.key = tq_select::key_of(v ? srow[i] : -INFINITY);
        }
        return e;
    }
};

__device__ __forceinline__ int row_live(const void* live, int is_i64, int row, int cap)
{
    if (live == nullptr) {
        return cap;
    }
    long long n = is_i64 ? ((const long long*)live)[row] : (long long)((const int*)live)[row];
    if (n < 0) {
        n = 0;
    }
    return n < cap ? (int)n : cap;
}

}  // namespace

__global__ __launch_bounds__(TQ_TOPK_THREADS) void tq_sparse_topk_kernel(TqTopkArgs a)
{
    extern __shared__ unsigned int tq_topk_smem[];
    unsigned int* hist = tq_topk_smem;
    unsigned long long* sel = (unsigned long long*)(tq_topk_smem + TQ_TOPK_MAX_BINS);
    __shared__ tq_select::Shared sh;
    __shared__ int s_written_gt;
    __shared__ int s_written_eq;
    __shared__ int s_stop;

    const int row = blockIdx.x;
    const float* srow = a.scores + (size_t)row * (size_t)a.score_stride;
    const bool* vrow = a.valid ? a.valid + (size_t)row * (size_t)a.valid_stride : nullptr;
    int64_t* orow = a.out + (size_t)row * (size_t)a.out_stride;
    const int n = row_live(a.live, a.live_is_i64, row, a.num_entries);
    const int k = a.k;

    if (a.index_order && vrow == nullptr && n <= k) {
        // Non-binding: every live entry is kept, and in index order that is
        // arange(n) whatever the scores are.
        for (int t = threadIdx.x; t < k; t += TQ_TOPK_THREADS) {
            orow[t] = t < n ? (int64_t)t + a.base : (int64_t)-1;
        }
        return;
    }

    const DenseEntries entries{srow, vrow, a.index_order != 0};
    const tq_select::Threshold th = tq_select::descend(entries, n, k, hist, sh);

    if (a.index_order) {
        const int64_t base = a.base;
        const int kept = tq_select::emit_index_order(
            entries, n, th, sh, [&](int rank, int i) { orow[rank] = (int64_t)i + base; });
        for (int t = kept + (int)threadIdx.x; t < k; t += TQ_TOPK_THREADS) {
            orow[t] = -1;
        }
        return;
    }

    // Score order: highest score first, lowest index first among equal ones.
    const int k_pow2 = a.k_pow2;
    for (int t = threadIdx.x; t < k_pow2; t += TQ_TOPK_THREADS) {
        sel[t] = 0ULL;
    }
    if (threadIdx.x == 0) {
        s_written_gt = 0;
        s_written_eq = 0;
    }
    __syncthreads();

    const int need = th.need;
    const int cnt_gt = th.cnt_gt;
    const int shift = th.shift;
    const unsigned int prefix = th.prefix;
    if (th.n_sel > 0) {
        for (int tile = 0; tile < n; tile += TQ_TOPK_THREADS) {
            const int i = tile + threadIdx.x;
            unsigned int key = 0u;
            int is_gt = 0;
            int is_eq = 0;
            if (i < n) {
                key = entries(i).key;
                const unsigned int hi = key >> shift;
                const unsigned int ph = prefix >> shift;
                is_gt = (hi > ph) ? 1 : 0;
                is_eq = (hi == ph) ? 1 : 0;
            }
            const unsigned long long packed = ((unsigned long long)key << 32)
                                              | (unsigned long long)(unsigned int)(~(unsigned int)i);
            // Entries above the threshold need no ordered slot — the sort
            // below is a total order over them — so an atomic bump is enough.
            // Entries AT it do: which of them is dropped is decided by index.
            if (is_gt) {
                const int slot = atomicAdd(&s_written_gt, 1);
                if (slot < cnt_gt) {
                    sel[slot] = packed;
                }
            }
            const tq_select::Scan se = tq_select::scan_pred(is_eq, sh.warp_counts);
            if (is_eq) {
                const int rank = s_written_eq + se.excl;
                if (rank < need) {
                    sel[cnt_gt + rank] = packed;
                }
            }
            __syncthreads();
            // The stop decision is taken by one thread between two barriers:
            // read concurrently it would mix in the next tile's atomics.
            if (threadIdx.x == 0) {
                s_written_eq += se.total;
                s_stop = (s_written_gt >= cnt_gt && s_written_eq >= need) ? 1 : 0;
            }
            __syncthreads();
            if (s_stop) {
                break;
            }
        }
    }

    // Descending bitonic sort over the packed (key, ~index) words. Unwritten
    // slots hold zero, which is below every real word because a real word
    // carries ~index >= 0x80000000 in its low half.
    __syncthreads();
    for (int span = 2; span <= k_pow2; span <<= 1) {
        for (int stride = span >> 1; stride > 0; stride >>= 1) {
            for (int idx = threadIdx.x; idx < k_pow2; idx += TQ_TOPK_THREADS) {
                const int partner = idx ^ stride;
                if (partner > idx) {
                    const unsigned long long x = sel[idx];
                    const unsigned long long y = sel[partner];
                    const bool swap = ((idx & span) == 0) ? (x < y) : (x > y);
                    if (swap) {
                        sel[idx] = y;
                        sel[partner] = x;
                    }
                }
            }
            __syncthreads();
        }
    }

    for (int t = threadIdx.x; t < k; t += TQ_TOPK_THREADS) {
        int64_t id = -1;
        if (t < th.n_sel) {
            const int i = (int)(~(unsigned int)(sel[t] & 0xFFFFFFFFull));
            const float v = (vrow == nullptr || vrow[i]) ? srow[i] : -INFINITY;
            if (isfinite(v)) {
                id = (int64_t)i + a.base;
            }
        }
        orow[t] = id;
    }
}

// ── the step plan ──────────────────────────────────────────────────────

namespace {

struct TokenGeom {
    int row;
    int local;
    int live;
    int tail;
};

__device__ __forceinline__ TokenGeom token_geom(const TqIndexPlanArgs& a, int t)
{
    // The batch row is the last one whose query span starts at or before t;
    // a padding token past the last span stays on the last row.
    int lo = 0;
    int hi = a.num_rows - 1;
    while (lo < hi) {
        const int mid = (lo + hi + 1) >> 1;
        if (a.cu_seqlens_q[mid] <= t) {
            lo = mid;
        } else {
            hi = mid - 1;
        }
    }
    TokenGeom g;
    g.row = lo;
    const int start = a.cu_seqlens_q[lo];
    const int qlen = a.cu_seqlens_q[lo + 1] - start;
    const int seq = a.seq_lens[lo];
    const int seq1 = seq > 1 ? seq : 1;
    g.local = t - start;
    int visible = seq - qlen + g.local + 1;
    visible = visible < 1 ? 1 : visible;
    visible = visible < seq1 ? visible : seq1;
    g.live = visible / a.page_size;
    g.tail = visible - g.live * a.page_size;
    return g;
}

}  // namespace

__global__ __launch_bounds__(TQ_TOPK_THREADS) void tq_sparse_index_plan_kernel(TqIndexPlanArgs a)
{
    __shared__ tq_select::Shared sh;
    __shared__ int s_carry[3];

    // A re-emitted selection keeps the columns it holds below the token's
    // live width, so its row length is a count only the selection knows.
    // Counted first, one token at a time across the CTA, into seq_lens_out.
    if (a.held != nullptr) {
        for (int t = 0; t < a.num_tokens; ++t) {
            const TokenGeom g = token_geom(a, t);
            const int64_t* h = a.held + (size_t)t * (size_t)a.held_stride;
            int c = 0;
            for (int j = threadIdx.x; j < a.k; j += TQ_TOPK_THREADS) {
                const int64_t id = h[j];
                c += (id >= 0 && id < (int64_t)g.live) ? 1 : 0;
            }
            const tq_select::Scan s = tq_select::scan_sum(c, sh.warp_sums);
            if (threadIdx.x == 0) {
                a.seq_lens_out[t] = s.total;
            }
        }
        __syncthreads();
    }

    if (threadIdx.x == 0) {
        s_carry[0] = 0;
        s_carry[1] = 0;
        s_carry[2] = 0;
        a.indptr[0] = 0;
        a.cu_seqlens_k[0] = 0;
    }
    __syncthreads();
    for (int chunk = 0; chunk < a.num_tokens; chunk += TQ_TOPK_THREADS) {
        const int t = chunk + threadIdx.x;
        int pages = 0;
        int seqv = 0;
        int starts = 0;
        TokenGeom g{0, 0, 0, 0};
        if (t < a.num_tokens) {
            g = token_geom(a, t);
            const int kept = a.held != nullptr ? a.seq_lens_out[t]
                                               : (g.live < a.k ? g.live : a.k);
            pages = kept + (g.tail > 0 ? 1 : 0);
            seqv = kept * a.page_size + g.tail;
            starts = (g.local % a.group) == 0 ? 1 : 0;
        }
        const int c0 = s_carry[0];
        const int c1 = s_carry[1];
        const int c2 = s_carry[2];
        const tq_select::Scan sp = tq_select::scan_sum(pages, sh.warp_sums);
        const tq_select::Scan ss = tq_select::scan_sum(seqv, sh.warp_sums);
        const tq_select::Scan sg = tq_select::scan_sum(starts, sh.warp_sums);
        if (t < a.num_tokens) {
            a.row_of[t] = g.row;
            a.live[t] = g.live;
            a.tail[t] = g.tail;
            a.seq_lens_out[t] = seqv;
            a.last_page_len[t] = g.tail > 0 ? g.tail : a.page_size;
            a.indptr[t + 1] = c0 + sp.excl + pages;
            a.cu_seqlens_k[t + 1] = c1 + ss.excl + seqv;
            if (starts && c2 + sg.excl < a.max_groups) {
                a.group_start[c2 + sg.excl] = t;
            }
        }
        __syncthreads();
        if (threadIdx.x == 0) {
            s_carry[0] = c0 + sp.total;
            s_carry[1] = c1 + ss.total;
            s_carry[2] = c2 + sg.total;
        }
        __syncthreads();
    }
    for (int gi = s_carry[2] + (int)threadIdx.x; gi < a.max_groups; gi += TQ_TOPK_THREADS) {
        a.group_start[gi] = -1;
    }
}

// ── the fused score-select ─────────────────────────────────────────────

namespace {

__device__ __forceinline__ float load_q(const TqIndexScoreArgs& a, size_t idx)
{
    if (a.q_dtype == 1) {
        return __bfloat162float(((const __nv_bfloat16*)a.q)[idx]);
    }
    if (a.q_dtype == 2) {
        return __half2float(((const __half*)a.q)[idx]);
    }
    return ((const float*)a.q)[idx];
}

__device__ __forceinline__ float load_rope(const void* p, int is_bf16, size_t idx)
{
    return is_bf16 ? __bfloat162float(((const __nv_bfloat16*)p)[idx]) : ((const float*)p)[idx];
}

// Scores the selection reads were written by other CTAs of the launch: read
// through L2, past a stale L1 line.
struct ScratchEntries {
    const float* srow;

    __device__ __forceinline__ Entry operator()(int i) const
    {
        Entry e;
        e.ok = true;
        e.key = tq_select::key_of(__ldcg(srow + i));
        return e;
    }
};

// A token's live width as the table it is scored against holds it. The plan
// counts a row's columns from its sequence length alone, so a caller can hand
// a table narrower than that (a capture scaffold whose rows span the whole KV
// pool, scored against a table cut to the columns a served row reaches). The
// columns past the table do not exist: they are never scored, never tiled,
// and a page the plan still reserves for them reads the table's last column.
// Tiling past the table would leave the group's tile count unfinished, and
// the counter it is kept in persists into every later step.
__device__ __forceinline__ int table_live(const TqIndexScoreArgs& a, int t)
{
    const int lv = a.live[t];
    return lv < a.width ? lv : a.width;
}

__device__ __forceinline__ int table_col(const TqIndexScoreArgs& a, int col)
{
    return col < a.width ? col : a.width - 1;
}

struct PageEmitter {
    const TqIndexScoreArgs* a;
    int t;
    int row;

    __device__ __forceinline__ void operator()(int rank, int col) const
    {
        if (a->ids_out != nullptr) {
            a->ids_out[(size_t)t * (size_t)a->ids_out_s0 + rank] = col;
        }
        if (a->indices != nullptr) {
            const int page =
                a->block_table[(size_t)row * (size_t)a->bt_s0 + table_col(*a, col)];
            a->indices[a->indptr[t] + rank] = page;
            if (a->bt_out != nullptr) {
                a->bt_out[(size_t)t * (size_t)a->bt_out_s0 + rank] = page;
            }
        }
    }
};

// After `kept` selected columns: pad the ids, then append the trailing
// partial page and pad the per-token table with the row's first page.
__device__ void finish_token(const TqIndexScoreArgs& a, int t, int row, int kept)
{
    if (a.ids_out != nullptr) {
        for (int j = kept + (int)threadIdx.x; j < a.k; j += TQ_TOPK_THREADS) {
            a.ids_out[(size_t)t * (size_t)a.ids_out_s0 + j] = -1;
        }
    }
    if (a.indices == nullptr) {
        return;
    }
    const int* brow = a.block_table + (size_t)row * (size_t)a.bt_s0;
    const bool has_tail = a.tail[t] > 0;
    if (has_tail && threadIdx.x == 0) {
        const int page = brow[table_col(a, a.live[t])];
        a.indices[a.indptr[t] + kept] = page;
        if (a.bt_out != nullptr) {
            a.bt_out[(size_t)t * (size_t)a.bt_out_s0 + kept] = page;
        }
    }
    if (a.bt_out != nullptr) {
        const int first = brow[0];
        for (int j = kept + (has_tail ? 1 : 0) + (int)threadIdx.x; j <= a.k;
             j += TQ_TOPK_THREADS) {
            a.bt_out[(size_t)t * (size_t)a.bt_out_s0 + j] = first;
        }
    }
}

// Re-emit a held selection: its columns below the token's live width, in the
// order it holds them.
__device__ void emit_held(const TqIndexScoreArgs& a, int t, int row, tq_select::Shared& sh)
{
    const int64_t* h = a.ids_in + (size_t)t * (size_t)a.ids_in_s0;
    const int live = a.live[t];
    const PageEmitter emit{&a, t, row};
    int carry = 0;
    for (int tile = 0; tile < a.k; tile += TQ_TOPK_THREADS) {
        const int j = tile + threadIdx.x;
        int64_t id = -1;
        if (j < a.k) {
            id = h[j];
        }
        const int take = (id >= 0 && id < (int64_t)live) ? 1 : 0;
        const tq_select::Scan s = tq_select::scan_pred(take, sh.warp_counts);
        if (take) {
            emit(carry + s.excl, (int)id);
        }
        carry += s.total;
    }
    __syncthreads();
    finish_token(a, t, row, carry);
}

// Every live column, as many as the plan reserved: min(live, k).
__device__ void emit_all_live(const TqIndexScoreArgs& a, int t, int row)
{
    const int live = a.live[t];
    const int kept = live < a.k ? live : a.k;
    const PageEmitter emit{&a, t, row};
    for (int j = threadIdx.x; j < kept; j += TQ_TOPK_THREADS) {
        emit(j, j);
    }
    __syncthreads();
    finish_token(a, t, row, kept);
}

// RoPE (NeoX halves) of element d of a vector whose element e is `at(e)`.
template <class At>
__device__ __forceinline__ float rotate(At at, int d, int rot, const void* cos, const void* sin,
                                        int is_bf16, size_t base)
{
    const float x = at(d);
    if (cos == nullptr || d >= rot) {
        return x;
    }
    const int half = rot >> 1;
    const float other = d < half ? -at(d + half) : at(d - half);
    return x * load_rope(cos, is_bf16, base + d) + other * load_rope(sin, is_bf16, base + d);
}

}  // namespace

// Four resident CTAs is the spill gate's occupancy floor. Naming it lets ptxas spend
// the registers that floor leaves; without it sm_86/sm_89 spill this kernel at 40.
__global__ __launch_bounds__(TQ_TOPK_THREADS, 4) void tq_sparse_index_score_kernel(TqIndexScoreArgs a)
{
    extern __shared__ __align__(128) unsigned char tq_index_smem[];
    __shared__ tq_select::Shared sh;
    __shared__ int s_last;

    const int g = blockIdx.x;
    const int c = blockIdx.y;
    const int start = a.group_start[g];
    if (start < 0) {
        return;
    }
    const int row = a.row_of[start];
    int n_tok = 0;
    int max_live = 0;
    for (int t = start; t < a.num_tokens && t < start + a.group && a.row_of[t] == row; ++t) {
        ++n_tok;
        const int lv = table_live(a, t);
        if (lv > a.k && lv > max_live) {
            max_live = lv;
        }
    }

    if (a.ids_in != nullptr) {
        if (c == 0) {
            for (int j = 0; j < n_tok; ++j) {
                emit_held(a, start + j, row, sh);
            }
        }
        return;
    }
    if (c == 0) {
        for (int j = 0; j < n_tok; ++j) {
            if (table_live(a, start + j) <= a.k) {
                emit_all_live(a, start + j, row);
            }
        }
    }
    const int tiles = (max_live + TQ_INDEX_COLS - 1) / TQ_INDEX_COLS;
    if (c >= tiles) {
        return;
    }

#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 800
    using namespace nvcuda;
    const int H = a.heads;
    const int D = a.dim;
    const int ld = D + TQ_INDEX_PAD;
    const int rows = n_tok * H;
    const int rows_pad = (rows + 15) & ~15;
    __nv_bfloat16* qs = (__nv_bfloat16*)tq_index_smem;
    __nv_bfloat16* ks = qs + (size_t)rows_pad * ld;
    float* acc_s = (float*)tq_index_smem;

    // Stage the group's queries, rotated, as bf16 rows (token, head).
    for (int idx = threadIdx.x; idx < rows_pad * D; idx += TQ_TOPK_THREADS) {
        const int r = idx / D;
        const int d = idx - r * D;
        float x = 0.f;
        if (r < rows) {
            const int j = r / H;
            const int h = r - j * H;
            const int t = start + j;
            const size_t qb = (size_t)t * (size_t)a.q_s0 + (size_t)h * (size_t)a.q_s1;
            const size_t pos =
                a.q_pos == nullptr ? (size_t)t
                : a.q_pos_is_i64   ? (size_t)((const int64_t*)a.q_pos)[t]
                                   : (size_t)((const int*)a.q_pos)[t];
            x = rotate([&](int e) { return load_q(a, qb + e); }, d, a.rot, a.q_cos, a.q_sin,
                       a.rope_is_bf16, pos * (size_t)a.qr_s0);
        }
        qs[(size_t)r * ld + d] = __float2bfloat16(x);
    }
    // Stage this tile's keys, rotated at their column's position.
    const __nv_bfloat16* keys = (const __nv_bfloat16*)a.keys;
    const int* brow = a.block_table + (size_t)row * (size_t)a.bt_s0;
    for (int idx = threadIdx.x; idx < TQ_INDEX_COLS * D; idx += TQ_TOPK_THREADS) {
        const int n = idx / D;
        const int d = idx - n * D;
        const int w = c * TQ_INDEX_COLS + n;
        float x = 0.f;
        if (w < max_live) {
            int page = brow[w];
            page = page < 0 ? 0 : (page >= a.num_pages ? a.num_pages - 1 : page);
            const size_t kb = (size_t)page * (size_t)a.key_s0;
            x = rotate([&](int e) { return __bfloat162float(keys[kb + e]); }, d, a.rot, a.key_cos,
                       a.key_sin, a.rope_is_bf16,
                       (size_t)row * (size_t)a.kr_s0 + (size_t)w * (size_t)a.kr_s1);
        }
        ks[(size_t)n * ld + d] = __float2bfloat16(x);
    }
    __syncthreads();

    // (rows_pad x D) . (D x 64) on the tensor cores, fp32 accumulation.
    constexpr int kNTiles = TQ_INDEX_COLS / 16;
    constexpr int kPerWarp = (TQ_INDEX_MAX_ROWS / 16) * kNTiles / TQ_TOPK_WARPS > 0
                                 ? (TQ_INDEX_MAX_ROWS / 16) * kNTiles / TQ_TOPK_WARPS
                                 : 1;
    const int m_tiles = rows_pad / 16;
    const int warp = threadIdx.x >> 5;
    wmma::fragment<wmma::accumulator, 16, 16, 16, float> acc[kPerWarp];
    for (int s = 0; s < kPerWarp; ++s) {
        const int f = warp + s * TQ_TOPK_WARPS;
        if (f >= m_tiles * kNTiles) {
            continue;
        }
        const int m = f / kNTiles;
        const int nt = f - m * kNTiles;
        wmma::fill_fragment(acc[s], 0.f);
        for (int kk = 0; kk < D; kk += 16) {
            wmma::fragment<wmma::matrix_a, 16, 16, 16, __nv_bfloat16, wmma::row_major> fa;
            wmma::fragment<wmma::matrix_b, 16, 16, 16, __nv_bfloat16, wmma::col_major> fb;
            wmma::load_matrix_sync(fa, qs + (size_t)m * 16 * ld + kk, ld);
            wmma::load_matrix_sync(fb, ks + (size_t)nt * 16 * ld + kk, ld);
            wmma::mma_sync(acc[s], fa, fb, acc[s]);
        }
    }
    // The accumulator tile reuses the staged operands' space.
    __syncthreads();
    for (int s = 0; s < kPerWarp; ++s) {
        const int f = warp + s * TQ_TOPK_WARPS;
        if (f >= m_tiles * kNTiles) {
            continue;
        }
        const int m = f / kNTiles;
        const int nt = f - m * kNTiles;
        wmma::store_matrix_sync(acc_s + (size_t)m * 16 * TQ_INDEX_ACC_LD + nt * 16, acc[s],
                                TQ_INDEX_ACC_LD, wmma::mem_row_major);
    }
    __syncthreads();

    // ReLU, head weights, head sum (ascending head order), scale.
    for (int idx = threadIdx.x; idx < n_tok * TQ_INDEX_COLS; idx += TQ_TOPK_THREADS) {
        const int j = idx / TQ_INDEX_COLS;
        const int n = idx - j * TQ_INDEX_COLS;
        const int t = start + j;
        const int w = c * TQ_INDEX_COLS + n;
        const int lv = table_live(a, t);
        if (lv <= a.k || w >= lv) {
            continue;
        }
        float sum = 0.f;
        for (int h = 0; h < H; ++h) {
            float v = acc_s[(size_t)(j * H + h) * TQ_INDEX_ACC_LD + n];
            v = v > 0.f ? v : 0.f;
            if (a.head_weights != nullptr) {
                v *= a.head_weights[(size_t)t * (size_t)a.hw_s0 + h];
            }
            sum += v;
        }
        a.scores[(size_t)t * (size_t)a.sc_s0 + w] = sum * a.scale;
    }

    // Last tile of the group to finish selects for it.
    __threadfence();
    __syncthreads();
    if (threadIdx.x == 0) {
        const int ticket = atomicAdd(&a.counters[g], 1);
        s_last = ticket == tiles - 1 ? 1 : 0;
        if (s_last) {
            a.counters[g] = 0;
        }
    }
    __syncthreads();
    if (!s_last) {
        return;
    }
    __threadfence();
    unsigned int* hist = (unsigned int*)tq_index_smem;
    for (int j = 0; j < n_tok; ++j) {
        const int t = start + j;
        const int lv = table_live(a, t);
        if (lv <= a.k) {
            continue;
        }
        const ScratchEntries entries{a.scores + (size_t)t * (size_t)a.sc_s0};
        const tq_select::Threshold th = tq_select::descend(entries, lv, a.k, hist, sh);
        const int kept =
            tq_select::emit_index_order(entries, lv, th, sh, PageEmitter{&a, t, row});
        __syncthreads();
        finish_token(a, t, row, kept);
        __syncthreads();
    }
#else
    __trap();
#endif
}

#ifdef TQ_DEVICE_ONLY
// The constants ride in the fatbin as the template arguments of this empty,
// never-launched kernel; the host reads them off its name.
template <int... V>
__global__ void tkv_sparse_topk_meta_kernel() {}
constexpr TkvTopkMeta kTkvTopkMeta{TKV_AUX_META_ABI, TQ_TOPK_THREADS,  TQ_TOPK_MAX_BINS,
                                   TQ_INDEX_COLS,    TQ_INDEX_MAX_DIM, TQ_INDEX_MAX_ROWS};
#define TKV_AUX_META_ARG(name) kTkvTopkMeta.name,
template __global__ void tkv_sparse_topk_meta_kernel<TKV_TOPK_META_FIELDS(TKV_AUX_META_ARG) TKV_AUX_META_END>();
#undef TKV_AUX_META_ARG

// Taking the kernels' addresses instantiates them, as the in-process launch does.
[[maybe_unused]] static const void* const tkv_sparse_topk_kernel_table[] = {
    (const void*)tq_sparse_topk_kernel, (const void*)tq_sparse_index_plan_kernel,
    (const void*)tq_sparse_index_score_kernel};
#else
#include "_tkv_aux_host.h"

namespace {
const tkv_aux::TopkVariant& in_process_topk()
{
    static const tkv_aux::TopkVariant* v = [] {
        auto* t = new tkv_aux::TopkVariant;
        t->k[kTopkSelect] = (const void*)tq_sparse_topk_kernel;
        t->k[kTopkIndexPlan] = (const void*)tq_sparse_index_plan_kernel;
        t->k[kTopkIndexScore] = (const void*)tq_sparse_index_score_kernel;
        t->stubs = true;
        t->m = TkvTopkMeta{TKV_AUX_META_ABI, TQ_TOPK_THREADS,  TQ_TOPK_MAX_BINS,
                           TQ_INDEX_COLS,    TQ_INDEX_MAX_DIM, TQ_INDEX_MAX_ROWS};
        t->file = "tkv_sparse_topk (in process)";
        return t;
    }();
    return *v;
}
}  // namespace

torch::Tensor tq_sparse_topk_ids(torch::Tensor scores, c10::optional<torch::Tensor> valid,
                                 int64_t k, int64_t base, c10::optional<torch::Tensor> live,
                                 bool index_order, c10::optional<torch::Tensor> out)
{
    return tkv_aux::sparse_topk_ids(in_process_topk(), scores, valid, k, base, live, index_order,
                                    out);
}

void tq_sparse_index_plan(torch::Tensor cu_seqlens_q, torch::Tensor seq_lens,
                          c10::optional<torch::Tensor> held, std::vector<torch::Tensor> outs,
                          int64_t num_tokens, int64_t page_size, int64_t k, int64_t group)
{
    tkv_aux::sparse_index_plan(in_process_topk(), cu_seqlens_q, seq_lens, held, outs, num_tokens,
                               page_size, k, group);
}

void tq_sparse_index_score(std::vector<c10::optional<torch::Tensor>> tensors,
                           std::vector<double> floats, std::vector<int64_t> ints)
{
    tkv_aux::sparse_index_score(in_process_topk(), tensors, floats, ints);
}
#endif
