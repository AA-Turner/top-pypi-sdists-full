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
//   select the top k in index order and write the CSR page list directly.
//   One CTA owns one chunk of a group's columns: it stages the group's
//   queries once, scores its chunk tile by tile on the tensor cores and
//   streams the scores through a fixed slot per token that keeps only what
//   can still reach the top k, so no score row is written whole and the
//   workspace does not grow with the context. A split group's last chunk to
//   finish merges the chunks' survivors.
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
#include <cuda_fp8.h>
#include <cuda_runtime.h>
#include <mma.h>

#include "_tkv_aux_meta.h"
#include "_tkv_pdl.cuh"
#include "_tkv_radix_select.cuh"
#include "_tkv_sparse_index_args.h"
#include "_turbo_attn_mma_core.cuh"
#include "cuda/include/tkv/tq_had_warp.cuh"

// The fused score-select's tile: key columns per CTA, the widest index head,
// and the most (token, head) rows one CTA stages.
#define TQ_INDEX_COLS 64
#define TQ_INDEX_MAX_DIM 128
#define TQ_INDEX_MAX_ROWS 64
// Row padding of the staged tiles: keeps the wmma leading dimensions a
// multiple of 8 elements (16 bytes) and off a shared-memory bank stride.
#define TQ_INDEX_PAD 8
#define TQ_INDEX_ACC_LD (TQ_INDEX_COLS + 4)
// Resident CTAs per SM the fused score-select's registers are held to.
#define TQ_INDEX_MIN_CTAS 2

namespace {

using tq_select::Entry;

// ── the generic top-k ──────────────────────────────────────────────────

struct DenseEntries {
    const float* srow;
    const bool* vrow;
    bool index_order;

    // A mask clears entries in runs, and in score order a cleared entry
    // competes at -inf: either way many share one bin.
    static constexpr bool kCollapses = true;

    struct Raw {
        float s;
        bool v;
    };

    __device__ __forceinline__ Raw fetch(int i) const
    {
        Raw r;
        r.s = srow[i];
        r.v = vrow == nullptr || vrow[i];
        return r;
    }

    __device__ __forceinline__ Entry decode(Raw r, int) const
    {
        Entry e;
        if (index_order) {
            // In index order a cleared bit removes the entry from the
            // competition altogether.
            e.ok = r.v;
            e.key = r.v ? tq_select::key_of(r.s) : 0u;
        } else {
            // In score order it competes at -inf and consumes a slot.
            e.ok = true;
            e.key = tq_select::key_of(r.v ? r.s : -INFINITY);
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
            entries, n, th, sh,
            [&](int rank, int i, unsigned int) { orow[rank] = (int64_t)i + base; });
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
                key = entries.decode(entries.fetch(i), i).key;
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

    // Live columns only: every one holds a score.
    static constexpr bool kCollapses = false;
    using Raw = float;

    __device__ __forceinline__ float fetch(int i) const { return __ldcg(srow + i); }

    __device__ __forceinline__ Entry decode(float v, int) const
    {
        Entry e;
        e.ok = true;
        e.key = tq_select::key_of(v);
        return e;
    }
};

// A chunk's candidates: radix keys its CTA wrote into its own slot. Read
// through L2: the merge reads slots other CTAs of the launch wrote.
struct CandEntries {
    const unsigned int* keys;

    // Live candidates only: every one competes.
    static constexpr bool kCollapses = false;
    using Raw = unsigned int;

    __device__ __forceinline__ unsigned int fetch(int i) const { return __ldcg(keys + i); }

    __device__ __forceinline__ Entry decode(unsigned int key, int) const
    {
        Entry e;
        e.ok = true;
        e.key = key;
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

// The block-table column token t's column w names: itself, or through the
// token's column map.
__device__ __forceinline__ int map_col(const TqIndexScoreArgs& a, int t, int w)
{
    if (a.col_map == nullptr) {
        return w;
    }
    const int b = w / a.map_block;
    return __ldg(a.col_map + (size_t)t * (size_t)a.cm_s0 + b) * a.map_block + (w - b * a.map_block);
}

// Units over `lv` live columns: what a token selects among.
__device__ __forceinline__ int units_of(const TqIndexScoreArgs& a, int lv)
{
    return a.unit == 1 ? lv : (lv + a.unit - 1) / a.unit;
}

__device__ __forceinline__ int sel_live(const TqIndexScoreArgs& a, int t)
{
    return units_of(a, table_live(a, t));
}

struct PageEmitter {
    const TqIndexScoreArgs* a;
    int t;
    int row;

    __device__ __forceinline__ void operator()(int rank, int col, unsigned int = 0u) const
    {
        col = map_col(*a, t, col);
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
    const int live = units_of(a, a.live[t]);
    const int kept = live < a.k ? live : a.k;
    const PageEmitter emit{&a, t, row};
    for (int j = threadIdx.x; j < kept; j += TQ_TOPK_THREADS) {
        emit(j, j);
    }
    __syncthreads();
    finish_token(a, t, row, kept);
}

// A group's columns split into chunks of whole tiles when its tiles fill at
// least two waves of the CTAs the device holds at once (`resident`) and its
// row holds at least TQ_INDEX_SPLIT_ROWS_PER_K * k columns. The last tile of
// each chunk selects the chunk's top k while a later wave still scores, and
// the last chunk selects over the chunks' survivors. Within one wave every
// tile of the group finishes together, nothing overlaps the chunks'
// selections, and the split only adds the merge's stage. Past that, the
// split's critical path (a chunk's select and the merge, sqrt(live * k)
// entries each) must undercut one CTA's select over the whole row by the
// merge's own handoff: a second ticket and the survivors' round trip through
// global memory, which scale with k. On the RTX 4090 (128 SMs) and the RTX
// 4000 Ada (48 SMs) alike the split trails up to 20 k, is within a few per
// cent at 24 k to 28 k and leads from 32 k (k = 2048).
//
// Every entry of the row's top k is in its chunk's top k under the same order
// (score, then lowest index). A chunk of n columns and the merge over c
// chunks' k survivors each cost passes over their entries, n + c * k with
// c = live / n, least at n = sqrt(live * k); a chunk holds at least 2k
// columns, the room its survivors' keys and columns are written back into.
// Tiles per chunk; `tiles` when unsplit.
#define TQ_INDEX_SPLIT_ROWS_PER_K 32
__device__ __forceinline__ int chunk_tiles(int max_live, int k, int max_chunks, int tiles,
                                           int resident)
{
    // A chunk's survivors' columns wait in the histogram's shared memory.
    if (max_chunks < 2 || k > TQ_TOPK_MAX_BINS || tiles < 2 * resident ||
        max_live < TQ_INDEX_SPLIT_ROWS_PER_K * k) {
        return tiles;
    }
    float span = sqrtf((float)max_live * (float)k);
    span = fmaxf(span, 2.f * (float)k);
    span = fmaxf(span, (float)((max_live + max_chunks - 1) / max_chunks));
    const int ct = ((int)ceilf(span) + TQ_INDEX_COLS - 1) / TQ_INDEX_COLS;
    return ct < tiles ? ct : tiles;
}

// One chunk's columns of one token: [start, start + n).
struct ChunkSpan {
    int start;
    int n;
};

__device__ __forceinline__ ChunkSpan chunk_span(int chunk, int span, int live)
{
    ChunkSpan s;
    s.start = chunk * span;
    const int end = s.start + span < live ? s.start + span : live;
    s.n = end > s.start ? end - s.start : 0;
    return s;
}

// A chunk of at least 2k columns keeps its top k: their keys, as scores, at
// its first k columns and their columns at the next k. A narrower chunk keeps
// every column in place.
__device__ __forceinline__ bool chunk_selects(int n, int k)
{
    return n >= 2 * k;
}

// The merge's entries: slot r < 2k of chunk c is the chunk's r-th survivor.
struct MergeEntries {
    const float* srow;
    int span;
    int live;
    int k;

    // Empty slots of a chunk compete with nothing, so no bin collapses.
    static constexpr bool kCollapses = false;
    using Raw = float;

    __device__ __forceinline__ int kept(int v, int& r, int& start) const
    {
        const int c = v / (2 * k);
        r = v - c * 2 * k;
        const ChunkSpan cs = chunk_span(c, span, live);
        start = cs.start;
        return chunk_selects(cs.n, k) ? k : cs.n;
    }

    __device__ __forceinline__ float fetch(int v) const
    {
        int r;
        int start;
        const int n = kept(v, r, start);
        return r < n ? __ldcg(srow + start + r) : 0.f;
    }

    __device__ __forceinline__ Entry decode(float x, int v) const
    {
        int r;
        int start;
        const int n = kept(v, r, start);
        Entry e;
        e.ok = r < n;
        e.key = e.ok ? tq_select::key_of(x) : 0u;
        return e;
    }

    __device__ __forceinline__ int column(int v) const
    {
        const int c = v / (2 * k);
        const int r = v - c * 2 * k;
        const ChunkSpan cs = chunk_span(c, span, live);
        if (chunk_selects(cs.n, k)) {
            return __ldcg((const int*)srow + cs.start + k + r);
        }
        return cs.start + r;
    }
};

// ── streaming selection ────────────────────────────────────────────────
//
// A CTA owns one chunk of a group's columns and streams it tile by tile. Each
// token of the group keeps a slot of `cand_cap` candidates in the workspace:
// the radix key of the score and the column, appended in column order. Before
// the first compaction every scored column is a candidate. When a tile could
// overflow the slot the slot is compacted to its top k (the same descent and
// index-order emission as every other selection here), and the k-th key
// becomes the token's threshold: from then on a column is appended only when
// its key is above it. That rule is exact under the selection's order (score,
// then lowest index). The slot already holds k entries at or above the
// threshold, all at lower columns, so a later entry at or below it can never
// displace one. Survivors are emitted in index order, so a slot stays in
// column order through every compaction.
//
// A row's scores therefore never leave the CTA in full: what reaches memory
// is the candidates, about k * (1 + ln(span / k)) of them for a chunk of
// `span` columns, and the slot's size is fixed by k alone. Unsplit, the
// chunk's final selection is the token's; split, every chunk compacts to its
// top k and the group's last chunk to finish selects over the chunks'
// survivors, chunk by chunk, which is column order again.

// Words of one (token, chunk) slot: keys, columns, count.
__device__ __forceinline__ size_t slot_words(int cap) { return 2 * (size_t)cap + 1; }

__device__ __forceinline__ unsigned int* slot_of(const TqIndexScoreArgs& a, int t, int chunk)
{
    return a.cand + ((size_t)t * (size_t)a.n_chunks + (size_t)chunk) * slot_words(a.cand_cap);
}

// Tiles per chunk: the group's tiles spread over the launch's chunks, none
// narrower than kIndexMinChunkPerK * k columns.
__device__ __forceinline__ int stream_chunk_tiles(int tiles, int k, int n_chunks)
{
    const int floor_tiles = (kIndexMinChunkPerK * k + TQ_INDEX_COLS - 1) / TQ_INDEX_COLS;
    const int even = (tiles + n_chunks - 1) / n_chunks;
    const int ct = even > floor_tiles ? even : floor_tiles;
    return ct < tiles ? ct : tiles;
}

// The streamed merge's entries: slot r < k of chunk c is the chunk's r-th survivor.
struct StreamMergeEntries {
    const TqIndexScoreArgs* a;
    int t;
    int k;

    // Empty slots compete with nothing, so no bin collapses.
    static constexpr bool kCollapses = false;
    using Raw = unsigned int;

    __device__ __forceinline__ const unsigned int* slot(int v, int& r) const
    {
        const int c = v / k;
        r = v - c * k;
        return slot_of(*a, t, c);
    }

    __device__ __forceinline__ unsigned int fetch(int v) const
    {
        int r;
        const unsigned int* s = slot(v, r);
        return r < (int)__ldcg(s + 2 * a->cand_cap) ? __ldcg(s + r) : 0u;
    }

    __device__ __forceinline__ Entry decode(unsigned int key, int v) const
    {
        int r;
        const unsigned int* s = slot(v, r);
        Entry e;
        e.ok = r < (int)__ldcg(s + 2 * a->cand_cap);
        e.key = e.ok ? key : 0u;
        return e;
    }

    __device__ __forceinline__ int column(int v) const
    {
        int r;
        const unsigned int* s = slot(v, r);
        return (int)__ldcg(s + a->cand_cap + r);
    }
};

// Compact one slot of `n` candidates to its top k in place, in column order.
// The survivors' columns wait in the histogram's shared memory once the
// threshold is known. Returns the survivors' lowest key (the new threshold).
__device__ __noinline__ unsigned int compact_slot(unsigned int* slot, int cap, int n, int k, unsigned int* hist,
                                     tq_select::Shared& sh, unsigned int* s_min)
{
    const CandEntries entries{slot};
    const tq_select::Threshold th = tq_select::descend(entries, n, k, hist, sh);
    if (threadIdx.x == 0) {
        *s_min = 0xFFFFFFFFu;
    }
    __syncthreads();
    int* held = (int*)hist;
    const unsigned int* cols = slot + cap;
    const int kept = tq_select::emit_index_order(entries, n, th, sh,
                                                 [&](int rank, int i, unsigned int key) {
                                                     slot[rank] = key;
                                                     held[rank] = (int)__ldcg(cols + i);
                                                     atomicMin(s_min, key);
                                                 });
    __syncthreads();
    for (int r = threadIdx.x; r < kept; r += TQ_TOPK_THREADS) {
        slot[cap + r] = (unsigned int)held[r];
    }
    __syncthreads();
    return *s_min;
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

// Elements [2i, 2i + 2) of an 8-element run of a bf16 or fp32 RoPE table:
// a bf16 run is held as one 16-byte word, an fp32 one read a pair at a time.
__device__ __forceinline__ float2 rope_pair(const void* p, int is_bf16, size_t idx, uint4 run, int i)
{
    if (is_bf16) {
        return __bfloat1622float2(((const __nv_bfloat162*)&run)[i]);
    }
    return __ldg((const float2*)((const float*)p + idx) + i);
}

// The key RoPE computed instead of read (TqIndexScoreArgs::key_freq): the
// angle is the fp32 product position * inv_freq, rounded once as a table built
// by torch.outer(t, inv_freq) rounds it, and its cosine and sine are rounded
// to the table's dtype. The reduction to [-pi/4, pi/4] subtracts k * pi/2 in
// three fp32 parts, the first as an exact product (x - h is exact by Sterbenz,
// the fma recovers k * p1 - h), so it stays within ~3e-9 rad up to angles of
// 2^21 with no fp64; the polynomials are the single-precision minimax pair. The
// build's --use_fast_math does not reach them: no libm call is made.
__device__ __forceinline__ void key_sincos(float x, float& c, float& s)
{
    const float k = rintf(x * 0.636619772367581343f);
    // Explicitly rounded: contracting x - k * p1 into one fma would count
    // the product's rounding error twice.
    const float h = __fmul_rn(k, 1.5707963705062866f);
    float r = __fsub_rn(__fsub_rn(x, h), fmaf(k, 1.5707963705062866f, -h));
    r = fmaf(k, 4.371138828673793e-08f, r);
    r = fmaf(k, 1.7151245100058819e-15f, r);
    const float r2 = r * r;
    const float sp = fmaf(fmaf(fmaf(-1.9515295891e-4f, r2, 8.3321608736e-3f), r2, -1.6666654611e-1f),
                          r2 * r, r);
    const float cp = fmaf(fmaf(fmaf(fmaf(2.443315711809948e-5f, r2, -1.388731625493765e-3f), r2,
                                     4.166664568298827e-2f),
                                r2, -0.5f),
                           r2, 1.f);
    const int q = ((int)k) & 3;
    const float s0 = (q & 1) ? cp : sp;
    const float c0 = (q & 1) ? sp : cp;
    s = (q & 2) ? -s0 : s0;
    c = ((q + 1) & 2) ? -c0 : c0;
}

// cos / sin of key column `w` at rotary channel `d`, as the table would hold them.
__device__ __forceinline__ void key_rope_at(const TqIndexScoreArgs& a, int w, int d, float& c,
                                            float& s)
{
    const int half = a.rot >> 1;
    const float f = __ldg(a.key_freq + (d < half ? d : d - half));
    key_sincos(__fmul_rn((float)(w * a.key_pos_stride), f), c, s);
    if (a.rope_is_bf16) {
        c = __bfloat162float(__float2bfloat16(c));
        s = __bfloat162float(__float2bfloat16(s));
    }
}

// Key elements [d0, d0 + 8) of the page at `kb`, rotated as rotate() does,
// with 16-byte loads; the host vouches for the alignment (TqIndexScoreArgs::vec8).
// The runs stay packed and are widened a pair at a time, which keeps the
// staging inside the kernel's register budget.
__device__ __forceinline__ uint4 rotated_key8(const TqIndexScoreArgs& a, const __nv_bfloat16* keys,
                                              size_t kb, int d0, size_t rope_base, int w)
{
    uint4 xu = __ldg((const uint4*)(keys + kb + d0));
    if ((a.key_cos == nullptr && a.key_freq == nullptr) || d0 >= a.rot) {
        return xu;
    }
    const int half = a.rot >> 1;
    const uint4 ou = __ldg((const uint4*)(keys + kb + (d0 < half ? d0 + half : d0 - half)));
    if (a.key_freq != nullptr) {
        const float sign = d0 < half ? -1.f : 1.f;
        __nv_bfloat162* xh = (__nv_bfloat162*)&xu;
        const __nv_bfloat162* oh = (const __nv_bfloat162*)&ou;
#pragma unroll
        for (int i = 0; i < 4; ++i) {
            const float2 x = __bfloat1622float2(xh[i]);
            const float2 o = __bfloat1622float2(oh[i]);
            float c0, s0, c1, s1;
            key_rope_at(a, w, d0 + 2 * i, c0, s0);
            key_rope_at(a, w, d0 + 2 * i + 1, c1, s1);
            xh[i] = __floats2bfloat162_rn(x.x * c0 + sign * o.x * s0, x.y * c1 + sign * o.y * s1);
        }
        return xu;
    }
    const size_t idx = rope_base + d0;
    uint4 cu = make_uint4(0u, 0u, 0u, 0u);
    uint4 su = make_uint4(0u, 0u, 0u, 0u);
    if (a.rope_is_bf16) {
        cu = __ldg((const uint4*)((const __nv_bfloat16*)a.key_cos + idx));
        su = __ldg((const uint4*)((const __nv_bfloat16*)a.key_sin + idx));
    }
    const float sign = d0 < half ? -1.f : 1.f;
    __nv_bfloat162* xh = (__nv_bfloat162*)&xu;
    const __nv_bfloat162* oh = (const __nv_bfloat162*)&ou;
#pragma unroll
    for (int i = 0; i < 4; ++i) {
        const float2 x = __bfloat1622float2(xh[i]);
        const float2 o = __bfloat1622float2(oh[i]);
        const float2 c = rope_pair(a.key_cos, a.rope_is_bf16, idx, cu, i);
        const float2 sn = rope_pair(a.key_sin, a.rope_is_bf16, idx, su, i);
        xh[i] = __floats2bfloat162_rn(x.x * c.x + sign * o.x * sn.x, x.y * c.y + sign * o.y * sn.y);
    }
    return xu;
}


// The group's queries, rotated, as bf16 rows (token, head); against int8 keys
// (key_fmt 2) through the Hadamard too, and with `q8` also as int8 codes
// (hadamard_queries).
__device__ __forceinline__ void hadamard_queries(__nv_bfloat16* qs, int rows_pad, int ld,
                                                 unsigned char* q8);
__device__ __forceinline__ void stage_queries(const TqIndexScoreArgs& a, __nv_bfloat16* qs,
                                              int start, int rows, int rows_pad, int ld,
                                              unsigned char* q8 = nullptr)
{
    const int H = a.heads;
    const int D = a.dim;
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
    if (a.key_fmt == 2) {
        hadamard_queries(qs, rows_pad, ld, q8);
    }
}

// ── int8 keys (key_fmt 2) ──
//
// A page's key is stored once, when it is written: rotated at its position,
// through the normalised 128-point Hadamard (tq_had_warp.cuh), then rounded
// to int8 in groups of TQ_INDEX_S8_GROUP channels on a symmetric absmax
// scale. The Hadamard spreads a channel's outlier over the whole head before
// the rounding, and q.k is unchanged by it when the query takes it too, so
// the score kernel applies it to the rotated queries and never rotates a key.
// A slot is the D codes, then D / TQ_INDEX_S8_GROUP fp32 scales.
#define TQ_INDEX_S8_GROUP 32
#define TQ_INDEX_S8_SLOT (TQ_INDEX_MAX_DIM + 4 * (TQ_INDEX_MAX_DIM / TQ_INDEX_S8_GROUP))
static_assert(TQ_INDEX_MAX_DIM == tkv::kTqHad128Width, "the int8 keys take the 128-point Hadamard");
static_assert(TQ_INDEX_S8_SLOT % 16 == 0, "an int8 slot stages in 16-byte runs");
static_assert(TQ_INDEX_S8_SLOT == kIndexS8Slot, "the host sizes int8 slots as kIndexS8Slot");

// The 4 values a lane holds of a 128-vector (elements 4 * lane + j) as int8
// codes of their group, and the group's scale, which the group's first lane
// returns (the others return 0). Rounds to nearest; a zero group codes zeros.
__device__ __forceinline__ uint32_t s8_group_codes(const float (&x)[4], float& scale)
{
    float amax = fmaxf(fmaxf(fabsf(x[0]), fabsf(x[1])), fmaxf(fabsf(x[2]), fabsf(x[3])));
#pragma unroll
    for (int o = 1; o < TQ_INDEX_S8_GROUP / 4; o <<= 1) {
        amax = fmaxf(amax, __shfl_xor_sync(0xFFFFFFFFu, amax, o));
    }
    const float inv = amax > 0.f ? __fdiv_rn(127.f, amax) : 0.f;
    scale = __fdiv_rn(amax, 127.f);
    uint32_t packed = 0u;
#pragma unroll
    for (int j = 0; j < 4; ++j) {
        int c = __float2int_rn(__fmul_rn(x[j], inv));
        c = c > 127 ? 127 : (c < -127 ? -127 : c);
        packed |= ((uint32_t)(c & 0xFF)) << (8 * j);
    }
    return packed;
}

// The staged query rows (stage_queries) through the normalised Hadamard, one
// warp per row, written back as bf16; with `q8`, also as int8 codes
// (rows_pad x TQ_INDEX_S8_SLOT bytes, the slot layout of a key) for the
// int8 scoring.
__device__ __forceinline__ void hadamard_queries(__nv_bfloat16* qs, int rows_pad, int ld,
                                                 unsigned char* q8)
{
    __syncthreads();
    const int lane = threadIdx.x & 31;
    for (int r = threadIdx.x >> 5; r < rows_pad; r += TQ_TOPK_WARPS) {
        __nv_bfloat16* p = qs + (size_t)r * ld + 4 * lane;
        const float2 lo = __bfloat1622float2(*(const __nv_bfloat162*)p);
        const float2 hi = __bfloat1622float2(*(const __nv_bfloat162*)(p + 2));
        float x[4] = {lo.x, lo.y, hi.x, hi.y};
        tkv::tq_had128_warp(x, lane);
        tkv::tq_had128_warp_normalize(x);
        *(__nv_bfloat162*)p = __floats2bfloat162_rn(x[0], x[1]);
        *(__nv_bfloat162*)(p + 2) = __floats2bfloat162_rn(x[2], x[3]);
        if (q8 != nullptr) {
            float scale;
            unsigned char* slot = q8 + (size_t)r * TQ_INDEX_S8_SLOT;
            *(uint32_t*)(slot + 4 * lane) = s8_group_codes(x, scale);
            if ((lane & (TQ_INDEX_S8_GROUP / 4 - 1)) == 0) {
                ((float*)(slot + TQ_INDEX_MAX_DIM))[lane / (TQ_INDEX_S8_GROUP / 4)] = scale;
            }
        }
    }
    __syncthreads();
}

// Stage queries directly into int8 slots (rows_pad x TQ_INDEX_S8_SLOT bytes)
// via the normalised 128-point Hadamard, one warp per row, without needing a
// bf16 qs staging buffer in shared memory. Also fills q_hw[r] for fused H=4.
__device__ __forceinline__ void stage_queries_s8(const TqIndexScoreArgs& a, unsigned char* q8,
                                                 float* q_hw, int start, int rows, int rows_pad)
{
    const int H = a.heads;
    const int lane = threadIdx.x & 31;
    for (int r = threadIdx.x >> 5; r < rows_pad; r += TQ_TOPK_WARPS) {
        float x[4] = {0.f, 0.f, 0.f, 0.f};
        if (r < rows) {
            const int j = r / H;
            const int h = r - j * H;
            const int t = start + j;
            const size_t qb = (size_t)t * (size_t)a.q_s0 + (size_t)h * (size_t)a.q_s1;
            const size_t pos =
                a.q_pos == nullptr ? (size_t)t
                : a.q_pos_is_i64   ? (size_t)((const int64_t*)a.q_pos)[t]
                                   : (size_t)((const int*)a.q_pos)[t];
#pragma unroll
            for (int i = 0; i < 4; ++i) {
                const float v = rotate([&](int e) { return load_q(a, qb + e); }, 4 * lane + i,
                                       a.rot, a.q_cos, a.q_sin, a.rope_is_bf16,
                                       pos * (size_t)a.qr_s0);
                x[i] = __bfloat162float(__float2bfloat16(v));
            }
        }
        tkv::tq_had128_warp(x, lane);
        tkv::tq_had128_warp_normalize(x);
        float scale;
        unsigned char* slot = q8 + (size_t)r * TQ_INDEX_S8_SLOT;
        *(uint32_t*)(slot + 4 * lane) = s8_group_codes(x, scale);
        if ((lane & (TQ_INDEX_S8_GROUP / 4 - 1)) == 0) {
            ((float*)(slot + TQ_INDEX_MAX_DIM))[lane / (TQ_INDEX_S8_GROUP / 4)] = scale;
        }
        if (lane == 0 && q_hw != nullptr) {
            float hw = 1.f;
            if (a.head_weights != nullptr && r < rows) {
                const int j = r / H;
                const int h = r - j * H;
                hw = a.head_weights[(size_t)(start + j) * (size_t)a.hw_s0 + h];
            }
            q_hw[r] = hw;
        }
    }
    __syncthreads();
}

// Threads per key column when keys stage in 16-byte runs: a thread stages
// runs of one column, so it needs that column's page alone.
#define TQ_INDEX_THREADS_PER_COL (TQ_TOPK_THREADS / TQ_INDEX_COLS)
static_assert(TQ_TOPK_THREADS % TQ_INDEX_COLS == 0 && TQ_TOPK_THREADS >= TQ_INDEX_COLS,
              "a key tile stages whole columns per thread group");

// The page of the column this thread stages in tile `tile` (0 past the row):
// read a tile ahead by the streamed path, so the block-table read is off the
// key load's critical path.
// The block-table entry of this thread's column in tile `tile`, unclamped
// (0 past the row): issued ahead of its use, its latency hides behind the
// work between, and clamp_page() makes it a page.
__device__ __forceinline__ int tile_page_raw(const TqIndexScoreArgs& a, int row, int t, int tile,
                                             int max_live)
{
    const int w = tile * TQ_INDEX_COLS + (int)threadIdx.x / TQ_INDEX_THREADS_PER_COL;
    if (w >= max_live) {
        return 0;
    }
    return __ldg(a.block_table + (size_t)row * (size_t)a.bt_s0 + map_col(a, t, w));
}

__device__ __forceinline__ int clamp_page(const TqIndexScoreArgs& a, int page)
{
    return page < 0 ? 0 : (page >= a.num_pages ? a.num_pages - 1 : page);
}

__device__ __forceinline__ int tile_page(const TqIndexScoreArgs& a, int row, int t, int tile,
                                         int max_live)
{
    return clamp_page(a, tile_page_raw(a, row, t, tile, max_live));
}

__device__ __forceinline__ float e4m3fn_to_float(unsigned int b)
{
    const unsigned int sign = (b & 0x80u) << 24;
    const unsigned int exp = (b >> 3) & 0xFu;
    const unsigned int mant = b & 0x7u;
    if (exp == 0u) {
        if (mant == 0u) {
            return __uint_as_float(sign);
        }
        const float mag = (float)mant * (1.0f / 512.0f);
        return sign ? -mag : mag;
    }
    if (exp == 15u && mant == 7u) {
        return __uint_as_float(0x7FC00000u);
    }
    return __uint_as_float(sign | ((exp + 120u) << 23) | (mant << 20));
}

// Key tile `tile` (TQ_INDEX_COLS columns of the row), each key rotated at its
// column's position. `page` is tile_page() of this thread's column.
__device__ __forceinline__ void stage_keys(const TqIndexScoreArgs& a, __nv_bfloat16* ks, int row,
                                           int t, int tile, int max_live, int ld, int page)
{
    const int D = a.dim;
    if (a.key_fmt == 3) {
        // FP8 E4M3FN slots: D code bytes then D / key_group float32 scales.
        // 4-byte aligned (e.g. 132 bytes for D = 128, key_group = 128), so load
        // two uint32_t words per 8 channels. Kept rolled to stay within the
        // 128-register budget on sm_89.
        const unsigned char* slots = (const unsigned char*)a.keys;
        const int n = (int)threadIdx.x / TQ_INDEX_THREADS_PER_COL;
        const int w = tile * TQ_INDEX_COLS + n;
        const size_t kb = (size_t)page * (size_t)a.key_s0;
        const bool single_group = a.key_group >= D;
        const float scale0 =
            (w < max_live && single_group) ? __ldg((const float*)(slots + kb + D)) : 0.f;
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 890
        const __half2 hscale0 = __float2half2_rn(scale0);
#endif
#pragma unroll 1
        for (int d0 = ((int)threadIdx.x % TQ_INDEX_THREADS_PER_COL) << 3; d0 < D;
             d0 += TQ_INDEX_THREADS_PER_COL << 3) {
            uint4 u = make_uint4(0u, 0u, 0u, 0u);
            if (w < max_live) {
                const uint32_t w0 = __ldg((const uint32_t*)(slots + kb + d0));
                const uint32_t w1 = __ldg((const uint32_t*)(slots + kb + d0 + 4));
                __nv_bfloat162* out = (__nv_bfloat162*)&u;
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 890
                const __half2 hscale =
                    single_group
                        ? hscale0
                        : __float2half2_rn(
                              __ldg((const float*)(slots + kb + D) + d0 / a.key_group));
#pragma unroll
                for (int i = 0; i < 4; ++i) {
                    const uint32_t word = i < 2 ? w0 : w1;
                    const __nv_fp8x2_storage_t pair =
                        (__nv_fp8x2_storage_t)((word >> (16 * (i & 1))) & 0xFFFFu);
                    const __half2 h = __half2(__nv_cvt_fp8x2_to_halfraw2(pair, __NV_E4M3));
                    const float2 f = __half22float2(__hmul2(h, hscale));
                    out[i] = __float22bfloat162_rn(f);
                }
#else
                const float scale =
                    single_group
                        ? scale0
                        : __ldg((const float*)(slots + kb + D) + d0 / a.key_group);
#pragma unroll
                for (int i = 0; i < 4; ++i) {
                    const uint32_t word = i < 2 ? w0 : w1;
                    const int sh = 16 * (i & 1);
                    const float x0 = e4m3fn_to_float((word >> sh) & 0xFFu) * scale;
                    const float x1 = e4m3fn_to_float((word >> (sh + 8)) & 0xFFu) * scale;
                    out[i] = __floats2bfloat162_rn(x0, x1);
                }
#endif
            }
            *(uint4*)(ks + (size_t)n * ld + d0) = u;
        }
        return;
    }
    if (a.key_fmt == 2) {
        // int8 codes widened on their group's scale. Kept rolled: the
        // synchronous score kernel sits at its 128-register cap on sm_89
        // (two CTAs per SM), and unrolling this widening spills there
        // (test_ptxas_gate).
        const unsigned char* slots = (const unsigned char*)a.keys;
        const int n = (int)threadIdx.x / TQ_INDEX_THREADS_PER_COL;
        const int w = tile * TQ_INDEX_COLS + n;
        const size_t kb = (size_t)page * (size_t)a.key_s0;
#pragma unroll 1
        for (int d0 = ((int)threadIdx.x % TQ_INDEX_THREADS_PER_COL) << 3; d0 < D;
             d0 += TQ_INDEX_THREADS_PER_COL << 3) {
            uint4 u = make_uint4(0u, 0u, 0u, 0u);
            if (w < max_live) {
                const uint2 codes = __ldg((const uint2*)(slots + kb + d0));
                const float scale =
                    __ldg((const float*)(slots + kb + D) + d0 / TQ_INDEX_S8_GROUP);
                __nv_bfloat162* out = (__nv_bfloat162*)&u;
#pragma unroll
                for (int i = 0; i < 4; ++i) {
                    const uint32_t word = i < 2 ? codes.x : codes.y;
                    const int sh = 16 * (i & 1);
                    const float x0 = (float)(int8_t)((word >> sh) & 0xFF) * scale;
                    const float x1 = (float)(int8_t)((word >> (sh + 8)) & 0xFF) * scale;
                    out[i] = __floats2bfloat162_rn(x0, x1);
                }
            }
            *(uint4*)(ks + (size_t)n * ld + d0) = u;
        }
        return;
    }
    if (a.key_fmt == 1) {
        // Packed FP4: a thread widens 8 channels from one 4-byte code word and
        // their group's scale byte. E2M1 times a power of two is exact in bf16.
        const unsigned char* slots = (const unsigned char*)a.keys;
        const int n = (int)threadIdx.x / TQ_INDEX_THREADS_PER_COL;
        const int w = tile * TQ_INDEX_COLS + n;
        const size_t kb = (size_t)page * (size_t)a.key_s0;
        for (int d0 = ((int)threadIdx.x % TQ_INDEX_THREADS_PER_COL) << 3; d0 < D;
             d0 += TQ_INDEX_THREADS_PER_COL << 3) {
            uint4 u = make_uint4(0u, 0u, 0u, 0u);
            if (w < max_live) {
                const unsigned int codes = __ldg((const unsigned int*)(slots + kb + (d0 >> 1)));
                const unsigned int e = __ldg(slots + kb + (D >> 1) + d0 / a.key_group);
                const float scale = __uint_as_float(e << 23);
                __nv_bfloat162* out = (__nv_bfloat162*)&u;
                for (int i = 0; i < 4; ++i) {
                    float2 pair;
                    for (int h = 0; h < 2; ++h) {
                        const unsigned int code = (codes >> (8 * i + 4 * h)) & 15u;
                        const unsigned int mag = code & 7u;
                        unsigned int bits = mag >= 2u ? ((((mag >> 1) + 126u) << 7) | ((mag & 1u) << 6))
                                                      : mag * 0x3F00u;
                        bits |= (code & 8u) << 12;
                        const float x = __uint_as_float(bits << 16) * scale;
                        if (h == 0) {
                            pair.x = x;
                        } else {
                            pair.y = x;
                        }
                    }
                    out[i] = __float22bfloat162_rn(pair);
                }
            }
            *(uint4*)(ks + (size_t)n * ld + d0) = u;
        }
        return;
    }
    const __nv_bfloat16* keys = (const __nv_bfloat16*)a.keys;
    if (a.vec8) {
        const int n = (int)threadIdx.x / TQ_INDEX_THREADS_PER_COL;
        const int w = tile * TQ_INDEX_COLS + n;
        const size_t kb = (size_t)page * (size_t)a.key_s0;
        const size_t rb = (size_t)row * (size_t)a.kr_s0 + (size_t)w * (size_t)a.kr_s1;
        for (int d0 = ((int)threadIdx.x % TQ_INDEX_THREADS_PER_COL) << 3; d0 < D;
             d0 += TQ_INDEX_THREADS_PER_COL << 3) {
            uint4 u = make_uint4(0u, 0u, 0u, 0u);
            if (w < max_live) {
                u = rotated_key8(a, keys, kb, d0, rb, w);
            }
            *(uint4*)(ks + (size_t)n * ld + d0) = u;
        }
        return;
    }
    const int* brow = a.block_table + (size_t)row * (size_t)a.bt_s0;
    for (int idx = threadIdx.x; idx < TQ_INDEX_COLS * D; idx += TQ_TOPK_THREADS) {
        const int n = idx / D;
        const int d = idx - n * D;
        const int w = tile * TQ_INDEX_COLS + n;
        float x = 0.f;
        if (w < max_live) {
            int pg = brow[map_col(a, t, w)];
            pg = pg < 0 ? 0 : (pg >= a.num_pages ? a.num_pages - 1 : pg);
            const size_t kb = (size_t)pg * (size_t)a.key_s0;
            if (a.key_freq != nullptr && d < a.rot) {
                const int half = a.rot >> 1;
                float c, sn;
                key_rope_at(a, w, d, c, sn);
                const float other = d < half ? -__bfloat162float(keys[kb + d + half])
                                             : __bfloat162float(keys[kb + d - half]);
                x = __bfloat162float(keys[kb + d]) * c + other * sn;
            } else {
                x = rotate([&](int e) { return __bfloat162float(keys[kb + e]); }, d, a.rot,
                           a.key_cos, a.key_sin, a.rope_is_bf16,
                           (size_t)row * (size_t)a.kr_s0 + (size_t)w * (size_t)a.kr_s1);
            }
        }
        ks[(size_t)n * ld + d] = __float2bfloat16(x);
    }
}

// Key tile `tile`'s raw bf16 runs into `ks` with cp.async (one commit group
// per call, which the caller commits): a column past the row lands as zeros,
// as stage_keys() writes it. `page` is tile_page() of this thread's column.
__device__ __forceinline__ void fetch_keys(const TqIndexScoreArgs& a, __nv_bfloat16* ks, int tile,
                                           int max_live, int ld, int page)
{
    const __nv_bfloat16* keys = (const __nv_bfloat16*)a.keys;
    const int n = (int)threadIdx.x / TQ_INDEX_THREADS_PER_COL;
    const int w = tile * TQ_INDEX_COLS + n;
    const int bytes = w < max_live ? 16 : 0;
    const size_t kb = (size_t)page * (size_t)a.key_s0;
    for (int d0 = ((int)threadIdx.x % TQ_INDEX_THREADS_PER_COL) << 3; d0 < a.dim;
         d0 += TQ_INDEX_THREADS_PER_COL << 3) {
        tq_mma::cp_async16_zfill(ks + (size_t)n * ld + d0, keys + kb + d0, bytes);
    }
}

// Key tile `tile`'s int8 slots into `ks` with cp.async, one slot of
// TQ_INDEX_S8_SLOT bytes per column (a column past the row lands as zeros).
__device__ __forceinline__ void fetch_keys_s8(const TqIndexScoreArgs& a, unsigned char* ks,
                                              int tile, int max_live, int page)
{
    const unsigned char* slots = (const unsigned char*)a.keys;
    const int n = (int)threadIdx.x / TQ_INDEX_THREADS_PER_COL;
    const int w = tile * TQ_INDEX_COLS + n;
    const int bytes = w < max_live ? 16 : 0;
    const size_t kb = (size_t)page * (size_t)a.key_s0;
    for (int c = (int)threadIdx.x % TQ_INDEX_THREADS_PER_COL; c < TQ_INDEX_S8_SLOT / 16;
         c += TQ_INDEX_THREADS_PER_COL) {
        tq_mma::cp_async16_zfill(ks + (size_t)n * TQ_INDEX_S8_SLOT + 16 * c, slots + kb + 16 * c,
                                 bytes);
    }
}

__device__ __forceinline__ float ring_head_act(float v, float hw, int round_bf16)
{
    if (round_bf16) {
        v = __bfloat162float(__float2bfloat16(v));
    }
    v = v > 0.f ? v * hw : 0.f;
    return round_bf16 ? __bfloat162float(__float2bfloat16(v)) : v;
}

__device__ __forceinline__ float ring_h4_reduce(float v, float scale, int round_bf16)
{
    v += __shfl_xor_sync(0xFFFFFFFFu, v, 4);
    v += __shfl_xor_sync(0xFFFFFFFFu, v, 8);
    v *= scale;
    return round_bf16 ? __bfloat162float(__float2bfloat16(v)) : v;
}

// (rows_pad x D) . (D x TQ_INDEX_COLS) on the s8 tensor cores: each group of
// TQ_INDEX_S8_GROUP channels is one m16n8k32 step summed exactly in int32,
// then scaled by its query and key scales and added in fp32 in group order.
// Pairs two 8-column tiles per warp item to reuse Q fragments 2x, and fuses
// the H = 4 head reduction in registers when a.heads == 4.
// When DIRECT_SCORES is true (fused H = 4 in persist_group with l0 == nullptr),
// writes final per-token scores straight to a.scores, skipping the acc_s SMEM
// round-trip and its barrier.
template <bool DIRECT_SCORES = false>
__device__ __forceinline__ void score_tile_s8(const TqIndexScoreArgs& a, const unsigned char* q8,
                                              const float* q_hw, const unsigned char* ks,
                                              float* acc_s, int n_tok, int rows_pad,
                                              int tile_c = 0, int start_tok = 0)
{
    constexpr int kNPairs = TQ_INDEX_COLS / 16;
    constexpr int kGroups = TQ_INDEX_MAX_DIM / TQ_INDEX_S8_GROUP;
    const int lane = threadIdx.x & 31;
    const int gid = lane >> 2;
    const int t4 = lane & 3;
    const bool fused_h4 = DIRECT_SCORES || (a.heads == 4);
    const bool wide_m = (rows_pad == 64);
    const int n_sub = wide_m ? 2 : 1;
    const int n_work = wide_m ? 8 : (rows_pad / 16) * kNPairs;
    for (int f = threadIdx.x >> 5; f < n_work; f += TQ_TOPK_WARPS) {
        const int m = wide_m ? (f >> 1) : (f / kNPairs);
        const int np0 = wide_m ? ((f & 1) * 2) : (f - m * kNPairs);
        const unsigned char* qa = q8 + (size_t)(m * 16 + gid) * TQ_INDEX_S8_SLOT;
        const unsigned char* qb = qa + 8 * TQ_INDEX_S8_SLOT;
        const float4 sa4 = *(const float4*)(qa + TQ_INDEX_MAX_DIM);
        const float4 sb4 = *(const float4*)(qb + TQ_INDEX_MAX_DIM);
        const float sa_a[4] = {sa4.x, sa4.y, sa4.z, sa4.w};
        const float sb_a[4] = {sb4.x, sb4.y, sb4.z, sb4.w};
        const float hwa = fused_h4 ? q_hw[m * 16 + gid] : 1.f;
        const float hwb = fused_h4 ? q_hw[m * 16 + gid + 8] : 1.f;
        for (int sub = 0; sub < n_sub; ++sub) {
        const int np = np0 + sub;
        const int nt0 = np * 2;
        const int nt1 = nt0 + 1;
        const unsigned char* kc0 = ks + (size_t)(nt0 * 8 + gid) * TQ_INDEX_S8_SLOT;
        const unsigned char* kc1 = ks + (size_t)(nt1 * 8 + gid) * TQ_INDEX_S8_SLOT;
        const unsigned char* k00 = ks + (size_t)(nt0 * 8 + 2 * t4) * TQ_INDEX_S8_SLOT;
        const unsigned char* k01 = k00 + TQ_INDEX_S8_SLOT;
        const unsigned char* k10 = ks + (size_t)(nt1 * 8 + 2 * t4) * TQ_INDEX_S8_SLOT;
        const unsigned char* k11 = k10 + TQ_INDEX_S8_SLOT;
        const float4 s00_4 = *(const float4*)(k00 + TQ_INDEX_MAX_DIM);
        const float4 s01_4 = *(const float4*)(k01 + TQ_INDEX_MAX_DIM);
        const float4 s10_4 = *(const float4*)(k10 + TQ_INDEX_MAX_DIM);
        const float4 s11_4 = *(const float4*)(k11 + TQ_INDEX_MAX_DIM);
        const float s00_a[4] = {s00_4.x, s00_4.y, s00_4.z, s00_4.w};
        const float s01_a[4] = {s01_4.x, s01_4.y, s01_4.z, s01_4.w};
        const float s10_a[4] = {s10_4.x, s10_4.y, s10_4.z, s10_4.w};
        const float s11_a[4] = {s11_4.x, s11_4.y, s11_4.z, s11_4.w};
        float d0[4] = {0.f, 0.f, 0.f, 0.f};
        float d1[4] = {0.f, 0.f, 0.f, 0.f};
#pragma unroll
        for (int g = 0; g < kGroups; ++g) {
            const int o = g * TQ_INDEX_S8_GROUP + 4 * t4;
            const uint32_t a0 = *(const uint32_t*)(qa + o);
            const uint32_t a1 = *(const uint32_t*)(qb + o);
            const uint32_t a2 = *(const uint32_t*)(qa + o + 16);
            const uint32_t a3 = *(const uint32_t*)(qb + o + 16);
            int32_t c0[4] = {0, 0, 0, 0};
            tq_mma::mma_16832_s8(c0, a0, a1, a2, a3, *(const uint32_t*)(kc0 + o),
                                 *(const uint32_t*)(kc0 + o + 16));
            int32_t c1[4] = {0, 0, 0, 0};
            tq_mma::mma_16832_s8(c1, a0, a1, a2, a3, *(const uint32_t*)(kc1 + o),
                                 *(const uint32_t*)(kc1 + o + 16));
            const float sa = sa_a[g];
            const float sb = sb_a[g];
            const float s00 = s00_a[g];
            const float s01 = s01_a[g];
            const float s10 = s10_a[g];
            const float s11 = s11_a[g];
            d0[0] = fmaf(sa * s00, (float)c0[0], d0[0]);
            d0[1] = fmaf(sa * s01, (float)c0[1], d0[1]);
            d0[2] = fmaf(sb * s00, (float)c0[2], d0[2]);
            d0[3] = fmaf(sb * s01, (float)c0[3], d0[3]);
            d1[0] = fmaf(sa * s10, (float)c1[0], d1[0]);
            d1[1] = fmaf(sa * s11, (float)c1[1], d1[1]);
            d1[2] = fmaf(sb * s10, (float)c1[2], d1[2]);
            d1[3] = fmaf(sb * s11, (float)c1[3], d1[3]);
        }
        if (fused_h4) {
            const float s00 =
                ring_h4_reduce(ring_head_act(d0[0], hwa, a.round_bf16), a.scale, a.round_bf16);
            const float s01 =
                ring_h4_reduce(ring_head_act(d0[1], hwa, a.round_bf16), a.scale, a.round_bf16);
            const float s02 =
                ring_h4_reduce(ring_head_act(d0[2], hwb, a.round_bf16), a.scale, a.round_bf16);
            const float s03 =
                ring_h4_reduce(ring_head_act(d0[3], hwb, a.round_bf16), a.scale, a.round_bf16);
            const float s10 =
                ring_h4_reduce(ring_head_act(d1[0], hwa, a.round_bf16), a.scale, a.round_bf16);
            const float s11 =
                ring_h4_reduce(ring_head_act(d1[1], hwa, a.round_bf16), a.scale, a.round_bf16);
            const float s12 =
                ring_h4_reduce(ring_head_act(d1[2], hwb, a.round_bf16), a.scale, a.round_bf16);
            const float s13 =
                ring_h4_reduce(ring_head_act(d1[3], hwb, a.round_bf16), a.scale, a.round_bf16);
            if ((gid & 3) == 0) {
                const int ja = m * 4 + (gid >> 2);
                const int jb = ja + 2;
                if constexpr (DIRECT_SCORES) {
                    const int col0 = tile_c * TQ_INDEX_COLS + nt0 * 8 + 2 * t4;
                    const int col1 = col0 + 8;
                    if (ja < n_tok) {
                        const int ta = start_tok + ja;
                        const int lva = table_live(a, ta);
                        if (lva > a.k) {
                            float* ra = a.scores + (size_t)ta * (size_t)a.sc_s0;
                            if (((a.sc_s0 & 1) == 0) && col1 + 1 < lva) {
                                *(float2*)(ra + col0) = make_float2(s00, s01);
                                *(float2*)(ra + col1) = make_float2(s10, s11);
                            } else {
                                if (col0 < lva) ra[col0] = s00;
                                if (col0 + 1 < lva) ra[col0 + 1] = s01;
                                if (col1 < lva) ra[col1] = s10;
                                if (col1 + 1 < lva) ra[col1 + 1] = s11;
                            }
                        }
                    }
                    if (jb < n_tok) {
                        const int tb = start_tok + jb;
                        const int lvb = table_live(a, tb);
                        if (lvb > a.k) {
                            float* rb = a.scores + (size_t)tb * (size_t)a.sc_s0;
                            if (((a.sc_s0 & 1) == 0) && col1 + 1 < lvb) {
                                *(float2*)(rb + col0) = make_float2(s02, s03);
                                *(float2*)(rb + col1) = make_float2(s12, s13);
                            } else {
                                if (col0 < lvb) rb[col0] = s02;
                                if (col0 + 1 < lvb) rb[col0 + 1] = s03;
                                if (col1 < lvb) rb[col1] = s12;
                                if (col1 + 1 < lvb) rb[col1 + 1] = s13;
                            }
                        }
                    }
                } else {
                    if (ja < n_tok) {
                        float* ra = acc_s + (size_t)ja * TQ_INDEX_COLS + nt0 * 8 + 2 * t4;
                        *(float2*)ra = make_float2(s00, s01);
                        *(float2*)(ra + 8) = make_float2(s10, s11);
                    }
                    if (jb < n_tok) {
                        float* rb = acc_s + (size_t)jb * TQ_INDEX_COLS + nt0 * 8 + 2 * t4;
                        *(float2*)rb = make_float2(s02, s03);
                        *(float2*)(rb + 8) = make_float2(s12, s13);
                    }
                }
            }
        } else {
            float* r0 = acc_s + (size_t)(m * 16 + gid) * TQ_INDEX_ACC_LD + nt0 * 8 + 2 * t4;
            *(float2*)r0 = make_float2(d0[0], d0[1]);
            *(float2*)(r0 + 8 * TQ_INDEX_ACC_LD) = make_float2(d0[2], d0[3]);
            *(float2*)(r0 + 8) = make_float2(d1[0], d1[1]);
            *(float2*)(r0 + 8 * TQ_INDEX_ACC_LD + 8) = make_float2(d1[2], d1[3]);
        }
        }  // sub
    }
}

// ── FP8 E4M3FN keys (key_fmt 3, D = 128, key_group = 128) ──
//
// Raw 132-byte FP8 slots (128 E4M3FN codes + 1 fp32 scale) stage into SMEM
// via cp.async at stride TQ_INDEX_FP8_STRIDE = 136 bytes (bank-conflict-free).
// Queries are scaled once per CTA by a power of two into exact fp16 (every
// bf16 significand is 7 bits <= fp16's 10 bits), and each 16x8 key tile is
// unpacked in registers via hardware cvt.rn.f16x2.e4m3x2 (exact in fp16) into
// mma.sync.m16n8k16.f32.f16.f16.f32, with q_unscale * key_scale applied once
// after D = 128.
#define TQ_INDEX_FP8_STRIDE kIndexFp8SmemStride
static_assert(TQ_INDEX_FP8_STRIDE == 136, "FP8 SMEM slot stride must be 136 bytes");

__device__ __forceinline__ void scale_queries_f16(const TqIndexScoreArgs& a, __nv_bfloat16* qs,
                                                  float* q_unscale, float* q_hw, int start,
                                                  int rows, int rows_pad, int ld)
{
    __syncthreads();
    const int lane = threadIdx.x & 31;
    for (int r = threadIdx.x >> 5; r < rows_pad; r += TQ_TOPK_WARPS) {
        __nv_bfloat16* p = qs + (size_t)r * ld + 4 * lane;
        const float2 lo = __bfloat1622float2(*(const __nv_bfloat162*)p);
        const float2 hi = __bfloat1622float2(*(const __nv_bfloat162*)(p + 2));
        float amax = fmaxf(fmaxf(fabsf(lo.x), fabsf(lo.y)), fmaxf(fabsf(hi.x), fabsf(hi.y)));
#pragma unroll
        for (int o = 16; o > 0; o >>= 1) {
            amax = fmaxf(amax, __shfl_xor_sync(0xFFFFFFFFu, amax, o));
        }
        float qs_f = 0.f;
        float qu_f = 0.f;
        if (amax > 0.f) {
            const int ex = ((__float_as_int(amax) >> 23) & 0xFF) - 126;
            const int e = max(-126, min(126, 15 - ex));
            qs_f = __int_as_float((127 + e) << 23);
            qu_f = __int_as_float((127 - e) << 23);
        }
        __half* hp = (__half*)p;
        *(__half2*)hp = __floats2half2_rn(lo.x * qs_f, lo.y * qs_f);
        *(__half2*)(hp + 2) = __floats2half2_rn(hi.x * qs_f, hi.y * qs_f);
        if (lane == 0) {
            q_unscale[r] = qu_f;
            float hw = 1.f;
            if (a.head_weights != nullptr && r < rows) {
                const int j = r / a.heads;
                const int h = r - j * a.heads;
                hw = a.head_weights[(size_t)(start + j) * (size_t)a.hw_s0 + h];
            }
            q_hw[r] = hw;
        }
    }
    __syncthreads();
}

__device__ __forceinline__ void fetch_keys_fp8(const TqIndexScoreArgs& a, unsigned char* ks,
                                               int tile, int max_live, int page)
{
    const unsigned char* slots = (const unsigned char*)a.keys;
    const int n = (int)threadIdx.x / TQ_INDEX_THREADS_PER_COL;
    const int sub = (int)threadIdx.x & (TQ_INDEX_THREADS_PER_COL - 1);
    const int w = tile * TQ_INDEX_COLS + n;
    const int bytes = w < max_live ? 4 : 0;
    const size_t kb = (size_t)page * (size_t)a.key_s0;
    unsigned char* dst = ks + (size_t)n * TQ_INDEX_FP8_STRIDE;
    const unsigned char* src = slots + kb;
#pragma unroll
    for (int i = sub; i < 32; i += TQ_INDEX_THREADS_PER_COL) {
        tq_mma::cp_async_zfill<4>(dst + 4 * i, src + 4 * i, bytes);
    }
    if (sub == 0) {
        tq_mma::cp_async_zfill<4>(dst + 128, src + 128, bytes);
    }
}

__device__ __forceinline__ uint32_t fp8x2_to_f16x2_bits(uint16_t pair)
{
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 890
    uint32_t out;
    asm("cvt.rn.f16x2.e4m3x2 %0, %1;" : "=r"(out) : "h"(pair));
    return out;
#else
    const __half2 h = __floats2half2_rn(e4m3fn_to_float(pair & 0xFFu),
                                        e4m3fn_to_float((pair >> 8) & 0xFFu));
    return tq_mma::h2_bits(h);
#endif
}

__device__ __forceinline__ float fp8_head_act(float v, float hw, int round_bf16)
{
    if (round_bf16) {
        v = __bfloat162float(__float2bfloat16(v));
    }
    v = v > 0.f ? v * hw : 0.f;
    return round_bf16 ? __bfloat162float(__float2bfloat16(v)) : v;
}

__device__ __forceinline__ float fp8_h4_reduce(float v, float scale, int round_bf16)
{
    v += __shfl_xor_sync(0xFFFFFFFFu, v, 4);
    v += __shfl_xor_sync(0xFFFFFFFFu, v, 8);
    v *= scale;
    return round_bf16 ? __bfloat162float(__float2bfloat16(v)) : v;
}

template <bool DIRECT_SCORES = false>
__device__ __forceinline__ void score_tile_fp8(const TqIndexScoreArgs& a, const __half* qs,
                                               const float* q_unscale, const float* q_hw,
                                               const unsigned char* ks, float* acc_s,
                                               int n_tok, int rows_pad, int ld,
                                               int tile_c = 0, int start_tok = 0)
{
    constexpr int kNPairs = TQ_INDEX_COLS / 16;
    const int lane = threadIdx.x & 31;
    const int gid = lane >> 2;
    const int t4 = lane & 3;
    const int items = (rows_pad / 16) * kNPairs;
    const bool fused_h4 = DIRECT_SCORES || (a.heads == 4);
    for (int f = threadIdx.x >> 5; f < items; f += TQ_TOPK_WARPS) {
        const int m = f / kNPairs;
        const int np = f - m * kNPairs;
        const int nt0 = np * 2;
        const int nt1 = nt0 + 1;
        const __half* qp = qs + (size_t)(m * 16 + (lane & 15)) * ld + ((lane >> 4) << 3);
        const unsigned char* kc0 = ks + (size_t)(nt0 * 8 + gid) * TQ_INDEX_FP8_STRIDE;
        const unsigned char* kc1 = ks + (size_t)(nt1 * 8 + gid) * TQ_INDEX_FP8_STRIDE;
        float d0[4] = {0.f, 0.f, 0.f, 0.f};
        float d1[4] = {0.f, 0.f, 0.f, 0.f};
#pragma unroll
        for (int kk = 0; kk < 128; kk += 16) {
            uint32_t a_f[4];
            tq_mma::ldsm_x4(a_f, qp + kk);
            const uint32_t b00 = fp8x2_to_f16x2_bits(*(const uint16_t*)(kc0 + kk + 2 * t4));
            const uint32_t b01 = fp8x2_to_f16x2_bits(*(const uint16_t*)(kc0 + kk + 8 + 2 * t4));
            tq_mma::mma_16816(d0, a_f[0], a_f[1], a_f[2], a_f[3], b00, b01);
            const uint32_t b10 = fp8x2_to_f16x2_bits(*(const uint16_t*)(kc1 + kk + 2 * t4));
            const uint32_t b11 = fp8x2_to_f16x2_bits(*(const uint16_t*)(kc1 + kk + 8 + 2 * t4));
            tq_mma::mma_16816(d1, a_f[0], a_f[1], a_f[2], a_f[3], b10, b11);
        }
        const float sa = q_unscale[m * 16 + gid];
        const float sb = q_unscale[m * 16 + gid + 8];
        const float k00 =
            *(const float*)(ks + (size_t)(nt0 * 8 + 2 * t4) * TQ_INDEX_FP8_STRIDE + 128);
        const float k01 =
            *(const float*)(ks + (size_t)(nt0 * 8 + 2 * t4 + 1) * TQ_INDEX_FP8_STRIDE + 128);
        const float k10 =
            *(const float*)(ks + (size_t)(nt1 * 8 + 2 * t4) * TQ_INDEX_FP8_STRIDE + 128);
        const float k11 =
            *(const float*)(ks + (size_t)(nt1 * 8 + 2 * t4 + 1) * TQ_INDEX_FP8_STRIDE + 128);
        if (fused_h4) {
            const float hwa = q_hw[m * 16 + gid];
            const float hwb = q_hw[m * 16 + gid + 8];
            const float s00 = fp8_h4_reduce(fp8_head_act(d0[0] * (sa * k00), hwa, a.round_bf16),
                                            a.scale, a.round_bf16);
            const float s01 = fp8_h4_reduce(fp8_head_act(d0[1] * (sa * k01), hwa, a.round_bf16),
                                            a.scale, a.round_bf16);
            const float s02 = fp8_h4_reduce(fp8_head_act(d0[2] * (sb * k00), hwb, a.round_bf16),
                                            a.scale, a.round_bf16);
            const float s03 = fp8_h4_reduce(fp8_head_act(d0[3] * (sb * k01), hwb, a.round_bf16),
                                            a.scale, a.round_bf16);
            const float s10 = fp8_h4_reduce(fp8_head_act(d1[0] * (sa * k10), hwa, a.round_bf16),
                                            a.scale, a.round_bf16);
            const float s11 = fp8_h4_reduce(fp8_head_act(d1[1] * (sa * k11), hwa, a.round_bf16),
                                            a.scale, a.round_bf16);
            const float s12 = fp8_h4_reduce(fp8_head_act(d1[2] * (sb * k10), hwb, a.round_bf16),
                                            a.scale, a.round_bf16);
            const float s13 = fp8_h4_reduce(fp8_head_act(d1[3] * (sb * k11), hwb, a.round_bf16),
                                            a.scale, a.round_bf16);
            if ((gid & 3) == 0) {
                const int ja = m * 4 + (gid >> 2);
                const int jb = ja + 2;
                if constexpr (DIRECT_SCORES) {
                    const int col0 = tile_c * TQ_INDEX_COLS + nt0 * 8 + 2 * t4;
                    const int col1 = col0 + 8;
                    if (ja < n_tok) {
                        const int ta = start_tok + ja;
                        const int lva = table_live(a, ta);
                        if (lva > a.k) {
                            float* ra = a.scores + (size_t)ta * (size_t)a.sc_s0;
                            if (((a.sc_s0 & 1) == 0) && col1 + 1 < lva) {
                                *(float2*)(ra + col0) = make_float2(s00, s01);
                                *(float2*)(ra + col1) = make_float2(s10, s11);
                            } else {
                                if (col0 < lva) ra[col0] = s00;
                                if (col0 + 1 < lva) ra[col0 + 1] = s01;
                                if (col1 < lva) ra[col1] = s10;
                                if (col1 + 1 < lva) ra[col1 + 1] = s11;
                            }
                        }
                    }
                    if (jb < n_tok) {
                        const int tb = start_tok + jb;
                        const int lvb = table_live(a, tb);
                        if (lvb > a.k) {
                            float* rb = a.scores + (size_t)tb * (size_t)a.sc_s0;
                            if (((a.sc_s0 & 1) == 0) && col1 + 1 < lvb) {
                                *(float2*)(rb + col0) = make_float2(s02, s03);
                                *(float2*)(rb + col1) = make_float2(s12, s13);
                            } else {
                                if (col0 < lvb) rb[col0] = s02;
                                if (col0 + 1 < lvb) rb[col0 + 1] = s03;
                                if (col1 < lvb) rb[col1] = s12;
                                if (col1 + 1 < lvb) rb[col1 + 1] = s13;
                            }
                        }
                    }
                } else {
                    if (ja < n_tok) {
                        float* ra = acc_s + (size_t)ja * TQ_INDEX_COLS + nt0 * 8 + 2 * t4;
                        *(float2*)ra = make_float2(s00, s01);
                        *(float2*)(ra + 8) = make_float2(s10, s11);
                    }
                    if (jb < n_tok) {
                        float* rb = acc_s + (size_t)jb * TQ_INDEX_COLS + nt0 * 8 + 2 * t4;
                        *(float2*)rb = make_float2(s02, s03);
                        *(float2*)(rb + 8) = make_float2(s12, s13);
                    }
                }
            }
        } else {
            float* r0 = acc_s + (size_t)(m * 16 + gid) * TQ_INDEX_ACC_LD + nt0 * 8 + 2 * t4;
            *(float2*)r0 = make_float2(d0[0] * (sa * k00), d0[1] * (sa * k01));
            *(float2*)(r0 + 8 * TQ_INDEX_ACC_LD) =
                make_float2(d0[2] * (sb * k00), d0[3] * (sb * k01));
            *(float2*)(r0 + 8) = make_float2(d1[0] * (sa * k10), d1[1] * (sa * k11));
            *(float2*)(r0 + 8 * TQ_INDEX_ACC_LD + 8) =
                make_float2(d1[2] * (sb * k10), d1[3] * (sb * k11));
        }
    }
}

// The fetched tile rotated in place, as rotated_key8() rotates a run: a work
// item is one column's runs at [d0, d0 + 8) and [d0 + half, d0 + half + 8),
// the two halves each rotation pairs, so no item reads what another writes.
// A computed key RoPE shares one sine and cosine between the two.
__device__ __forceinline__ void rotate_keys(const TqIndexScoreArgs& a, __nv_bfloat16* ks, int row,
                                            int tile, int max_live, int ld)
{
    if (a.key_cos == nullptr && a.key_freq == nullptr) {
        return;
    }
    const int half = a.rot >> 1;
    const int runs = half >> 3;
    for (int idx = threadIdx.x; idx < TQ_INDEX_COLS * runs; idx += TQ_TOPK_THREADS) {
        const int n = idx / runs;
        const int d0 = (idx - n * runs) << 3;
        const int w = tile * TQ_INDEX_COLS + n;
        if (w >= max_live) {
            continue;
        }
        uint4* lo_p = (uint4*)(ks + (size_t)n * ld + d0);
        uint4* hi_p = (uint4*)(ks + (size_t)n * ld + d0 + half);
        uint4 lo = *lo_p;
        uint4 hi = *hi_p;
        const uint4 lo_in = lo;
        __nv_bfloat162* lh = (__nv_bfloat162*)&lo;
        __nv_bfloat162* hh = (__nv_bfloat162*)&hi;
        const __nv_bfloat162* li = (const __nv_bfloat162*)&lo_in;
        if (a.key_freq != nullptr) {
#pragma unroll
            for (int i = 0; i < 4; ++i) {
                const float2 x = __bfloat1622float2(li[i]);
                const float2 o = __bfloat1622float2(hh[i]);
                float c0, s0, c1, s1;
                key_rope_at(a, w, d0 + 2 * i, c0, s0);
                key_rope_at(a, w, d0 + 2 * i + 1, c1, s1);
                lh[i] = __floats2bfloat162_rn(x.x * c0 + -1.f * o.x * s0, x.y * c1 + -1.f * o.y * s1);
                hh[i] = __floats2bfloat162_rn(o.x * c0 + 1.f * x.x * s0, o.y * c1 + 1.f * x.y * s1);
            }
        } else {
            const size_t base = (size_t)row * (size_t)a.kr_s0 + (size_t)w * (size_t)a.kr_s1;
            uint4 cl = make_uint4(0u, 0u, 0u, 0u);
            uint4 sl = cl;
            uint4 ch = cl;
            uint4 sh_ = cl;
            if (a.rope_is_bf16) {
                cl = __ldg((const uint4*)((const __nv_bfloat16*)a.key_cos + base + d0));
                sl = __ldg((const uint4*)((const __nv_bfloat16*)a.key_sin + base + d0));
                ch = __ldg((const uint4*)((const __nv_bfloat16*)a.key_cos + base + d0 + half));
                sh_ = __ldg((const uint4*)((const __nv_bfloat16*)a.key_sin + base + d0 + half));
            }
#pragma unroll
            for (int i = 0; i < 4; ++i) {
                const float2 x = __bfloat1622float2(li[i]);
                const float2 o = __bfloat1622float2(hh[i]);
                const float2 c = rope_pair(a.key_cos, a.rope_is_bf16, base + d0, cl, i);
                const float2 sn = rope_pair(a.key_sin, a.rope_is_bf16, base + d0, sl, i);
                const float2 c2 = rope_pair(a.key_cos, a.rope_is_bf16, base + d0 + half, ch, i);
                const float2 s2 = rope_pair(a.key_sin, a.rope_is_bf16, base + d0 + half, sh_, i);
                lh[i] = __floats2bfloat162_rn(x.x * c.x + -1.f * o.x * sn.x, x.y * c.y + -1.f * o.y * sn.y);
                hh[i] = __floats2bfloat162_rn(o.x * c2.x + 1.f * x.x * s2.x, o.y * c2.y + 1.f * x.y * s2.y);
            }
        }
        *lo_p = lo;
        *hi_p = hi;
    }
}

#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 800
// (rows_pad x D) . (D x TQ_INDEX_COLS) on the tensor cores, fp32 accumulation,
// stored to `acc_s`, which takes the key tile's space: every thread must reach it.
__device__ __forceinline__ void score_tile(const __nv_bfloat16* qs, const __nv_bfloat16* ks,
                                           float* acc_s, int rows_pad, int D, int ld)
{
    using namespace nvcuda;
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
}
#endif

// ReLU, head weights, head sum (ascending head order), scale, for token j
// of the group (token t) at column n of the tile.
__device__ __forceinline__ float tile_score(const TqIndexScoreArgs& a, const float* acc_s, int j,
                                            int t, int n)
{
    float sum = 0.f;
    for (int h = 0; h < a.heads; ++h) {
        float v = acc_s[(size_t)(j * a.heads + h) * TQ_INDEX_ACC_LD + n];
        if (a.round_bf16) {
            v = __bfloat162float(__float2bfloat16(v));
        }
        v = v > 0.f ? v : 0.f;
        if (a.head_weights != nullptr) {
            v *= a.head_weights[(size_t)t * (size_t)a.hw_s0 + h];
        }
        if (a.round_bf16) {
            v = __bfloat162float(__float2bfloat16(v));
        }
        sum += v;
    }
    sum *= a.scale;
    return a.round_bf16 ? __bfloat162float(__float2bfloat16(sum)) : sum;
}

#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 800
// ── persistent decode select (a.persist > 0) ──
//
// A step of few groups whose rows are long: the launch is cooperative, every
// CTA of a group is resident, and CTA p of the group's P owns one contiguous
// run of its tiles. It scores them, and every radix level of the selection is
// then one histogram pass of each CTA over its own columns, summed in global
// memory across the group and read back by every CTA after a group barrier.
// Every CTA derives the same threshold from the same sums; the index-order
// emission takes each CTA's count of the columns before its own. No CTA ever
// walks the whole row, so the selection costs a few barriers rather than
// passes of one CTA over every column.

// Words of the workspace one token's persistent selection takes past the
// scores: the three levels' histograms, then two counts per CTA.
#define TQ_PERSIST_HIST_WORDS ((1 << TQ_TOPK_L0_BITS) + (1 << TQ_TOPK_L1_BITS) + (1 << TQ_TOPK_L2_BITS))
static_assert(TQ_PERSIST_HIST_WORDS == kIndexPersistHistWords, "the host sizes the same words");
static_assert((1 << TQ_TOPK_L0_BITS) == kIndexL0Bins, "the host sizes the same level-0 bins");

__device__ __forceinline__ unsigned int* persist_token_words(const TqIndexScoreArgs& a, int t)
{
    unsigned int* base = (unsigned int*)(a.scores + (size_t)a.num_tokens * (size_t)a.sc_s0);
    return base + (size_t)t * (size_t)(TQ_PERSIST_HIST_WORDS + 2 * a.persist + 1);
}

// The barrier of the CTAs selecting token t, its last word.
__device__ __forceinline__ int* persist_token_bar(const TqIndexScoreArgs& a, int t)
{
    return (int*)(persist_token_words(a, t) + TQ_PERSIST_HIST_WORDS + 2 * a.persist);
}

__device__ __forceinline__ int load_acquire(const int* p)
{
    int v;
    asm volatile("ld.acquire.gpu.global.s32 %0, [%1];" : "=r"(v) : "l"(p) : "memory");
    return v;
}

// A barrier of n_ctas CTAs in two halves: persist_arrive() publishes this
// CTA's writes, persist_wait() returns once every CTA has arrived as often.
// The waiters poll with plain acquire loads, which never queue at the
// counter's atomic unit ahead of an arrival.
__device__ __forceinline__ void persist_arrive(int* bar, int& phase)
{
    __syncthreads();
    ++phase;
    if (threadIdx.x == 0) {
        __threadfence();
        atomicAdd(bar, 1);
    }
}

__device__ __forceinline__ void persist_wait(const int* bar, int n_ctas, int phase)
{
    if (threadIdx.x == 0) {
        const int target = phase * n_ctas;
        while (load_acquire(bar) < target) {
            __nanosleep(32);
        }
    }
    __syncthreads();
}

__device__ __forceinline__ void persist_barrier(int* bar, int n_ctas, int& phase)
{
    persist_arrive(bar, phase);
    persist_wait(bar, n_ctas, phase);
}

struct PersistState {
    unsigned int prefix;
    int above_shift;
    int need;
    int cnt_gt;
    int n_sel;
    int shift;
    int open;   // still descending
};

struct SmemKeyEntries {
    const unsigned int* keys;
    using Raw = unsigned int;
    static constexpr bool kCollapses = true;
    __device__ __forceinline__ Raw fetch(int i) const { return keys[i]; }
    __device__ __forceinline__ tq_select::Entry decode(Raw k, int) const { return {k, true}; }
};

// Token t's selection by `m` CTAs, this one of rank `r`: each takes an equal
// run of the token's tiles. Every CTA of the m reads the same sums and so
// derives the same digits and walks the same levels; one CTA alone needs no
// global histogram, no counts and no barrier.
// l0_summed: the level-0 histogram was summed while scoring, and the group's
// barrier after the scores ordered it (persist_group).
// When m == 1 and lv <= smem_key_cap, level 0 caches the converted uint32 keys
// in shared memory (smem_keys) so levels 1..2 and emit_index_order read zero
// bytes from global memory.
template <bool FAST_SMEM>
__device__ void persist_select(const TqIndexScoreArgs& a, int t, int row, int r, int m,
                               unsigned int* hist, tq_select::Shared& sh, PersistState& s,
                               bool l0_summed, unsigned int* smem_keys = nullptr,
                               int smem_key_cap = 0)
{
    const int lv = table_live(a, t);
    if (lv <= a.k) {
        return;
    }
    const int P = a.persist;
    const int tiles = (lv + TQ_INDEX_COLS - 1) / TQ_INDEX_COLS;
    const int c0 = (int)(((long long)tiles * r) / m) * TQ_INDEX_COLS;
    const int c1e = (int)(((long long)tiles * (r + 1)) / m) * TQ_INDEX_COLS;
    const int hi = c1e < lv ? c1e : lv;
    const int span = hi > c0 ? hi - c0 : 0;
    const bool use_smem = !l0_summed && (smem_keys != nullptr) && (span <= smem_key_cap);
    unsigned int* words = persist_token_words(a, t);
    int* bar = persist_token_bar(a, t);
    int phase = 0;
    const float* srow = a.scores + (size_t)t * (size_t)a.sc_s0;
    unsigned int prefix = 0u;
    int above_shift = 32;
    int need = a.k;
    int cnt_gt = 0;
    int n_sel = 0;
    int last_shift = 0;
    bool open = true;
    (void)s;

    auto warp_hist_add = [&](unsigned int bin) {
        const unsigned int peers = __match_any_sync(0xFFFFFFFFu, bin);
        if (bin != TQ_TOPK_NO_BIN && (threadIdx.x & 31) == (__ffs((int)peers) - 1)) {
            atomicAdd(&hist[bin], (unsigned int)__popc(peers));
        }
    };

    const int level_bits[3] = {TQ_TOPK_L0_BITS, TQ_TOPK_L1_BITS, TQ_TOPK_L2_BITS};
    const int level_base[3] = {0, 1 << TQ_TOPK_L0_BITS,
                               (1 << TQ_TOPK_L0_BITS) + (1 << TQ_TOPK_L1_BITS)};
    for (int level = 0; level < 3; ++level) {
        if (!open) {
            break;
        }
        const int bits = level_bits[level];
        const int n_bins = 1 << bits;
        const int shift = above_shift - bits;
        if (level == 0 && l0_summed) {
            const unsigned int* gh = words;
            for (int b = threadIdx.x; b < n_bins; b += TQ_TOPK_THREADS) {
                hist[b] = __ldcg(gh + b);
            }
            __syncthreads();
        } else {
        uint4* h4 = (uint4*)hist;
        const int nb4 = n_bins >> 2;
        for (int b4 = (int)threadIdx.x; b4 < nb4; b4 += TQ_TOPK_THREADS) {
            h4[b4] = make_uint4(0u, 0u, 0u, 0u);
        }
        __syncthreads();
        if constexpr (FAST_SMEM) {
            if (use_smem && (((uintptr_t)(srow + c0) & 15u) == 0u)) {
                const int n4 = span >> 2;
                const unsigned int mask = (unsigned int)(n_bins - 1);
                if (level == 0) {
                    const float4* s4 = (const float4*)(srow + c0);
                    uint4* k4 = (uint4*)smem_keys;
                    unsigned int zero_cnt = 0u;
                    const unsigned int zero_bin = 1u << (bits - 1);
                    auto add_kv = [&](const uint4& kv) {
                        const unsigned int b0 = (kv.x >> shift) & mask;
                        const unsigned int b1 = (kv.y >> shift) & mask;
                        const unsigned int b2 = (kv.z >> shift) & mask;
                        const unsigned int b3 = (kv.w >> shift) & mask;
                        if (b0 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b0], 1u);
                        if (b1 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b1], 1u);
                        if (b2 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b2], 1u);
                        if (b3 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b3], 1u);
                    };
                    int i4 = (int)threadIdx.x;
                    for (; i4 + TQ_TOPK_THREADS < n4; i4 += TQ_TOPK_THREADS * 2) {
                        const float4 fv0 = (P == 1) ? s4[i4] : __ldcg(s4 + i4);
                        const float4 fv1 =
                            (P == 1) ? s4[i4 + TQ_TOPK_THREADS] : __ldcg(s4 + i4 + TQ_TOPK_THREADS);
                        const uint4 kv0 = make_uint4(
                            tq_select::key_of(fv0.x), tq_select::key_of(fv0.y),
                            tq_select::key_of(fv0.z), tq_select::key_of(fv0.w));
                        const uint4 kv1 = make_uint4(
                            tq_select::key_of(fv1.x), tq_select::key_of(fv1.y),
                            tq_select::key_of(fv1.z), tq_select::key_of(fv1.w));
                        k4[i4] = kv0;
                        k4[i4 + TQ_TOPK_THREADS] = kv1;
                        add_kv(kv0);
                        add_kv(kv1);
                    }
                    if (i4 < n4) {
                        const float4 fv = (P == 1) ? s4[i4] : __ldcg(s4 + i4);
                        const uint4 kv = make_uint4(
                            tq_select::key_of(fv.x), tq_select::key_of(fv.y),
                            tq_select::key_of(fv.z), tq_select::key_of(fv.w));
                        k4[i4] = kv;
                        add_kv(kv);
                    }
                    const int tail_i = (n4 << 2) + (int)threadIdx.x;
                    if (tail_i < span) {
                        const unsigned int kv = tq_select::key_of(
                            P == 1 ? srow[c0 + tail_i] : __ldcg(srow + c0 + tail_i));
                        smem_keys[tail_i] = kv;
                        const unsigned int bt = (kv >> shift) & mask;
                        if (bt == zero_bin) ++zero_cnt; else atomicAdd(&hist[bt], 1u);
                    }
                    #pragma unroll
                    for (int off = 16; off > 0; off >>= 1) {
                        zero_cnt += __shfl_xor_sync(0xFFFFFFFFu, zero_cnt, off);
                    }
                    if ((threadIdx.x & 31) == 0 && zero_cnt != 0u) {
                        atomicAdd(&hist[zero_bin], zero_cnt);
                    }
                } else {
                    const uint4* k4 = (const uint4*)smem_keys;
                    const unsigned int pfx = prefix >> above_shift;
                    for (int i4 = (int)threadIdx.x; i4 < n4; i4 += TQ_TOPK_THREADS) {
                        const uint4 kv = k4[i4];
                        if ((kv.x >> above_shift) == pfx)
                            atomicAdd(&hist[(kv.x >> shift) & mask], 1u);
                        if ((kv.y >> above_shift) == pfx)
                            atomicAdd(&hist[(kv.y >> shift) & mask], 1u);
                        if ((kv.z >> above_shift) == pfx)
                            atomicAdd(&hist[(kv.z >> shift) & mask], 1u);
                        if ((kv.w >> above_shift) == pfx)
                            atomicAdd(&hist[(kv.w >> shift) & mask], 1u);
                    }
                    const int tail_i = (n4 << 2) + (int)threadIdx.x;
                    if (tail_i < span) {
                        const unsigned int kv = smem_keys[tail_i];
                        if ((kv >> above_shift) == pfx) atomicAdd(&hist[(kv >> shift) & mask], 1u);
                    }
                }
            } else if (!use_smem && (((uintptr_t)(srow + c0) & 15u) == 0u)) {
                const int n4 = span >> 2;
                const unsigned int mask = (unsigned int)(n_bins - 1);
                const float4* s4 = (const float4*)(srow + c0);
                if (level == 0) {
                    unsigned int zero_cnt = 0u;
                    const unsigned int zero_bin = 1u << (bits - 1);
                    auto add_fv = [&](const float4& fv) {
                        const unsigned int b0 = (tq_select::key_of(fv.x) >> shift) & mask;
                        const unsigned int b1 = (tq_select::key_of(fv.y) >> shift) & mask;
                        const unsigned int b2 = (tq_select::key_of(fv.z) >> shift) & mask;
                        const unsigned int b3 = (tq_select::key_of(fv.w) >> shift) & mask;
                        if (b0 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b0], 1u);
                        if (b1 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b1], 1u);
                        if (b2 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b2], 1u);
                        if (b3 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b3], 1u);
                    };
                    int i4 = (int)threadIdx.x;
                    for (; i4 + TQ_TOPK_THREADS < n4; i4 += TQ_TOPK_THREADS * 2) {
                        const float4 fv0 = (P == 1) ? s4[i4] : __ldcg(s4 + i4);
                        const float4 fv1 =
                            (P == 1) ? s4[i4 + TQ_TOPK_THREADS] : __ldcg(s4 + i4 + TQ_TOPK_THREADS);
                        add_fv(fv0);
                        add_fv(fv1);
                    }
                    if (i4 < n4) {
                        add_fv((P == 1) ? s4[i4] : __ldcg(s4 + i4));
                    }
                    const int tail_i = (n4 << 2) + (int)threadIdx.x;
                    if (tail_i < span) {
                        const unsigned int bt =
                            (tq_select::key_of(P == 1 ? srow[c0 + tail_i] : __ldcg(srow + c0 + tail_i))
                             >> shift)
                            & mask;
                        if (bt == zero_bin) ++zero_cnt; else atomicAdd(&hist[bt], 1u);
                    }
                    #pragma unroll
                    for (int off = 16; off > 0; off >>= 1) {
                        zero_cnt += __shfl_xor_sync(0xFFFFFFFFu, zero_cnt, off);
                    }
                    if ((threadIdx.x & 31) == 0 && zero_cnt != 0u) {
                        atomicAdd(&hist[zero_bin], zero_cnt);
                    }
                } else {
                    const unsigned int pfx = prefix >> above_shift;
                    for (int i4 = (int)threadIdx.x; i4 < n4; i4 += TQ_TOPK_THREADS) {
                        const float4 fv = (P == 1) ? s4[i4] : __ldcg(s4 + i4);
                        const unsigned int k0 = tq_select::key_of(fv.x);
                        const unsigned int k1 = tq_select::key_of(fv.y);
                        const unsigned int k2 = tq_select::key_of(fv.z);
                        const unsigned int k3 = tq_select::key_of(fv.w);
                        if ((k0 >> above_shift) == pfx) atomicAdd(&hist[(k0 >> shift) & mask], 1u);
                        if ((k1 >> above_shift) == pfx) atomicAdd(&hist[(k1 >> shift) & mask], 1u);
                        if ((k2 >> above_shift) == pfx) atomicAdd(&hist[(k2 >> shift) & mask], 1u);
                        if ((k3 >> above_shift) == pfx) atomicAdd(&hist[(k3 >> shift) & mask], 1u);
                    }
                    const int tail_i = (n4 << 2) + (int)threadIdx.x;
                    if (tail_i < span) {
                        const unsigned int kv =
                            tq_select::key_of(P == 1 ? srow[c0 + tail_i] : __ldcg(srow + c0 + tail_i));
                        if ((kv >> above_shift) == pfx) atomicAdd(&hist[(kv >> shift) & mask], 1u);
                    }
                }
            } else {
                for (int i0 = c0; i0 < hi; i0 += TQ_TOPK_THREADS) {
                    const int i = i0 + (int)threadIdx.x;
                    unsigned int bin = TQ_TOPK_NO_BIN;
                    if (i < hi) {
                        unsigned int key;
                        if (use_smem) {
                            if (level == 0) {
                                key = tq_select::key_of(P == 1 ? srow[i] : __ldcg(srow + i));
                                smem_keys[i - c0] = key;
                            } else {
                                key = smem_keys[i - c0];
                            }
                        } else {
                            key = tq_select::key_of(P == 1 ? srow[i] : __ldcg(srow + i));
                        }
                        const bool in =
                            above_shift >= 32 || (key >> above_shift) == (prefix >> above_shift);
                        if (in) {
                            bin = (key >> shift) & (unsigned int)(n_bins - 1);
                        }
                    }
                    warp_hist_add(bin);
                }
            }
        } else {
            for (int i0 = c0; i0 < hi; i0 += TQ_TOPK_THREADS) {
                const int i = i0 + (int)threadIdx.x;
                unsigned int bin = TQ_TOPK_NO_BIN;
                if (i < hi) {
                    unsigned int key;
                    if (use_smem) {
                        if (level == 0) {
                            key = tq_select::key_of(P == 1 ? srow[i] : __ldcg(srow + i));
                            smem_keys[i - c0] = key;
                        } else {
                            key = smem_keys[i - c0];
                        }
                    } else {
                        key = tq_select::key_of(P == 1 ? srow[i] : __ldcg(srow + i));
                    }
                    const bool in =
                        above_shift >= 32 || (key >> above_shift) == (prefix >> above_shift);
                    if (in) {
                        bin = (key >> shift) & (unsigned int)(n_bins - 1);
                    }
                }
                warp_hist_add(bin);
            }
        }
        __syncthreads();
        if (m > 1) {
            // This CTA's histogram added to the token's; every CTA reads the sums.
            unsigned int* gh = words + level_base[level];
            for (int b = threadIdx.x; b < n_bins; b += TQ_TOPK_THREADS) {
                const unsigned int v = hist[b];
                if (v != 0u) {
                    atomicAdd(gh + b, v);
                }
            }
            __threadfence();
            persist_barrier(bar, m, phase);
            for (int b = threadIdx.x; b < n_bins; b += TQ_TOPK_THREADS) {
                hist[b] = __ldcg(gh + b);
            }
            __syncthreads();
        }
        }
        tq_select::find_digit(hist, n_bins, need, level == 0, sh);
        const int next_need = sh.need;
        const int digit = sh.digit;
        const int above = sh.above;
        const int at = sh.at;
        if (level == 0) {
            n_sel = next_need;
        }
        if (next_need == 0) {
            need = 0;
            open = false;
        } else {
            cnt_gt += above;
            need = next_need - above;
            prefix |= ((unsigned int)digit) << shift;
            above_shift = shift;
            last_shift = shift;
            if (need == at || level == 2) {
                open = false;
            }
        }
    }

    // Each CTA's count of its selected columns, then the index-order write.
    PersistState st;
    st.prefix = prefix;
    st.above_shift = above_shift;
    st.need = need;
    st.cnt_gt = cnt_gt;
    st.n_sel = n_sel;
    st.shift = last_shift;
    st.open = 0;
    int bg = 0;
    int be = 0;
    if (m > 1) {
        const unsigned int ph = st.prefix >> st.shift;
        int gt = 0;
        int eq = 0;
        if (st.n_sel > 0) {
            for (int i = c0 + (int)threadIdx.x; i < hi; i += TQ_TOPK_THREADS) {
                const unsigned int h =
                    (use_smem ? smem_keys[i - c0] : tq_select::key_of(__ldcg(srow + i))) >> st.shift;
                gt += h > ph ? 1 : 0;
                eq += h == ph ? 1 : 0;
            }
        }
        const tq_select::Scan sg = tq_select::scan_sum(gt, sh.warp_sums);
        const tq_select::Scan se = tq_select::scan_sum(eq, sh.warp_sums);
        unsigned int* cw = words + TQ_PERSIST_HIST_WORDS;
        if (threadIdx.x == 0) {
            cw[r] = (unsigned int)sg.total;
            cw[P + r] = (unsigned int)se.total;
        }
        __threadfence();
        persist_barrier(bar, m, phase);
        for (int q = threadIdx.x; q < r; q += TQ_TOPK_THREADS) {
            bg += (int)__ldcg(cw + q);
            be += (int)__ldcg(cw + P + q);
        }
        bg = tq_select::scan_sum(bg, sh.warp_sums).total;
        be = tq_select::scan_sum(be, sh.warp_sums).total;
    }
    if (st.n_sel > 0 && c0 < hi) {
        tq_select::Threshold th;
        th.prefix = st.prefix;
        th.shift = st.shift;
        th.need = st.need;
        th.cnt_gt = st.cnt_gt;
        th.n_sel = st.n_sel;
        const PageEmitter emit{&a, t, row};
        if (use_smem) {
            if constexpr (FAST_SMEM) {
                // Vectorized 8-keys/thread (2x uint4) SMEM index-order emitter:
                // 2048 keys per sweep (2 sweeps at lv=4066) with one packed
                // scan_sum per sweep and zero __ballot_sync traffic.
                const int tid = (int)threadIdx.x;
                const uint4* k4 = (const uint4*)smem_keys;
                const unsigned int ph = th.prefix >> th.shift;
                int carry_gt = bg;
                int carry_eq = be;
                for (int base = 0; base < span && (carry_gt < th.cnt_gt || carry_eq < th.need);
                     base += TQ_TOPK_THREADS * 8) {
                    const int i0 = base + tid * 8;
                    unsigned int gt_bits = 0u;
                    unsigned int eq_bits = 0u;
                    if (i0 + 7 < span) {
                        const uint4 v0 = k4[(i0 >> 2)];
                        const uint4 v1 = k4[(i0 >> 2) + 1];
                        const unsigned int ks[8] = {
                            v0.x, v0.y, v0.z, v0.w, v1.x, v1.y, v1.z, v1.w};
#pragma unroll
                        for (int b = 0; b < 8; ++b) {
                            const unsigned int hi_k = ks[b] >> th.shift;
                            if (hi_k > ph) gt_bits |= (1u << b);
                            else if (hi_k == ph) eq_bits |= (1u << b);
                        }
                    } else {
                        for (int b = 0; b < 8; ++b) {
                            if (i0 + b < span) {
                                const unsigned int hi_k = smem_keys[i0 + b] >> th.shift;
                                if (hi_k > ph) gt_bits |= (1u << b);
                                else if (hi_k == ph) eq_bits |= (1u << b);
                            }
                        }
                    }
                    const int packed = (__popc(gt_bits) << 16) | __popc(eq_bits);
                    const tq_select::Scan sc = tq_select::scan_sum(packed, sh.warp_sums);
                    int gt_pos = carry_gt + (sc.excl >> 16);
                    int eq_pos = carry_eq + (sc.excl & 0xFFFF);
                    unsigned int sel_bits = gt_bits | eq_bits;
                    while (sel_bits != 0u) {
                        const int b = __ffs((int)sel_bits) - 1;
                        sel_bits &= sel_bits - 1u;
                        if ((gt_bits >> b) & 1u) {
                            emit(gt_pos + (eq_pos < th.need ? eq_pos : th.need), c0 + i0 + b);
                            ++gt_pos;
                        } else {
                            if (eq_pos < th.need) {
                                emit(gt_pos + eq_pos, c0 + i0 + b);
                            }
                            ++eq_pos;
                        }
                    }
                    carry_gt += sc.total >> 16;
                    carry_eq += sc.total & 0xFFFF;
                }
            } else {
                const SmemKeyEntries entries{smem_keys};
                tq_select::emit_index_order(
                    entries, hi - c0, th, sh,
                    [&](int rank, int i, unsigned int) { emit(rank, c0 + i); }, bg, be);
            }
        } else {
            const ScratchEntries entries{a.scores + (size_t)t * (size_t)a.sc_s0 + c0};
            tq_select::emit_index_order(
                entries, hi - c0, th, sh, [&](int rank, int i, unsigned int) { emit(rank, c0 + i); },
                bg, be);
        }
    }
    if (m > 1) {
        __syncthreads();
    }
    if (r == 0) {
        finish_token(a, t, row, st.n_sel);
    }
    if (m > 1) {
        __syncthreads();
    }
}

// RING: the key tiles double-buffer through cp.async (TqIndexScoreArgs::ring),
// in an instantiation of its own so the synchronous walk compiles without it.
template <bool RING>
__device__ void persist_group(const TqIndexScoreArgs& a, int g, int start, int row, int n_tok,
                              int max_live, __nv_bfloat16* qs, unsigned char* tile_smem,
                              tq_select::Shared& sh, PersistState* st)
{
    const int P = a.persist;
    const int p = blockIdx.y;
    const int tiles = (max_live + TQ_INDEX_COLS - 1) / TQ_INDEX_COLS;
    const size_t q_bytes = (size_t)((unsigned char*)tile_smem - (unsigned char*)qs);
    const size_t ring_bytes =
        (a.ring > 0 && a.ring_n > 0) ? (size_t)a.ring_n * (size_t)a.ring : 0u;
    const size_t l0_end =
        a.l0_off > 0 ? (size_t)a.l0_off + (size_t)(1 << TQ_TOPK_L0_BITS) * 4 : 0u;
    size_t tail_bytes = ring_bytes > (size_t)TQ_TOPK_MAX_BINS * 4
                            ? ring_bytes
                            : (size_t)TQ_TOPK_MAX_BINS * 4;
    if (l0_end > tail_bytes) {
        tail_bytes = l0_end;
    }
    const size_t total_smem = q_bytes + tail_bytes;
    unsigned int* const sel_hist = (unsigned int*)qs;
    unsigned int* const smem_keys = sel_hist + TQ_TOPK_MAX_BINS;
    const int smem_key_cap =
        total_smem > (size_t)TQ_TOPK_MAX_BINS * 4
            ? (int)((total_smem - (size_t)TQ_TOPK_MAX_BINS * 4) / sizeof(unsigned int))
            : 0;
    // For single-token decode groups (n_tok == 1, P > 1): when live columns
    // fit in one CTA's shared memory (smem_key_cap, ~10k pages = ~40k tokens),
    // select on CTA 0 alone with zero multi-CTA selection barriers and
    // vectorized float4/uint4 SMEM histograms. Above smem_key_cap, bound
    // selection to 16 CTAs so each CTA still caches its slice in SMEM.
    const bool fast_1tok = (P > 1) && (n_tok == 1);
    const int max_1cta = smem_key_cap < 6144 ? smem_key_cap : 6144;
    const int active_P = fast_1tok ? (tiles < P ? tiles : P) : P;
    int sel_P = P;
    if (fast_1tok) {
        if (max_live <= max_1cta) {
            sel_P = 1;
        } else {
            sel_P = 16;
            if (sel_P > active_P) sel_P = active_P;
            if (sel_P < 1) sel_P = 1;
        }
        if (p >= active_P) {
            return;
        }
    }
    const int t0 = (p < active_P) ? (int)(((long long)tiles * p) / active_P) : tiles;
    const int t1 = (p < active_P) ? (int)(((long long)tiles * (p + 1)) / active_P) : tiles;
    const int D = a.dim;
    const int ld = D + TQ_INDEX_PAD;
    const int rows = n_tok * a.heads;
    const int rows_pad = (rows + 15) & ~15;
    __nv_bfloat16* ks = (__nv_bfloat16*)tile_smem;
    float* acc_s = (float*)tile_smem;
    int* bar = a.counters + g;
    int* gone = a.counters + gridDim.x + (size_t)g * (size_t)a.max_chunks;
    int phase = 0;

    if (fast_1tok) {
        if (sel_P > 1 && p < sel_P) {
            unsigned int* w = persist_token_words(a, start);
            const int lo = (int)(((long long)TQ_PERSIST_HIST_WORDS * p) / sel_P);
            const int hi = (int)(((long long)TQ_PERSIST_HIST_WORDS * (p + 1)) / sel_P);
            for (int i = lo + (int)threadIdx.x; i < hi; i += TQ_TOPK_THREADS) {
                w[i] = 0u;
            }
            if (p == 0 && threadIdx.x == 0) {
                *persist_token_bar(a, start) = 0;
            }
        }
    }
    // For multi-token persistent groups (n_tok > 1, P > n_tok), only the
    // selecting CTAs of each token (at most 16 per token, or 1 when max_live
    // fits in SMEM) zero that token's histogram before scoring; the single
    // post-scoring persist_barrier orders the zeroing before persist_select,
    // avoiding an extra full-grid barrier.
    if (!fast_1tok && P > n_tok && max_live > max_1cta) {
        for (int j = 0; j < n_tok; ++j) {
            const int lo = (int)(((long long)P * j) / n_tok);
            const int hi = (int)(((long long)P * (j + 1)) / n_tok);
            const int avail = hi - lo;
            const int sel_m = avail < 16 ? avail : 16;
            if (sel_m > 1 && p >= lo && p < lo + sel_m) {
                const int r = p - lo;
                unsigned int* w = persist_token_words(a, start + j);
                const int wlo = (int)(((long long)TQ_PERSIST_HIST_WORDS * r) / sel_m);
                const int whi = (int)(((long long)TQ_PERSIST_HIST_WORDS * (r + 1)) / sel_m);
                for (int i = wlo + (int)threadIdx.x; i < whi; i += TQ_TOPK_THREADS) {
                    w[i] = 0u;
                }
                if (r == 0 && threadIdx.x == 0) {
                    *persist_token_bar(a, start + j) = 0;
                }
            }
        }
    }
    // One token's level-0 histogram summed as its scores are written: its
    // selection's CTAs and column runs are the scoring's (persist_select).
    unsigned int* l0 =
        !fast_1tok && a.l0_off > 0 && n_tok == 1 ? (unsigned int*)(tile_smem + a.l0_off)
                                                 : nullptr;
    if (l0 != nullptr) {
        for (int b = threadIdx.x; b < (1 << TQ_TOPK_L0_BITS); b += TQ_TOPK_THREADS) {
            l0[b] = 0u;
        }
    }
    // int8 keys score on the s8 tensor cores from the queries' int8 codes
    // staged directly at qs (no bf16 qs buffer), followed by q_hw. FP8 keys
    // (key_fmt 3) scale qs in place to exact fp16 with q_unscale + q_hw after.
    unsigned char* q8 = RING && a.key_fmt == 2 ? (unsigned char*)qs : nullptr;
    float* q_unscale =
        RING && a.key_fmt == 3 ? (float*)((unsigned char*)qs + (size_t)rows_pad * ld * 2)
                               : nullptr;
    float* q_hw = q8 != nullptr        ? (float*)(q8 + (size_t)rows_pad * TQ_INDEX_S8_SLOT)
                  : q_unscale != nullptr ? q_unscale + TQ_INDEX_MAX_ROWS
                                         : nullptr;
    // With a ring, tile c + 1's raw keys are in flight while tile c is
    // rotated and scored; its page index is read a tile further ahead still.
    // int8/fp8 keys ring through a.ring_n slots, a.ring_n - 1 tiles in flight,
    // and score into an accumulator area of their own past the slots.
    int page = 0;
    const int S = a.ring_n;
    if (q8 != nullptr || q_unscale != nullptr) {
        for (int i = 0; i < S - 1; ++i) {
            if (t0 + i < t1) {
                const int pg = tile_page(a, row, start, t0 + i, max_live);
                unsigned char* dst = tile_smem + (size_t)i * (size_t)a.ring;
                if (q8 != nullptr) {
                    fetch_keys_s8(a, dst, t0 + i, max_live, pg);
                } else {
                    fetch_keys_fp8(a, dst, t0 + i, max_live, pg);
                }
            }
            tq_mma::cp_async_commit();
        }
        page = t0 + S - 1 < t1 ? tile_page_raw(a, row, start, t0 + S - 1, max_live) : 0;
        acc_s = (float*)(tile_smem + (size_t)S * (size_t)a.ring);
    } else if constexpr (RING) {
        if (t0 < t1) {
            fetch_keys(a, ks, t0, max_live, ld, tile_page(a, row, start, t0, max_live));
            tq_mma::cp_async_commit();
            page = tile_page_raw(a, row, start, t0 + 1, max_live);
        }
    }
    // The first tiles' keys are in flight while the queries are staged.
    if (t0 < t1) {
        if (q8 != nullptr) {
            stage_queries_s8(a, q8, q_hw, start, rows, rows_pad);
        } else {
            stage_queries(a, qs, start, rows, rows_pad, ld);
            if (q_unscale != nullptr) {
                scale_queries_f16(a, qs, q_unscale, q_hw, start, rows, rows_pad, ld);
            }
        }
    }
    const bool direct_h4 =
        RING && (q8 != nullptr || q_unscale != nullptr) && a.heads == 4 && l0 == nullptr;
    int cur_slot = 0;
    int nx_slot = S > 1 ? S - 1 : 0;
    for (int c = t0; c < t1; ++c) {
        __syncthreads();
        if (q8 != nullptr || q_unscale != nullptr) {
            const int nx = c + S - 1;
            if (nx < t1) {
                unsigned char* dst = tile_smem + (size_t)nx_slot * (size_t)a.ring;
                if (q8 != nullptr) {
                    fetch_keys_s8(a, dst, nx, max_live, clamp_page(a, page));
                } else {
                    fetch_keys_fp8(a, dst, nx, max_live, clamp_page(a, page));
                }
            }
            tq_mma::cp_async_commit();
            page = nx + 1 < t1 ? tile_page_raw(a, row, start, nx + 1, max_live) : 0;
            if (S == 2) {
                tq_mma::cp_async_wait<1>();
            } else if (S == 3) {
                tq_mma::cp_async_wait<2>();
            } else {
                tq_mma::cp_async_wait<3>();
            }
            __syncthreads();
            const unsigned char* cur = tile_smem + (size_t)cur_slot * (size_t)a.ring;
            if (++cur_slot == S) cur_slot = 0;
            if (++nx_slot == S) nx_slot = 0;
            if (direct_h4) {
                if (q8 != nullptr) {
                    score_tile_s8<true>(a, q8, q_hw, cur, acc_s, n_tok, rows_pad, c, start);
                } else {
                    score_tile_fp8<true>(a, (const __half*)qs, q_unscale, q_hw, cur, acc_s, n_tok,
                                         rows_pad, ld, c, start);
                }
                continue;
            }
            if (q8 != nullptr) {
                score_tile_s8(a, q8, q_hw, cur, acc_s, n_tok, rows_pad);
            } else {
                score_tile_fp8(a, (const __half*)qs, q_unscale, q_hw, cur, acc_s, n_tok, rows_pad,
                               ld);
            }
            __syncthreads();
        } else if constexpr (RING) {
            __nv_bfloat16* cur = (__nv_bfloat16*)(tile_smem + (size_t)((c - t0) & 1) * (size_t)a.ring);
            __nv_bfloat16* nxt = (__nv_bfloat16*)(tile_smem + (size_t)((c - t0 + 1) & 1) * (size_t)a.ring);
            if (c + 1 < t1) {
                fetch_keys(a, nxt, c + 1, max_live, ld, clamp_page(a, page));
            }
            tq_mma::cp_async_commit();
            page = c + 2 < t1 ? tile_page_raw(a, row, start, c + 2, max_live) : 0;
            tq_mma::cp_async_wait<1>();
            __syncthreads();
            rotate_keys(a, cur, row, c, max_live, ld);
            __syncthreads();
            acc_s = (float*)cur;
            score_tile(qs, cur, acc_s, rows_pad, D, ld);
        } else {
            (void)page;
            stage_keys(a, ks, row, start, c, max_live, ld, tile_page(a, row, start, c, max_live));
            __syncthreads();
            score_tile(qs, ks, acc_s, rows_pad, D, ld);
        }
        for (int idx = threadIdx.x; idx < n_tok * TQ_INDEX_COLS; idx += TQ_TOPK_THREADS) {
            const int j = idx / TQ_INDEX_COLS;
            const int n = idx - j * TQ_INDEX_COLS;
            const int t = start + j;
            const int w = c * TQ_INDEX_COLS + n;
            const int lv = table_live(a, t);
            const bool on = lv > a.k && w < lv;
            float v = 0.f;
            if (on) {
                v = ((q8 != nullptr || q_unscale != nullptr) && a.heads == 4)
                        ? acc_s[(size_t)j * TQ_INDEX_COLS + n]
                        : tile_score(a, acc_s, j, t, n);
                a.scores[(size_t)t * (size_t)a.sc_s0 + w] = v;
            }
            if (l0 != nullptr) {
                // n_tok == 1: threads [0, TQ_INDEX_COLS) take this, whole warps.
                const unsigned int bin = on ? tq_select::key_of(v) >> (32 - TQ_TOPK_L0_BITS)
                                            : TQ_TOPK_NO_BIN;
                const unsigned int peers = __match_any_sync(0xFFFFFFFFu, bin);
                if (bin != TQ_TOPK_NO_BIN && (threadIdx.x & 31) == (__ffs((int)peers) - 1)) {
                    atomicAdd(&l0[bin], (unsigned int)__popc(peers));
                }
            }
        }
    }
    if (fast_1tok) {
        if constexpr (RING) {
            tq_mma::cp_async_wait<0>();
        }
        __syncthreads();
        if (threadIdx.x == 0) {
            __threadfence();
            atomicAdd(bar, 1);
        }
        if (p >= sel_P) {
            return;
        }
        if (threadIdx.x == 0) {
            while (load_acquire(bar) < active_P) {
                __nanosleep(16);
            }
            if (sel_P == 1) {
                *bar = 0;
                __threadfence();
            }
        }
        __syncthreads();
        persist_select<RING>(a, start, row, p, sel_P, sel_hist, sh, *st, false, smem_keys,
                             smem_key_cap);
        if (sel_P > 1) {
            __syncthreads();
            if (threadIdx.x == 0) {
                __threadfence();
                if (atomicAdd(gone, 1) == sel_P - 1) {
                    *bar = 0;
                    *gone = 0;
                    __threadfence();
                }
            }
        }
        return;
    }

    if (P > 1) {
        if constexpr (RING) {
            tq_mma::cp_async_wait<0>();
        }
        __threadfence();
        persist_barrier(bar, P, phase);  // scores written and histograms zeroed
    } else {
        if constexpr (RING) {
            tq_mma::cp_async_wait<0>();
        }
        __syncthreads();
    }

    // Each token selects on a bounded share of the group's CTAs of its own
    // (1 CTA when live columns fit in SMEM, otherwise at most 16 CTAs so each
    // CTA still caches its slice in SMEM via smem_keys).
    for (int j = 0; j < n_tok; ++j) {
        const int lo = (int)(((long long)P * j) / n_tok);
        int hi = (int)(((long long)P * (j + 1)) / n_tok);
        hi = hi > lo ? hi : lo + 1;
        const int avail = hi - lo;
        const int sel_m = (avail == 1 || max_live <= max_1cta) ? 1 : (avail < 16 ? avail : 16);
        if (p >= lo && p < lo + sel_m) {
            persist_select<RING>(a, start + j, row, p - lo, sel_m, sel_hist, sh, *st, false,
                                 smem_keys, smem_key_cap);
        }
    }
    // The last CTA out rewinds the group's barrier for the next launch.
    if (P > 1) {
        __syncthreads();
        if (threadIdx.x == 0) {
            __threadfence();
            if (atomicAdd(gone, 1) == P - 1) {
                *bar = 0;
                *gone = 0;
                __threadfence();
            }
        }
    }
}
#endif

}  // namespace

// One warp per pooled key (TqIndexKeyStoreArgs), four channels per lane, the
// layout the Hadamard takes: the key is rotated as the score kernel rotates a
// key (rotated_key8: fp32 products, rounded to bf16), then stored as int8.
__device__ __forceinline__ void index_key_store(const TqIndexKeyStoreArgs& a)
{
    const int lane = threadIdx.x & 31;
    const int r = (int)blockIdx.x * TQ_TOPK_WARPS + ((int)threadIdx.x >> 5);
    const bool valid = r < a.n;
    tkv_pdl_wait();
    int page = -1;
    int pos_in_page = 0;
    float x[4];
    const __nv_bfloat16* src = valid ? ((const __nv_bfloat16*)a.rows + (size_t)r * (size_t)a.rows_s0) : nullptr;
    if (a.index_view != nullptr) {
        uint2 raw2 = make_uint2(0u, 0u);
        __nv_bfloat16* pg_base = nullptr;
        bool write_ok = false;
        if (valid) {
            const int64_t slot = a.slots_is_i64 ? ((const int64_t*)a.slots)[r]
                                                : (int64_t)((const int*)a.slots)[r];
            if (slot >= 0) {
                page = (int)(slot / a.ratio);
                pos_in_page = (int)(slot - (int64_t)page * a.ratio);
                if (page >= 0 && page < a.num_pages) {
                    raw2 = *(const uint2*)(src + 4 * lane);
                    pg_base = (__nv_bfloat16*)a.index_view + (size_t)page * (size_t)a.index_s0;
                    *(uint2*)(pg_base + (size_t)pos_in_page * (size_t)a.index_s1 + 4 * lane) = raw2;
                    write_ok = true;
                }
            }
        }
        // Multi-token single-CTA verify (1 < n <= TQ_TOPK_WARPS): multiple tokens may
        // land on the same page, so ensure all raw_key writes in the CTA are visible
        // before any warp mean-pools its page.
        if (a.n > 1 && a.n <= TQ_TOPK_WARPS) {
            __threadfence_block();
            __syncthreads();
        }
        if (!write_ok) {
            tkv_pdl_launch_dependents();
            return;
        }
        const __nv_bfloat162* rbf = reinterpret_cast<const __nv_bfloat162*>(&raw2);
        const float2 rlo = __bfloat1622float2(rbf[0]);
        const float2 rhi = __bfloat1622float2(rbf[1]);
        float sum[4] = {rlo.x, rlo.y, rhi.x, rhi.y};
        for (int s = 0; s < a.ratio; ++s) {
            if (s == pos_in_page) {
                continue;
            }
            const uint2 v2 = *(const uint2*)(pg_base + (size_t)s * (size_t)a.index_s1 + 4 * lane);
            const __nv_bfloat162* vbf = reinterpret_cast<const __nv_bfloat162*>(&v2);
            const float2 vlo = __bfloat1622float2(vbf[0]);
            const float2 vhi = __bfloat1622float2(vbf[1]);
            sum[0] += vlo.x;
            sum[1] += vlo.y;
            sum[2] += vhi.x;
            sum[3] += vhi.y;
        }
        const float inv_r = 1.0f / (float)a.ratio;
        float ssq = 0.0f;
#pragma unroll
        for (int j = 0; j < 4; ++j) {
            x[j] = __bfloat162float(__float2bfloat16(sum[j] * inv_r));
            ssq += x[j] * x[j];
        }
#pragma unroll
        for (int off = 16; off > 0; off >>= 1) {
            ssq += __shfl_xor_sync(0xFFFFFFFFu, ssq, off);
        }
        const float rstd = rsqrtf(ssq * (1.0f / 128.0f) + a.eps);
        const float4 fw = *(const float4*)(a.norm_w + 4 * lane);
        const float w[4] = {fw.x, fw.y, fw.z, fw.w};
#pragma unroll
        for (int j = 0; j < 4; ++j) {
            x[j] = __bfloat162float(__float2bfloat16(x[j] * rstd * w[j]));
        }
    } else {
        if (!valid) {
            tkv_pdl_launch_dependents();
            return;
        }
        page = a.pages[r];
        if (page < 0 || page >= a.num_pages) {
            tkv_pdl_launch_dependents();
            return;
        }
        const float2 lo = __bfloat1622float2(*(const __nv_bfloat162*)(src + 4 * lane));
        const float2 hi = __bfloat1622float2(*(const __nv_bfloat162*)(src + 4 * lane + 2));
        x[0] = lo.x;
        x[1] = lo.y;
        x[2] = hi.x;
        x[3] = hi.y;
    }
    const bool rope = a.rot > 0 && (a.inv_freq != nullptr || a.cos != nullptr);
    const int half = a.rot >> 1;
    const int hl = half >> 2;
    const int partner = lane < hl ? lane + hl : (lane < 2 * hl ? lane - hl : lane);
    float o[4];
#pragma unroll
    for (int j = 0; j < 4; ++j) {
        o[j] = __shfl_sync(0xFFFFFFFFu, x[j], partner);
    }
    if (rope && 4 * lane < a.rot) {
#pragma unroll
        for (int j = 0; j < 4; ++j) {
            const int d = 4 * lane + j;
            float c, sn;
            if (a.inv_freq != nullptr) {
                const float f = __ldg(a.inv_freq + (d < half ? d : d - half));
                key_sincos(__fmul_rn((float)a.positions[r], f), c, sn);
                if (a.rope_is_bf16) {
                    c = __bfloat162float(__float2bfloat16(c));
                    sn = __bfloat162float(__float2bfloat16(sn));
                }
            } else {
                const size_t idx = (size_t)r * (size_t)a.rope_s0 + d;
                c = load_rope(a.cos, a.rope_is_bf16, idx);
                sn = load_rope(a.sin, a.rope_is_bf16, idx);
            }
            const float sign = d < half ? -1.f : 1.f;
            x[j] = __bfloat162float(__float2bfloat16(x[j] * c + sign * o[j] * sn));
        }
    }
    tkv::tq_had128_warp(x, lane);
    tkv::tq_had128_warp_normalize(x);
    float scale;
    const uint32_t codes = s8_group_codes(x, scale);
    unsigned char* slot = a.out + (size_t)page * (size_t)a.out_s0;
    *(uint32_t*)(slot + 4 * lane) = codes;
    if ((lane & (TQ_INDEX_S8_GROUP / 4 - 1)) == 0) {
        ((float*)(slot + TQ_INDEX_MAX_DIM))[lane / (TQ_INDEX_S8_GROUP / 4)] = scale;
    }
    tkv_pdl_launch_dependents();
}

// Two resident CTAs: the staged queries plus the key tile hold about a third
// of an SM's shared memory, so shared memory, not registers, bounds the
// kernel's residency, and the register budget that floor leaves keeps both
// paths free of spills (tests/kernels/test_sparse_topk_kernel.py).
//
// Two paths, chosen by the host from the workspace (sparse_index_score):
// * scores materialised (n_chunks == 0): a step whose rows fit the workspace
//   whole. One CTA scores one column tile for a group; the last tile of a
//   chunk selects for it, and a split group's last chunk merges (chunk_tiles).
//   Every tile runs at once, which a step of few groups (decode, verify) needs.
// * streamed (n_chunks > 0): a step whose rows do not fit. One CTA owns one
//   chunk of a group's columns, stages the group's queries once and walks the
//   chunk's tiles through the tokens' candidate slots ("streaming selection");
//   the groups of a wide step fill the device on their own.
// RING: the persistent path's ring instantiation (persist_group), launched
// only for it; the other paths compile into the plain kernel alone.
template <bool RING>
__device__ __forceinline__ void index_score(const TqIndexScoreArgs& a)
{
    extern __shared__ __align__(128) unsigned char tq_index_smem[];
    __shared__ tq_select::Shared sh;
    __shared__ int s_last;
    __shared__ unsigned int s_min;
    __shared__ int s_cnt[TQ_INDEX_MAX_ROWS];
    __shared__ unsigned int s_tau[TQ_INDEX_MAX_ROWS];
    __shared__ int s_on[TQ_INDEX_MAX_ROWS];
    __shared__ int s_need_compact;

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
        if (units_of(a, lv) > a.k && lv > max_live) {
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
            if (sel_live(a, start + j) <= a.k) {
                emit_all_live(a, start + j, row);
            }
        }
    }
    const int tiles = (max_live + TQ_INDEX_COLS - 1) / TQ_INDEX_COLS;

#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 800
    const int D = a.dim;
    const int ld = D + TQ_INDEX_PAD;
    const int rows = n_tok * a.heads;
    const int rows_pad = (rows + 15) & ~15;
    // The queries come first (ringing int8 keys, their int8 codes + 256-byte
    // head_weights table directly with no bf16 qs; ringing fp8 keys, their
    // 512-byte unscale + head_weights tables after qs); the key tile, its
    // accumulators and the selection's histogram take turns after them.
    __nv_bfloat16* qs = (__nv_bfloat16*)tq_index_smem;
    unsigned char* tile_smem =
        tq_index_smem
        + (RING && a.key_fmt == 2 ? (size_t)rows_pad * TQ_INDEX_S8_SLOT + 256u
           : (size_t)rows_pad * ld * 2 + (RING && a.key_fmt == 3 ? 512u : 0u));
    __nv_bfloat16* ks = (__nv_bfloat16*)tile_smem;
    float* acc_s = (float*)tile_smem;
    unsigned int* hist = (unsigned int*)tile_smem;

    if (a.persist > 0) {
        if (max_live == 0) {
            return;  // every token of the group was emitted whole, on every CTA alike
        }
        __shared__ PersistState s_st;
        persist_group<RING>(a, g, start, row, n_tok, max_live, qs, tile_smem, sh, &s_st);
        return;
    }
    if constexpr (RING) {
        if (a.n_chunks == 0) {
            return;
        }
    } else if (a.n_chunks == 0) {
        // ── scores materialised ──
        if (c >= tiles) {
            return;
        }
        stage_queries(a, qs, start, rows, rows_pad, ld);
        stage_keys(a, ks, row, start, c, max_live, ld, tile_page(a, row, start, c, max_live));
        __syncthreads();
        score_tile(qs, ks, acc_s, rows_pad, D, ld);
        const int ucols = TQ_INDEX_COLS / a.unit;
        for (int idx = threadIdx.x; idx < n_tok * ucols; idx += TQ_TOPK_THREADS) {
            const int j = idx / ucols;
            const int nu = idx - j * ucols;
            const int t = start + j;
            const int u = c * ucols + nu;
            const int lv = table_live(a, t);
            const int lvu = units_of(a, lv);
            if (lvu <= a.k || u >= lvu) {
                continue;
            }
            float best = -INFINITY;
            for (int e = 0; e < a.unit; ++e) {
                const int n = nu * a.unit + e;
                if (c * TQ_INDEX_COLS + n < lv) {
                    best = fmaxf(best, tile_score(a, acc_s, j, t, n));
                }
            }
            if (a.unit > 1 && u == lvu - 1) {
                best = INFINITY;
            }
            a.scores[(size_t)t * (size_t)a.sc_s0 + u] = best;
        }

        // The last tile of a chunk to finish selects for it; unsplit, the
        // chunk is the group's whole width and its selection is final.
        // A unit selection is never split: its chunks would span whole units.
        const int ctiles =
            chunk_tiles(max_live, a.k, a.unit > 1 ? 1 : a.max_chunks, tiles, a.resident);
        const int n_chunks = (tiles + ctiles - 1) / ctiles;
        const int chunk = c / ctiles;
        __threadfence();
        __syncthreads();
        if (threadIdx.x == 0) {
            int* cnt = a.counters + g;
            int of = tiles;
            if (n_chunks > 1) {
                cnt = a.counters + gridDim.x + (size_t)g * (size_t)a.max_chunks + chunk;
                const int rest = tiles - chunk * ctiles;
                of = rest < ctiles ? rest : ctiles;
            }
            const int ticket = atomicAdd(cnt, 1);
            s_last = ticket == of - 1 ? 1 : 0;
            if (s_last) {
                *cnt = 0;
            }
        }
        __syncthreads();
        if (!s_last) {
            return;
        }
        __threadfence();
        if (n_chunks == 1) {
            for (int j = 0; j < n_tok; ++j) {
                const int t = start + j;
                const int lv = sel_live(a, t);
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
            return;
        }

        const int span = ctiles * TQ_INDEX_COLS;
        int* held = (int*)hist;
        for (int j = 0; j < n_tok; ++j) {
            const int t = start + j;
            const int lv = table_live(a, t);
            const ChunkSpan cs = chunk_span(chunk, span, lv);
            if (lv <= a.k || !chunk_selects(cs.n, a.k)) {
                continue;
            }
            float* srow = a.scores + (size_t)t * (size_t)a.sc_s0 + cs.start;
            const ScratchEntries entries{srow};
            const tq_select::Threshold th = tq_select::descend(entries, cs.n, a.k, hist, sh);
            // The histogram is dead once the threshold is known: the survivors'
            // columns wait there until every column has been read.
            tq_select::emit_index_order(entries, cs.n, th, sh,
                                        [&](int rank, int i, unsigned int key) {
                                            srow[rank] = tq_select::score_of(key);
                                            held[rank] = cs.start + i;
                                        });
            __syncthreads();
            for (int r = threadIdx.x; r < a.k; r += TQ_TOPK_THREADS) {
                ((int*)srow)[a.k + r] = held[r];
            }
            __syncthreads();
        }

        // The last chunk to finish merges.
        __threadfence();
        __syncthreads();
        if (threadIdx.x == 0) {
            const int ticket = atomicAdd(&a.counters[g], 1);
            s_last = ticket == n_chunks - 1 ? 1 : 0;
            if (s_last) {
                a.counters[g] = 0;
            }
        }
        __syncthreads();
        if (!s_last) {
            return;
        }
        __threadfence();
        for (int j = 0; j < n_tok; ++j) {
            const int t = start + j;
            const int lv = table_live(a, t);
            if (lv <= a.k) {
                continue;
            }
            const MergeEntries entries{a.scores + (size_t)t * (size_t)a.sc_s0, span, lv, a.k};
            const int nv = ((lv + span - 1) / span) * 2 * a.k;
            const tq_select::Threshold th = tq_select::descend(entries, nv, a.k, hist, sh);
            const PageEmitter emit{&a, t, row};
            const int kept = tq_select::emit_index_order(
                entries, nv, th, sh,
                [&](int rank, int v, unsigned int) { emit(rank, entries.column(v)); });
            __syncthreads();
            finish_token(a, t, row, kept);
            __syncthreads();
        }
        return;
    }

    // ── streamed ──
    if (tiles == 0) {
        return;
    }
    const int ctiles = stream_chunk_tiles(tiles, a.k * a.unit, a.n_chunks);
    const int n_used = (tiles + ctiles - 1) / ctiles;
    if (c >= n_used) {
        return;
    }
    const int tile_lo = c * ctiles;
    const int tile_hi = tile_lo + ctiles < tiles ? tile_lo + ctiles : tiles;
    const int cap = a.cand_cap;
    const int lane = threadIdx.x & 31;
    const int warp = threadIdx.x >> 5;
    const bool is_s8 = RING && a.key_fmt == 2;
    unsigned char* q8 = is_s8 ? (unsigned char*)qs : nullptr;
    float* q_unscale =
        (RING && !is_s8) ? (float*)((unsigned char*)qs + (size_t)rows_pad * ld * 2) : nullptr;
    float* q_hw = is_s8 ? (float*)(q8 + (size_t)rows_pad * TQ_INDEX_S8_SLOT)
                        : (RING ? q_unscale + TQ_INDEX_MAX_ROWS : nullptr);
    const int S = RING ? a.ring_n : 0;
    int page = 0;
    if constexpr (RING) {
        // Fill all S ring slots before staging queries so S tiles are in flight.
        for (int i = 0; i < S; ++i) {
            if (tile_lo + i < tile_hi) {
                const int pg = tile_page(a, row, start, tile_lo + i, max_live);
                unsigned char* dst = tile_smem + (size_t)i * (size_t)a.ring;
                if (is_s8) {
                    fetch_keys_s8(a, dst, tile_lo + i, max_live, pg);
                } else {
                    fetch_keys_fp8(a, dst, tile_lo + i, max_live, pg);
                }
            }
            tq_mma::cp_async_commit();
        }
        page = tile_lo + S < tile_hi ? tile_page_raw(a, row, start, tile_lo + S, max_live) : 0;
        acc_s = (float*)(tile_smem + (size_t)S * (size_t)a.ring);
        hist = (unsigned int*)acc_s;
    }
    if (is_s8) {
        stage_queries_s8(a, q8, q_hw, start, rows, rows_pad);
    } else {
        stage_queries(a, qs, start, rows, rows_pad, ld);
        if constexpr (RING) {
            scale_queries_f16(a, qs, q_unscale, q_hw, start, rows, rows_pad, ld);
        }
    }
    for (int j = threadIdx.x; j < n_tok; j += TQ_TOPK_THREADS) {
        s_cnt[j] = 0;
        s_tau[j] = 0u;
        s_on[j] = 0;
    }
    if (threadIdx.x == 0) {
        s_need_compact = 0;
    }
    if constexpr (RING) {
        if (S == 2) {
            tq_mma::cp_async_wait<1>();
        } else if (S == 3) {
            tq_mma::cp_async_wait<2>();
        } else {
            tq_mma::cp_async_wait<3>();
        }
        __syncthreads();
    } else {
        page = tile_page(a, row, start, tile_lo, max_live);
    }
    const bool ring_fused_h4 = RING && a.heads == 4;
    const bool fast_append = ring_fused_h4 && a.unit == 1 && n_tok <= TQ_TOPK_WARPS;
    const unsigned int below = (1u << lane) - 1u;
    const int fast_lv = (fast_append && warp < n_tok) ? table_live(a, start + warp) : 0;
    unsigned int* const fast_slot = (fast_append && warp < n_tok) ? slot_of(a, start + warp, c) : nullptr;
    int fast_cnt = 0;
    unsigned int fast_tau = 0u;
    bool fast_on = false;
    int slot_idx = 0;
    for (int tile = tile_lo; tile < tile_hi; ++tile) {
        if constexpr (!RING) {
            __syncthreads();
        }
        // Make room: a slot one more tile could overflow keeps its top k, and
        // the k-th key becomes the token's threshold.
        if (s_need_compact) {
            if (fast_append && warp < n_tok && lane == 0) {
                s_cnt[warp] = fast_cnt;
            }
            __syncthreads();
            for (int j = 0; j < n_tok; ++j) {
                const int n = s_cnt[j];
                if (n + TQ_INDEX_COLS > cap) {
                    const unsigned int tau =
                        compact_slot(slot_of(a, start + j, c), cap, n, a.k, hist, sh, &s_min);
                    if (threadIdx.x == 0) {
                        s_cnt[j] = a.k;
                        s_tau[j] = tau;
                        s_on[j] = 1;
                    }
                    __syncthreads();
                }
            }
            if (threadIdx.x == 0) {
                s_need_compact = 0;
            }
            __syncthreads();
            if (fast_append && warp < n_tok) {
                fast_cnt = s_cnt[warp];
                fast_tau = s_tau[warp];
                fast_on = s_on[warp] != 0;
            }
        }
        if constexpr (RING) {
            unsigned char* cur = tile_smem + (size_t)slot_idx * (size_t)a.ring;
            if (++slot_idx == S) {
                slot_idx = 0;
            }
            if (is_s8) {
                score_tile_s8(a, q8, q_hw, cur, acc_s, n_tok, rows_pad);
            } else {
                score_tile_fp8(a, (const __half*)qs, q_unscale, q_hw, cur, acc_s, n_tok, rows_pad,
                               ld);
            }
            __syncthreads();
            // Slot `cur` is free: issue cp.async for `tile + S` while appending scores.
            const int nx = tile + S;
            if (nx < tile_hi) {
                if (is_s8) {
                    fetch_keys_s8(a, cur, nx, max_live, clamp_page(a, page));
                } else {
                    fetch_keys_fp8(a, cur, nx, max_live, clamp_page(a, page));
                }
            }
            tq_mma::cp_async_commit();
            page = nx + 1 < tile_hi ? tile_page_raw(a, row, start, nx + 1, max_live) : 0;
        } else {
            stage_keys(a, ks, row, start, tile, max_live, ld, page);
            __syncthreads();
            page = tile_page(a, row, start, tile + 1, max_live);
            score_tile(qs, ks, acc_s, rows_pad, D, ld);
        }
        // Append what can still reach the token's top k, in column order:
        // one warp per token, a ballot per 32 columns.
        if (fast_append) {
            if (warp < n_tok && fast_lv > a.k) {
                const float* row_s = acc_s + (size_t)warp * TQ_INDEX_COLS;
                const int w0 = tile * TQ_INDEX_COLS + lane;
                const int w1 = w0 + 32;
                const unsigned int k0 = w0 < fast_lv ? tq_select::key_of(row_s[lane]) : 0u;
                const bool t0 = (w0 < fast_lv) && (!fast_on || k0 > fast_tau);
                const unsigned int m0 = __ballot_sync(0xFFFFFFFFu, t0);
                if (t0) {
                    const int pos = fast_cnt + __popc(m0 & below);
                    fast_slot[pos] = k0;
                    fast_slot[cap + pos] = (unsigned int)w0;
                }
                fast_cnt += __popc(m0);
                const unsigned int k1 = w1 < fast_lv ? tq_select::key_of(row_s[lane + 32]) : 0u;
                const bool t1 = (w1 < fast_lv) && (!fast_on || k1 > fast_tau);
                const unsigned int m1 = __ballot_sync(0xFFFFFFFFu, t1);
                if (t1) {
                    const int pos = fast_cnt + __popc(m1 & below);
                    fast_slot[pos] = k1;
                    fast_slot[cap + pos] = (unsigned int)w1;
                }
                fast_cnt += __popc(m1);
                if (lane == 0 && fast_cnt + TQ_INDEX_COLS > cap) {
                    s_cnt[warp] = fast_cnt;
                    s_need_compact = 1;
                }
            }
        } else {
            for (int j = warp; j < n_tok; j += TQ_TOPK_WARPS) {
                const int t = start + j;
                const int lv = table_live(a, t);
                const int lvu = units_of(a, lv);
                if (lvu <= a.k) {
                    continue;
                }
                unsigned int* slot = slot_of(a, t, c);
                int cnt = s_cnt[j];
                const bool on = s_on[j] != 0;
                const unsigned int tau = s_tau[j];
                for (int half = 0; half < TQ_INDEX_COLS; half += 32) {
                    const int n = half + lane;
                    const int w = tile * TQ_INDEX_COLS + n;
                    bool take = false;
                    unsigned int key = 0u;
                    if (a.unit == 1) {
                        if (w < lv) {
                            const float v = ring_fused_h4 ? acc_s[(size_t)j * TQ_INDEX_COLS + n]
                                                          : tile_score(a, acc_s, j, t, n);
                            key = tq_select::key_of(v);
                            take = !on || key > tau;
                        }
                    } else {
                        // A unit's lanes reduce to its best live column; its first lane appends.
                        float v = w < lv ? (ring_fused_h4 ? acc_s[(size_t)j * TQ_INDEX_COLS + n]
                                                          : tile_score(a, acc_s, j, t, n))
                                         : -INFINITY;
                        for (int off = 1; off < a.unit; off <<= 1) {
                            v = fmaxf(v, __shfl_xor_sync(0xFFFFFFFFu, v, off));
                        }
                        const int u = w / a.unit;
                        if ((lane & (a.unit - 1)) == 0 && u < lvu) {
                            key = tq_select::key_of(u == lvu - 1 ? INFINITY : v);
                            take = !on || key > tau;
                        }
                    }
                    const unsigned int mask = __ballot_sync(0xFFFFFFFFu, take);
                    if (take) {
                        const int pos = cnt + __popc(mask & below);
                        slot[pos] = key;
                        slot[cap + pos] = (unsigned int)(a.unit == 1 ? w : w / a.unit);
                    }
                    cnt += __popc(mask);
                }
                if (lane == 0) {
                    s_cnt[j] = cnt;
                    if (cnt + TQ_INDEX_COLS > cap) {
                        s_need_compact = 1;
                    }
                }
            }
        }
        if constexpr (RING) {
            if (S == 2) {
                tq_mma::cp_async_wait<1>();
            } else if (S == 3) {
                tq_mma::cp_async_wait<2>();
            } else {
                tq_mma::cp_async_wait<3>();
            }
            __syncthreads();
        }
    }
    if (fast_append && warp < n_tok && lane == 0) {
        s_cnt[warp] = fast_cnt;
    }
    if constexpr (RING) {
        tq_mma::cp_async_wait<0>();
    }
    __syncthreads();

    if (n_used == 1) {
        // The chunk is the row: its selection is the token's.
        for (int j = 0; j < n_tok; ++j) {
            const int t = start + j;
            if (sel_live(a, t) <= a.k) {
                continue;
            }
            const unsigned int* slot = slot_of(a, t, c);
            const CandEntries entries{slot};
            const int n = s_cnt[j];
            const tq_select::Threshold th = tq_select::descend(entries, n, a.k, hist, sh);
            const PageEmitter emit{&a, t, row};
            const int kept = tq_select::emit_index_order(
                entries, n, th, sh,
                [&](int rank, int i, unsigned int) { emit(rank, (int)__ldcg(slot + cap + i)); });
            __syncthreads();
            finish_token(a, t, row, kept);
            __syncthreads();
        }
        return;
    }

    // Split: every chunk hands over at most k survivors and its count.
    for (int j = 0; j < n_tok; ++j) {
        const int t = start + j;
        if (sel_live(a, t) <= a.k) {
            continue;
        }
        unsigned int* slot = slot_of(a, t, c);
        int n = s_cnt[j];
        if (n > a.k) {
            compact_slot(slot, cap, n, a.k, hist, sh, &s_min);
            n = a.k;
        }
        if (threadIdx.x == 0) {
            slot[2 * cap] = (unsigned int)n;
        }
        __syncthreads();
    }

    // The last chunk to finish merges.
    __threadfence();
    __syncthreads();
    if (threadIdx.x == 0) {
        const int ticket = atomicAdd(&a.counters[g], 1);
        s_last = ticket == n_used - 1 ? 1 : 0;
        if (s_last) {
            a.counters[g] = 0;
        }
    }
    __syncthreads();
    if (!s_last) {
        return;
    }
    __threadfence();
    for (int j = 0; j < n_tok; ++j) {
        const int t = start + j;
        if (sel_live(a, t) <= a.k) {
            continue;
        }
        const StreamMergeEntries entries{&a, t, a.k};
        const int nv = n_used * a.k;
        const tq_select::Threshold th = tq_select::descend(entries, nv, a.k, hist, sh);
        const PageEmitter emit{&a, t, row};
        const int kept = tq_select::emit_index_order(
            entries, nv, th, sh,
            [&](int rank, int v, unsigned int) { emit(rank, entries.column(v)); });
        __syncthreads();
        finish_token(a, t, row, kept);
        __syncthreads();
    }
#else
    __trap();
#endif
}

__global__ __launch_bounds__(TQ_TOPK_THREADS, TQ_INDEX_MIN_CTAS) void tq_sparse_index_score_kernel(const __grid_constant__ TqIndexScoreArgs a)
{
    index_score<false>(a);
}

__global__ __launch_bounds__(TQ_TOPK_THREADS, TQ_INDEX_MIN_CTAS) void tq_sparse_index_score_ring_kernel(const __grid_constant__ TqIndexScoreArgs a)
{
    index_score<true>(a);
}

// Non-cooperative verify scoring kernel (Kernel 1 of the 2-kernel verify path):
// scores all tiles across gridDim.y CTAs per group with cp.async ring buffering
// and zero grid barriers, writing final per-token scores to a.scores.
__global__ __launch_bounds__(TQ_TOPK_THREADS, TQ_INDEX_MIN_CTAS) void tq_sparse_index_score_verify_kernel(const __grid_constant__ TqIndexScoreArgs a)
{
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 800
    extern __shared__ __align__(128) unsigned char tq_index_smem[];
    const int g = (int)blockIdx.x;
    const int p = (int)blockIdx.y;
    const int P = (int)gridDim.y;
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
    if (max_live == 0) {
        return;
    }
    const int tiles = (max_live + TQ_INDEX_COLS - 1) / TQ_INDEX_COLS;
    const int active_P = tiles < P ? tiles : P;
    if (p >= active_P) {
        return;
    }
    const int t0 = (int)(((long long)tiles * p) / active_P);
    const int t1 = (int)(((long long)tiles * (p + 1)) / active_P);
    if (t0 >= t1) {
        return;
    }
    const int D = a.dim;
    const int ld = D + TQ_INDEX_PAD;
    const int rows = n_tok * a.heads;
    const int rows_pad = (rows + 15) & ~15;
    __nv_bfloat16* qs = (__nv_bfloat16*)tq_index_smem;
    unsigned char* tile_smem =
        tq_index_smem
        + (a.key_fmt == 2 ? (size_t)rows_pad * TQ_INDEX_S8_SLOT + 256u
           : (size_t)rows_pad * ld * 2 + 512u);
    unsigned char* q8 = a.key_fmt == 2 ? (unsigned char*)qs : nullptr;
    float* q_unscale =
        a.key_fmt == 3 ? (float*)((unsigned char*)qs + (size_t)rows_pad * ld * 2) : nullptr;
    float* q_hw = q8 != nullptr ? (float*)(q8 + (size_t)rows_pad * TQ_INDEX_S8_SLOT)
                                : q_unscale + TQ_INDEX_MAX_ROWS;
    const int S = a.ring_n;
    // Pre-wait setup above only touched step-plan metadata; wait on prior
    // key_store / q_norm before reading queries or pooled keys, then allow
    // select_verify to launch its pre-wait SMEM histogram zeroing concurrently.
    tkv_pdl_wait();
    tkv_pdl_launch_dependents();
    for (int i = 0; i < S - 1; ++i) {
        if (t0 + i < t1) {
            const int pg = tile_page(a, row, start, t0 + i, max_live);
            unsigned char* dst = tile_smem + (size_t)i * (size_t)a.ring;
            if (q8 != nullptr) {
                fetch_keys_s8(a, dst, t0 + i, max_live, pg);
            } else {
                fetch_keys_fp8(a, dst, t0 + i, max_live, pg);
            }
        }
        tq_mma::cp_async_commit();
    }
    int page = t0 + S - 1 < t1 ? tile_page_raw(a, row, start, t0 + S - 1, max_live) : 0;
    float* acc_s = (float*)(tile_smem + (size_t)S * (size_t)a.ring);
    if (q8 != nullptr) {
        stage_queries_s8(a, q8, q_hw, start, rows, rows_pad);
    } else {
        stage_queries(a, qs, start, rows, rows_pad, ld);
        scale_queries_f16(a, qs, q_unscale, q_hw, start, rows, rows_pad, ld);
    }
    const bool direct_h4 = (a.heads == 4);
    int cur_slot = 0;
    int nx_slot = S > 1 ? S - 1 : 0;
    for (int c = t0; c < t1; ++c) {
        __syncthreads();
        const int nx = c + S - 1;
        if (nx < t1) {
            unsigned char* dst = tile_smem + (size_t)nx_slot * (size_t)a.ring;
            if (q8 != nullptr) {
                fetch_keys_s8(a, dst, nx, max_live, clamp_page(a, page));
            } else {
                fetch_keys_fp8(a, dst, nx, max_live, clamp_page(a, page));
            }
        }
        tq_mma::cp_async_commit();
        page = nx + 1 < t1 ? tile_page_raw(a, row, start, nx + 1, max_live) : 0;
        if (S == 2) {
            tq_mma::cp_async_wait<1>();
        } else if (S == 3) {
            tq_mma::cp_async_wait<2>();
        } else {
            tq_mma::cp_async_wait<3>();
        }
        __syncthreads();
        const unsigned char* cur = tile_smem + (size_t)cur_slot * (size_t)a.ring;
        if (++cur_slot == S) cur_slot = 0;
        if (++nx_slot == S) nx_slot = 0;
        if (direct_h4) {
            if (q8 != nullptr) {
                score_tile_s8<true>(a, q8, q_hw, cur, acc_s, n_tok, rows_pad, c, start);
            } else {
                score_tile_fp8<true>(a, (const __half*)qs, q_unscale, q_hw, cur, acc_s, n_tok,
                                     rows_pad, ld, c, start);
            }
            continue;
        }
        if (q8 != nullptr) {
            score_tile_s8(a, q8, q_hw, cur, acc_s, n_tok, rows_pad);
        } else {
            score_tile_fp8(a, (const __half*)qs, q_unscale, q_hw, cur, acc_s, n_tok, rows_pad, ld);
        }
        __syncthreads();
        for (int idx = threadIdx.x; idx < n_tok * TQ_INDEX_COLS; idx += TQ_TOPK_THREADS) {
            const int j = idx / TQ_INDEX_COLS;
            const int n = idx - j * TQ_INDEX_COLS;
            const int t = start + j;
            const int w = c * TQ_INDEX_COLS + n;
            const int lv = table_live(a, t);
            if (lv > a.k && w < lv) {
                a.scores[(size_t)t * (size_t)a.sc_s0 + w] = tile_score(a, acc_s, j, t, n);
            }
        }
    }
#else
    (void)a;
    __trap();
#endif
}

namespace {
// Helper: 1-CTA vectorized SMEM radix top-k over `smem_keys[0..span)` (when
// `l0_ready` is true, `hist` already holds the level-0 histogram), calling
// `emit_fn(rank, local_idx, key)` in ascending index order and returning n_sel.
template <class EmitFn>
__device__ __forceinline__ int smem_radix_select_emit(
    const unsigned int* smem_keys, int span, int k, unsigned int* hist, tq_select::Shared& sh,
    bool l0_ready, EmitFn emit_fn)
{
    const int tid = (int)threadIdx.x;
    const int n4 = span >> 2;
    const uint4* k4 = (const uint4*)smem_keys;
    unsigned int prefix = 0u;
    int above_shift = 32;
    int need = k;
    int cnt_gt = 0;
    int n_sel = 0;
    int last_shift = 0;
    bool open = true;
    const int level_bits[3] = {TQ_TOPK_L0_BITS, TQ_TOPK_L1_BITS, TQ_TOPK_L2_BITS};

    for (int level = 0; level < 3 && open; ++level) {
        const int bits = level_bits[level];
        const int n_bins = 1 << bits;
        const int shift = above_shift - bits;
        const unsigned int mask = (unsigned int)(n_bins - 1);
        if (!(level == 0 && l0_ready)) {
            uint4* h4 = (uint4*)hist;
            const int nb4 = n_bins >> 2;
            for (int b4 = tid; b4 < nb4; b4 += TQ_TOPK_THREADS) {
                h4[b4] = make_uint4(0u, 0u, 0u, 0u);
            }
            __syncthreads();
            if (level == 0) {
                unsigned int zero_cnt = 0u;
                const unsigned int zero_bin = 1u << (bits - 1);
                for (int i4 = tid; i4 < n4; i4 += TQ_TOPK_THREADS) {
                    const uint4 kv = k4[i4];
                    const unsigned int b0 = (kv.x >> shift) & mask;
                    const unsigned int b1 = (kv.y >> shift) & mask;
                    const unsigned int b2 = (kv.z >> shift) & mask;
                    const unsigned int b3 = (kv.w >> shift) & mask;
                    if (b0 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b0], 1u);
                    if (b1 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b1], 1u);
                    if (b2 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b2], 1u);
                    if (b3 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b3], 1u);
                }
                const int tail_i = (n4 << 2) + tid;
                if (tail_i < span) {
                    const unsigned int bt = (smem_keys[tail_i] >> shift) & mask;
                    if (bt == zero_bin) ++zero_cnt; else atomicAdd(&hist[bt], 1u);
                }
                #pragma unroll
                for (int off = 16; off > 0; off >>= 1) {
                    zero_cnt += __shfl_xor_sync(0xFFFFFFFFu, zero_cnt, off);
                }
                if ((tid & 31) == 0 && zero_cnt != 0u) {
                    atomicAdd(&hist[zero_bin], zero_cnt);
                }
            } else {
                const unsigned int pfx = prefix >> above_shift;
                for (int i4 = tid; i4 < n4; i4 += TQ_TOPK_THREADS) {
                    const uint4 kv = k4[i4];
                    if ((kv.x >> above_shift) == pfx) atomicAdd(&hist[(kv.x >> shift) & mask], 1u);
                    if ((kv.y >> above_shift) == pfx) atomicAdd(&hist[(kv.y >> shift) & mask], 1u);
                    if ((kv.z >> above_shift) == pfx) atomicAdd(&hist[(kv.z >> shift) & mask], 1u);
                    if ((kv.w >> above_shift) == pfx) atomicAdd(&hist[(kv.w >> shift) & mask], 1u);
                }
                const int tail_i = (n4 << 2) + tid;
                if (tail_i < span) {
                    const unsigned int kv = smem_keys[tail_i];
                    if ((kv >> above_shift) == pfx) atomicAdd(&hist[(kv >> shift) & mask], 1u);
                }
            }
            __syncthreads();
        }
        tq_select::find_digit(hist, n_bins, need, level == 0, sh);
        const int next_need = sh.need;
        const int digit = sh.digit;
        const int above = sh.above;
        const int at = sh.at;
        if (level == 0) {
            n_sel = next_need;
        }
        if (next_need == 0) {
            need = 0;
            open = false;
        } else {
            cnt_gt += above;
            need = next_need - above;
            prefix |= ((unsigned int)digit) << shift;
            above_shift = shift;
            last_shift = shift;
            if (need == at || level == 2) {
                open = false;
            }
        }
    }

    if (n_sel > 0) {
        const unsigned int ph = prefix >> last_shift;
        int carry_gt = 0;
        int carry_eq = 0;
        for (int base = 0; base < span && (carry_gt < cnt_gt || carry_eq < need);
             base += TQ_TOPK_THREADS * 8) {
            const int i0 = base + tid * 8;
            unsigned int gt_bits = 0u;
            unsigned int eq_bits = 0u;
            unsigned int ks[8] = {0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u};
            if (i0 + 7 < span) {
                const uint4 v0 = k4[(i0 >> 2)];
                const uint4 v1 = k4[(i0 >> 2) + 1];
                ks[0] = v0.x; ks[1] = v0.y; ks[2] = v0.z; ks[3] = v0.w;
                ks[4] = v1.x; ks[5] = v1.y; ks[6] = v1.z; ks[7] = v1.w;
                #pragma unroll
                for (int b = 0; b < 8; ++b) {
                    const unsigned int hi_k = ks[b] >> last_shift;
                    if (hi_k > ph) gt_bits |= (1u << b);
                    else if (hi_k == ph) eq_bits |= (1u << b);
                }
            } else {
                for (int b = 0; b < 8; ++b) {
                    if (i0 + b < span) {
                        ks[b] = smem_keys[i0 + b];
                        const unsigned int hi_k = ks[b] >> last_shift;
                        if (hi_k > ph) gt_bits |= (1u << b);
                        else if (hi_k == ph) eq_bits |= (1u << b);
                    }
                }
            }
            const int packed = (__popc(gt_bits) << 16) | __popc(eq_bits);
            const tq_select::Scan sc = tq_select::scan_sum(packed, sh.warp_sums);
            int gt_pos = carry_gt + (sc.excl >> 16);
            int eq_pos = carry_eq + (sc.excl & 0xFFFF);
            unsigned int sel_bits = gt_bits | eq_bits;
            while (sel_bits != 0u) {
                const int b = __ffs((int)sel_bits) - 1;
                sel_bits &= sel_bits - 1u;
                if ((gt_bits >> b) & 1u) {
                    emit_fn(gt_pos + (eq_pos < need ? eq_pos : need), i0 + b, ks[b]);
                    ++gt_pos;
                } else {
                    if (eq_pos < need) {
                        emit_fn(gt_pos + eq_pos, i0 + b, ks[b]);
                    }
                    ++eq_pos;
                }
            }
            carry_gt += sc.total >> 16;
            carry_eq += sc.total & 0xFFFF;
        }
    }
    return n_sel;
}
}  // namespace

// Non-cooperative verify selection kernel (Kernel 2a of the verify path):
// For lv <= 9,216 (short/16k/32k), CTA (t, 0) runs single-CTA SMEM radix top-k
// and emits directly; for lv > 9,216 (e.g. 128k), gridDim.y = C CTAs per token
// each select top-k over their chunk (fitting 100% in SMEM up to ~220k tokens)
// and write survivors to workspace for tq_sparse_index_merge_verify_kernel.
__global__ __launch_bounds__(TQ_TOPK_THREADS, 4) void tq_sparse_index_select_verify_kernel(const __grid_constant__ TqIndexScoreArgs a)
{
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 800
    extern __shared__ __align__(128) unsigned char tq_sel_smem[];
    __shared__ tq_select::Shared sh;
    const int t = (int)blockIdx.x;
    const int c = (int)blockIdx.y;
    const int C = (int)gridDim.y;
    if (t >= a.num_tokens) {
        return;
    }
    const int tid = (int)threadIdx.x;
    const int row = a.row_of[t];
    const int lv = table_live(a, t);
    constexpr int kSmemKeyCap =
        (44 * 1024 - TQ_TOPK_MAX_BINS * (int)sizeof(unsigned int)) / (int)sizeof(unsigned int);
    constexpr int l0_bins = 1 << TQ_TOPK_L0_BITS;
    constexpr int l0_shift = 32 - TQ_TOPK_L0_BITS;
    constexpr unsigned int l0_mask = (unsigned int)(l0_bins - 1);
    unsigned int* hist = (unsigned int*)tq_sel_smem;
    unsigned int* smem_keys = hist + TQ_TOPK_MAX_BINS;

    if (C == 1 || lv <= kSmemKeyCap) {
        if (c > 0) {
            tkv_pdl_launch_dependents();
            return;
        }
        if (lv <= a.k) {
            emit_all_live(a, t, row);
            tkv_pdl_launch_dependents();
            return;
        }
        const float* srow = a.scores + (size_t)t * (size_t)a.sc_s0;
        const PageEmitter emit{&a, t, row};
        if (lv <= kSmemKeyCap) {
            // Pre-wait: zero level-0 histogram in SMEM concurrently with score_verify tail.
            uint4* h4 = (uint4*)hist;
            for (int b4 = tid; b4 < (l0_bins >> 2); b4 += TQ_TOPK_THREADS) {
                h4[b4] = make_uint4(0u, 0u, 0u, 0u);
            }
            tkv_pdl_wait();
            tkv_pdl_launch_dependents();
            __syncthreads();
            constexpr unsigned int zero_bin = 1u << (TQ_TOPK_L0_BITS - 1);
            unsigned int zero_cnt = 0u;
            if (((uintptr_t)srow & 15u) == 0u) {
                const int n4 = lv >> 2;
                const float4* s4 = (const float4*)srow;
                uint4* k4 = (uint4*)smem_keys;
                for (int i4 = tid; i4 < n4; i4 += TQ_TOPK_THREADS) {
                    const float4 fv = s4[i4];
                    const uint4 kv = make_uint4(tq_select::key_of(fv.x), tq_select::key_of(fv.y),
                                                tq_select::key_of(fv.z), tq_select::key_of(fv.w));
                    k4[i4] = kv;
                    const unsigned int b0 = (kv.x >> l0_shift) & l0_mask;
                    const unsigned int b1 = (kv.y >> l0_shift) & l0_mask;
                    const unsigned int b2 = (kv.z >> l0_shift) & l0_mask;
                    const unsigned int b3 = (kv.w >> l0_shift) & l0_mask;
                    if (b0 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b0], 1u);
                    if (b1 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b1], 1u);
                    if (b2 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b2], 1u);
                    if (b3 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b3], 1u);
                }
                const int tail_i = (n4 << 2) + tid;
                if (tail_i < lv) {
                    const unsigned int kv = tq_select::key_of(srow[tail_i]);
                    smem_keys[tail_i] = kv;
                    const unsigned int bt = (kv >> l0_shift) & l0_mask;
                    if (bt == zero_bin) ++zero_cnt; else atomicAdd(&hist[bt], 1u);
                }
            } else {
                for (int i = tid; i < lv; i += TQ_TOPK_THREADS) {
                    const unsigned int kv = tq_select::key_of(srow[i]);
                    smem_keys[i] = kv;
                    const unsigned int bt = (kv >> l0_shift) & l0_mask;
                    if (bt == zero_bin) ++zero_cnt; else atomicAdd(&hist[bt], 1u);
                }
            }
            #pragma unroll
            for (int off = 16; off > 0; off >>= 1) {
                zero_cnt += __shfl_xor_sync(0xFFFFFFFFu, zero_cnt, off);
            }
            if ((tid & 31) == 0 && zero_cnt != 0u) {
                atomicAdd(&hist[zero_bin], zero_cnt);
            }
            __syncthreads();
            const int kept = smem_radix_select_emit(
                smem_keys, lv, a.k, hist, sh, /*l0_ready=*/true,
                [&](int rank, int local_i, unsigned int) { emit(rank, local_i); });
            __syncthreads();
            finish_token(a, t, row, kept);
            return;
        }
        // Single-CTA wide context (C == 1 and lv > kSmemKeyCap, e.g. tight
        // workspace or k > 2048): do not stage into SMEM; run direct global
        // radix select so we never overrun smem_keys[kSmemKeyCap].
        tkv_pdl_wait();
        tkv_pdl_launch_dependents();
        const ScratchEntries entries{srow};
        const tq_select::Threshold th = tq_select::descend(entries, lv, a.k, hist, sh);
        const int kept = tq_select::emit_index_order(
            entries, lv, th, sh, [&](int rank, int local_i, unsigned int) { emit(rank, local_i); });
        __syncthreads();
        finish_token(a, t, row, kept);
        return;
    }

    // Wide context (lv > 9,216, e.g. 128k): chunk c of C selects its local top-k
    // (skew-proof: always emits <= k survivors per chunk even if all top-k are in
    // chunk 0 or chunk C-1).
    const int tiles = (lv + TQ_INDEX_COLS - 1) / TQ_INDEX_COLS;
    const int c0 = (int)(((long long)tiles * c) / C) * TQ_INDEX_COLS;
    const int c1e = (int)(((long long)tiles * (c + 1)) / C) * TQ_INDEX_COLS;
    const int hi = c1e < lv ? c1e : lv;
    const int span = hi > c0 ? hi - c0 : 0;
    const size_t slot_w = (size_t)(2 * a.k + 4);
    unsigned int* surv_base = (unsigned int*)(a.scores + (size_t)a.num_tokens * (size_t)a.sc_s0);
    unsigned int* slot = surv_base + ((size_t)t * (size_t)C + (size_t)c) * slot_w;
    if (span <= 0) {
        if (tid == 0) slot[2 * a.k] = 0u;
        tkv_pdl_launch_dependents();
        return;
    }
    if (span > a.k && span <= kSmemKeyCap) {
        // Pre-wait: zero level-0 histogram in SMEM concurrently with score_verify tail.
        uint4* h4 = (uint4*)hist;
        for (int b4 = tid; b4 < (l0_bins >> 2); b4 += TQ_TOPK_THREADS) {
            h4[b4] = make_uint4(0u, 0u, 0u, 0u);
        }
    }
    tkv_pdl_wait();
    tkv_pdl_launch_dependents();
    const float* srow = a.scores + (size_t)t * (size_t)a.sc_s0 + c0;
    if (span <= a.k) {
        for (int i = tid; i < span; i += TQ_TOPK_THREADS) {
            slot[i] = tq_select::key_of(srow[i]);
            slot[a.k + i] = (unsigned int)(c0 + i);
        }
        if (tid == 0) slot[2 * a.k] = (unsigned int)span;
        return;
    }
    if (span <= kSmemKeyCap) {
        // Load chunk once into SMEM via float4 + fused level-0 histogram.
        __syncthreads();
        constexpr unsigned int zero_bin = 1u << (TQ_TOPK_L0_BITS - 1);
        unsigned int zero_cnt = 0u;
        if (((uintptr_t)srow & 15u) == 0u) {
            const int n4 = span >> 2;
            const float4* s4 = (const float4*)srow;
            uint4* k4 = (uint4*)smem_keys;
            for (int i4 = tid; i4 < n4; i4 += TQ_TOPK_THREADS) {
                const float4 fv = s4[i4];
                const uint4 kv = make_uint4(tq_select::key_of(fv.x), tq_select::key_of(fv.y),
                                            tq_select::key_of(fv.z), tq_select::key_of(fv.w));
                k4[i4] = kv;
                const unsigned int b0 = (kv.x >> l0_shift) & l0_mask;
                const unsigned int b1 = (kv.y >> l0_shift) & l0_mask;
                const unsigned int b2 = (kv.z >> l0_shift) & l0_mask;
                const unsigned int b3 = (kv.w >> l0_shift) & l0_mask;
                if (b0 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b0], 1u);
                if (b1 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b1], 1u);
                if (b2 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b2], 1u);
                if (b3 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b3], 1u);
            }
            const int tail_i = (n4 << 2) + tid;
            if (tail_i < span) {
                const unsigned int kv = tq_select::key_of(srow[tail_i]);
                smem_keys[tail_i] = kv;
                const unsigned int bt = (kv >> l0_shift) & l0_mask;
                if (bt == zero_bin) ++zero_cnt; else atomicAdd(&hist[bt], 1u);
            }
        } else {
            for (int i = tid; i < span; i += TQ_TOPK_THREADS) {
                const unsigned int kv = tq_select::key_of(srow[i]);
                smem_keys[i] = kv;
                const unsigned int bt = (kv >> l0_shift) & l0_mask;
                if (bt == zero_bin) ++zero_cnt; else atomicAdd(&hist[bt], 1u);
            }
        }
        #pragma unroll
        for (int off = 16; off > 0; off >>= 1) {
            zero_cnt += __shfl_xor_sync(0xFFFFFFFFu, zero_cnt, off);
        }
        if ((tid & 31) == 0 && zero_cnt != 0u) {
            atomicAdd(&hist[zero_bin], zero_cnt);
        }
        __syncthreads();
        const int kept = smem_radix_select_emit(
            smem_keys, span, a.k, hist, sh, /*l0_ready=*/true,
            [&](int rank, int local_i, unsigned int key) {
                slot[rank] = key;
                slot[a.k + rank] = (unsigned int)(c0 + local_i);
            });
        if (tid == 0) slot[2 * a.k] = (unsigned int)kept;
        return;
    }

    // Ultra-wide context (span > 9,216, i.e. > ~220k tokens): direct global radix top-k per chunk.
    const ScratchEntries entries{srow};
    const tq_select::Threshold th = tq_select::descend(entries, span, a.k, hist, sh);
    const int kept = tq_select::emit_index_order(
        entries, span, th, sh, [&](int rank, int local_i, unsigned int key) {
            slot[rank] = key;
            slot[a.k + rank] = (unsigned int)(c0 + local_i);
        });
    if (tid == 0) slot[2 * a.k] = (unsigned int)kept;
#else
    (void)a;
    __trap();
#endif
}

// Non-cooperative verify merge kernel (Kernel 2b of the verify path):
// Merges C chunks' <= C * k survivors in SMEM (vectorized uint4 loads via
// 16-byte aligned slot_w = 2 * k + 4) and emits final sorted IDs/CSR.
// Early-exits before tkv_pdl_wait when lv <= 9,216 (0 us critical-path cost at 16k).
__global__ __launch_bounds__(TQ_TOPK_THREADS, 4) void tq_sparse_index_merge_verify_kernel(const __grid_constant__ TqIndexScoreArgs a)
{
#if defined(__CUDA_ARCH__) && __CUDA_ARCH__ >= 800
    extern __shared__ __align__(128) unsigned char tq_sel_smem[];
    __shared__ tq_select::Shared sh;
    const int t = (int)blockIdx.x;
    if (t >= a.num_tokens) {
        return;
    }
    const int lv = table_live(a, t);
    constexpr int kSmemKeyCap =
        (44 * 1024 - TQ_TOPK_MAX_BINS * (int)sizeof(unsigned int)) / (int)sizeof(unsigned int);
    if (lv <= kSmemKeyCap) {
        tkv_pdl_launch_dependents();
        return;
    }
    const int tid = (int)threadIdx.x;
    const int row = a.row_of[t];
    const int C = a.n_chunks;
    const size_t slot_w = (size_t)(2 * a.k + 4);
    const unsigned int* surv_base =
        (const unsigned int*)(a.scores + (size_t)a.num_tokens * (size_t)a.sc_s0);
    unsigned int* hist = (unsigned int*)tq_sel_smem;
    unsigned int* smem_keys = hist + TQ_TOPK_MAX_BINS;
    unsigned int* smem_cols = smem_keys + (size_t)C * (size_t)a.k;

    constexpr int l0_bins = 1 << TQ_TOPK_L0_BITS;
    constexpr int l0_shift = 32 - TQ_TOPK_L0_BITS;
    constexpr unsigned int l0_mask = (unsigned int)(l0_bins - 1);
    // Pre-wait: zero level-0 histogram in SMEM concurrently with select_verify tail.
    uint4* h4 = (uint4*)hist;
    for (int b4 = tid; b4 < (l0_bins >> 2); b4 += TQ_TOPK_THREADS) {
        h4[b4] = make_uint4(0u, 0u, 0u, 0u);
    }
    tkv_pdl_wait();
    tkv_pdl_launch_dependents();
    __syncthreads();

    int total = 0;
    constexpr unsigned int zero_bin = 1u << (TQ_TOPK_L0_BITS - 1);
    unsigned int zero_cnt = 0u;
    const bool k_aligned4 = ((a.k & 3) == 0);
    for (int c = 0; c < C; ++c) {
        const unsigned int* slot = surv_base + ((size_t)t * (size_t)C + (size_t)c) * slot_w;
        const int cnt = (int)slot[2 * a.k];
        if (k_aligned4 && ((total & 3) == 0) && ((cnt & 3) == 0) && (((uintptr_t)slot & 15u) == 0u)) {
            const int n4 = cnt >> 2;
            const uint4* sk4 = (const uint4*)slot;
            const uint4* sc4 = (const uint4*)(slot + a.k);
            uint4* dk4 = (uint4*)(smem_keys + total);
            uint4* dc4 = (uint4*)(smem_cols + total);
            for (int i4 = tid; i4 < n4; i4 += TQ_TOPK_THREADS) {
                const uint4 kv = sk4[i4];
                const uint4 cv = sc4[i4];
                dk4[i4] = kv;
                dc4[i4] = cv;
                const unsigned int b0 = (kv.x >> l0_shift) & l0_mask;
                const unsigned int b1 = (kv.y >> l0_shift) & l0_mask;
                const unsigned int b2 = (kv.z >> l0_shift) & l0_mask;
                const unsigned int b3 = (kv.w >> l0_shift) & l0_mask;
                if (b0 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b0], 1u);
                if (b1 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b1], 1u);
                if (b2 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b2], 1u);
                if (b3 == zero_bin) ++zero_cnt; else atomicAdd(&hist[b3], 1u);
            }
        } else {
            for (int i = tid; i < cnt; i += TQ_TOPK_THREADS) {
                const unsigned int kv = slot[i];
                smem_keys[total + i] = kv;
                smem_cols[total + i] = slot[a.k + i];
                const unsigned int bt = (kv >> l0_shift) & l0_mask;
                if (bt == zero_bin) ++zero_cnt; else atomicAdd(&hist[bt], 1u);
            }
        }
        total += cnt;
    }
    #pragma unroll
    for (int off = 16; off > 0; off >>= 1) {
        zero_cnt += __shfl_xor_sync(0xFFFFFFFFu, zero_cnt, off);
    }
    if ((tid & 31) == 0 && zero_cnt != 0u) {
        atomicAdd(&hist[zero_bin], zero_cnt);
    }
    __syncthreads();

    const PageEmitter emit{&a, t, row};
    const int kept = smem_radix_select_emit(
        smem_keys, total, a.k, hist, sh, /*l0_ready=*/true,
        [&](int rank, int local_i, unsigned int) { emit(rank, (int)smem_cols[local_i]); });
    __syncthreads();
    finish_token(a, t, row, kept);
#else
    (void)a;
    __trap();
#endif
}

__global__ __launch_bounds__(TQ_TOPK_THREADS) void tq_sparse_index_key_store_kernel(const __grid_constant__ TqIndexKeyStoreArgs a)
{
    index_key_store(a);
}

namespace {
__device__ __forceinline__ int lower_bound_u32(const unsigned int* arr, int n, unsigned int val)
{
    int lo = 0, hi = n;
    while (lo < hi) {
        const int mid = (lo + hi) >> 1;
        if (arr[mid] < val) {
            lo = mid + 1;
        } else {
            hi = mid;
        }
    }
    return lo;
}
}  // namespace

// Single-CTA CUDA-graph-safe union page builder for M <= 16 verify rows:
// merges M sorted per-row selected block lists in SMEM via parallel 2-way
// binary-search merge, deduplicates into a sorted union page list with per-page
// 16-bit token masks, and appends the frontier pages containing the M verify
// tokens in ascending order so causal packed verify is exact.
__global__ __launch_bounds__(TQ_TOPK_THREADS, 4) void tq_build_union_pages_kernel(
    const __grid_constant__ TqBuildUnionPagesArgs a)
{
    extern __shared__ __align__(16) unsigned int union_smem[];
    __shared__ tq_select::Shared sh;
    __shared__ int s_off[17];
    __shared__ unsigned int s_fmask[32];

    const int tid = (int)threadIdx.x;
    const int seq = a.seq_len[0] > 0 ? a.seq_len[0] : 1;
    const int first_pos = seq > a.m ? seq - a.m : 0;
    const int last_pos = seq - 1;
    const int first_fp = first_pos / a.page_size;
    const int last_fp = last_pos / a.page_size;
    const int n_fp = (last_fp - first_fp + 1) < 32 ? (last_fp - first_fp + 1) : 32;

    if (tid < 32) {
        s_fmask[tid] = 0u;
    }
    if (tid == 0) {
        s_off[0] = 0;
    }
    __syncthreads();

    // Every verify row's trailing partial page is unconditionally attended.
    for (int r = tid; r < a.m; r += TQ_TOPK_THREADS) {
        int vis = seq - a.m + 1 + r;
        if (vis < 1) vis = 1;
        const int live_r = vis / a.page_size;
        const int tail_r = vis - live_r * a.page_size;
        if (tail_r > 0 && live_r >= first_fp && live_r <= last_fp) {
            atomicOr(&s_fmask[live_r - first_fp], 1u << r);
        }
    }

    // Fast path 1 (first_fp <= 8,192, i.e. <= 32k tokens): direct SMEM uint32_t
    // mask table (<= 32 KiB SMEM, zero adjacent-column atomicOr collisions,
    // 128-bit vectorized selected_ids loads, coalesced uint4 compaction).
    if (first_fp <= 8192) {
        const int max_pre = a.max_union > n_fp ? a.max_union - n_fp : 0;
        int u_pre = 0;
        unsigned int* s_mask = union_smem;
        const int wlen_v4 = (first_fp + 3) >> 2;
        uint4* m4 = reinterpret_cast<uint4*>(s_mask);
        for (int i4 = tid; i4 < wlen_v4; i4 += TQ_TOPK_THREADS) {
            m4[i4] = make_uint4(0u, 0u, 0u, 0u);
        }
        __syncthreads();

        const bool vec2 = (((a.k & 1) == 0) && (((uintptr_t)a.selected_ids & 15u) == 0u)
                           && ((a.sel_s0 & 1) == 0));
        if (vec2 && a.m == 8 && a.k == 512 && TQ_TOPK_THREADS == 256) {
            // Issue all 8 rows' 128-bit loads in flight simultaneously to hide L2 latency.
            longlong2 vs[8];
            #pragma unroll
            for (int r = 0; r < 8; ++r) {
                vs[r] = reinterpret_cast<const longlong2*>(
                    a.selected_ids + (size_t)r * (size_t)a.sel_s0)[tid];
            }
            #pragma unroll
            for (int r = 0; r < 8; ++r) {
                const unsigned int rbit = 1u << r;
                const int c0 = (int)vs[r].x;
                const int c1 = (int)vs[r].y;
                if (c0 >= 0 && c0 < first_fp) {
                    atomicOr(&s_mask[c0], rbit);
                } else if (c0 >= first_fp && c0 <= last_fp && (c0 - first_fp) < 32) {
                    atomicOr(&s_fmask[c0 - first_fp], rbit);
                }
                if (c1 >= 0 && c1 < first_fp) {
                    atomicOr(&s_mask[c1], rbit);
                } else if (c1 >= first_fp && c1 <= last_fp && (c1 - first_fp) < 32) {
                    atomicOr(&s_fmask[c1 - first_fp], rbit);
                }
            }
        } else if (vec2) {
            const int k2 = a.k >> 1;
            for (int r = 0; r < a.m; ++r) {
                const longlong2* s2 =
                    reinterpret_cast<const longlong2*>(a.selected_ids + (size_t)r * (size_t)a.sel_s0);
                const unsigned int rbit = 1u << r;
                for (int j2 = tid; j2 < k2; j2 += TQ_TOPK_THREADS) {
                    const longlong2 v = s2[j2];
                    const int c0 = (int)v.x;
                    const int c1 = (int)v.y;
                    if (c0 >= 0 && c0 < first_fp) {
                        atomicOr(&s_mask[c0], rbit);
                    } else if (c0 >= first_fp && c0 <= last_fp && (c0 - first_fp) < 32) {
                        atomicOr(&s_fmask[c0 - first_fp], rbit);
                    }
                    if (c1 >= 0 && c1 < first_fp) {
                        atomicOr(&s_mask[c1], rbit);
                    } else if (c1 >= first_fp && c1 <= last_fp && (c1 - first_fp) < 32) {
                        atomicOr(&s_fmask[c1 - first_fp], rbit);
                    }
                }
            }
        } else {
            for (int r = 0; r < a.m; ++r) {
                const int64_t* srow = a.selected_ids + (size_t)r * (size_t)a.sel_s0;
                const unsigned int rbit = 1u << r;
                for (int j = tid; j < a.k; j += TQ_TOPK_THREADS) {
                    const int col = (int)srow[j];
                    if (col >= 0 && col < first_fp) {
                        atomicOr(&s_mask[col], rbit);
                    } else if (col >= first_fp && col <= last_fp && (col - first_fp) < 32) {
                        atomicOr(&s_fmask[col - first_fp], rbit);
                    }
                }
            }
        }
        __syncthreads();

        for (int base = 0; base < first_fp && u_pre < max_pre; base += TQ_TOPK_THREADS * 8) {
            const int lc0 = base + tid * 8;
            unsigned int nz_bits = 0u;
            unsigned int ms[8] = {0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u};
            if (lc0 < first_fp) {
                const uint4 v0 = m4[lc0 >> 2];
                const uint4 v1 = (lc0 + 4 < first_fp) ? m4[(lc0 >> 2) + 1]
                                                      : make_uint4(0u, 0u, 0u, 0u);
                ms[0] = v0.x; ms[1] = v0.y; ms[2] = v0.z; ms[3] = v0.w;
                ms[4] = v1.x; ms[5] = v1.y; ms[6] = v1.z; ms[7] = v1.w;
                const int rem = first_fp - lc0;
                #pragma unroll
                for (int b = 0; b < 8; ++b) {
                    if (b < rem && ms[b] != 0u) nz_bits |= (1u << b);
                }
            }
            const tq_select::Scan sc = tq_select::scan_sum(__popc(nz_bits), sh.warp_sums);
            int pos = u_pre + sc.excl;
            while (nz_bits != 0u) {
                const int b = __ffs((int)nz_bits) - 1;
                nz_bits &= nz_bits - 1u;
                if (pos < max_pre) {
                    const int col = lc0 + b;
                    a.union_pages[pos] = a.block_table[col < a.width ? col : a.width - 1];
                    a.page_token_mask[pos] = (uint16_t)ms[b];
                }
                ++pos;
            }
            u_pre += sc.total;
        }
        if (u_pre > max_pre) {
            u_pre = max_pre;
        }
        for (int f = tid; f < n_fp; f += TQ_TOPK_THREADS) {
            if (u_pre + f < a.max_union) {
                const int col = first_fp + f;
                a.union_pages[u_pre + f] = a.block_table[col < a.width ? col : a.width - 1];
                a.page_token_mask[u_pre + f] = (uint16_t)s_fmask[f];
            }
        }
        if (tid == 0) {
            const int total_u = (u_pre + n_fp) < a.max_union ? (u_pre + n_fp) : a.max_union;
            a.indptr[0] = 0;
            a.indptr[1] = total_u;
            a.num_union[0] = total_u;
            a.last_page_len[0] = (seq - 1) % a.page_size + 1;
        }
        return;
    }

    // Fast path 2 (8,192 < first_fp <= 65,536 and M * K <= 4,096, e.g. 64k/128k/256k):
    // 8,192-slot SMEM open-addressing hash table + SMEM bitonic sort of only the
    // U unique pages (64 KiB SMEM total, O(U log^2 U) instead of scanning 32k cols).
    if (first_fp <= 65536 && a.m * a.k <= 4096) {
        constexpr int kHtCap = 8192;
        constexpr unsigned int kHtMask = (unsigned int)(kHtCap - 1);
        int* s_ht_key = reinterpret_cast<int*>(union_smem);
        unsigned int* s_ht_mask32 = union_smem + kHtCap;
        unsigned int* s_packed = s_ht_mask32 + (kHtCap >> 1);
        int4* hk4 = reinterpret_cast<int4*>(s_ht_key);
        for (int i4 = tid; i4 < (kHtCap >> 2); i4 += TQ_TOPK_THREADS) {
            hk4[i4] = make_int4(-1, -1, -1, -1);
        }
        uint4* hm4 = reinterpret_cast<uint4*>(s_ht_mask32);
        for (int i4 = tid; i4 < (kHtCap >> 3); i4 += TQ_TOPK_THREADS) {
            hm4[i4] = make_uint4(0u, 0u, 0u, 0u);
        }
        __syncthreads();

        auto insert_col = [&](int col, unsigned int rbit) {
            if (col >= 0 && col < first_fp) {
                unsigned int h = ((unsigned int)col * 2654435761u) >> 19;
                while (true) {
                    const int prev = atomicCAS(&s_ht_key[h], -1, col);
                    if (prev == -1 || prev == col) {
                        atomicOr(&s_ht_mask32[h >> 1], rbit << ((h & 1) << 4));
                        break;
                    }
                    h = (h + 1u) & kHtMask;
                }
            } else if (col >= first_fp && col <= last_fp && (col - first_fp) < 32) {
                atomicOr(&s_fmask[col - first_fp], rbit);
            }
        };

        const bool vec2 = (((a.k & 1) == 0) && (((uintptr_t)a.selected_ids & 15u) == 0u)
                           && ((a.sel_s0 & 1) == 0));
        if (vec2 && a.m == 8 && a.k == 512 && TQ_TOPK_THREADS == 256) {
            longlong2 vs[8];
            #pragma unroll
            for (int r = 0; r < 8; ++r) {
                vs[r] = reinterpret_cast<const longlong2*>(
                    a.selected_ids + (size_t)r * (size_t)a.sel_s0)[tid];
            }
            #pragma unroll
            for (int r = 0; r < 8; ++r) {
                const unsigned int rbit = 1u << r;
                insert_col((int)vs[r].x, rbit);
                insert_col((int)vs[r].y, rbit);
            }
        } else {
            for (int r = 0; r < a.m; ++r) {
                const int64_t* srow = a.selected_ids + (size_t)r * (size_t)a.sel_s0;
                const unsigned int rbit = 1u << r;
                for (int j = tid; j < a.k; j += TQ_TOPK_THREADS) {
                    insert_col((int)srow[j], rbit);
                }
            }
        }
        __syncthreads();

        // Compact non-empty hash slots into s_packed[0..U) as (col << 16) | mask.
        int U = 0;
        for (int base = 0; base < kHtCap; base += TQ_TOPK_THREADS * 4) {
            const int h0 = base + tid * 4;
            const int4 kv = hk4[h0 >> 2];
            const int ks[4] = {kv.x, kv.y, kv.z, kv.w};
            unsigned int nz_bits = 0u;
            #pragma unroll
            for (int b = 0; b < 4; ++b) {
                if (ks[b] >= 0) nz_bits |= (1u << b);
            }
            const tq_select::Scan sc = tq_select::scan_sum(__popc(nz_bits), sh.warp_sums);
            int pos = U + sc.excl;
            while (nz_bits != 0u) {
                const int b = __ffs((int)nz_bits) - 1;
                nz_bits &= nz_bits - 1u;
                const int h = h0 + b;
                const unsigned int mw = s_ht_mask32[h >> 1];
                const unsigned int mk = (h & 1) ? (mw >> 16) : (mw & 0xFFFFu);
                s_packed[pos] = (((unsigned int)ks[b]) << 16) | mk;
                ++pos;
            }
            U += sc.total;
        }
        int P = 32;
        while (P < U) P <<= 1;
        for (int i = U + tid; i < P; i += TQ_TOPK_THREADS) {
            s_packed[i] = 0xFFFFFFFFu;
        }
        __syncthreads();

        // Warp-register bitonic sort for k = 2..32 (0 barriers!), then SMEM
        // outer steps j >= 32 + warp-register inner merge j = 16..1 (3.7x fewer barriers).
        const int lane = tid & 31;
        const int warp = tid >> 5;
        for (int base = warp * 32; base < P; base += (TQ_TOPK_THREADS >> 5) * 32) {
            unsigned int v = s_packed[base + lane];
            #pragma unroll
            for (int k_w = 2; k_w <= 32; k_w <<= 1) {
                const bool asc_w = (((base + lane) & k_w) == 0);
                #pragma unroll
                for (int j_w = k_w >> 1; j_w > 0; j_w >>= 1) {
                    const unsigned int other = __shfl_xor_sync(0xFFFFFFFFu, v, j_w);
                    const bool hi = (lane & j_w) != 0;
                    const bool want_max = (hi == asc_w);
                    v = want_max ? (v > other ? v : other) : (v < other ? v : other);
                }
            }
            s_packed[base + lane] = v;
        }
        __syncthreads();

        for (int k_sz = 64; k_sz <= P; k_sz <<= 1) {
            for (int j_sz = k_sz >> 1; j_sz >= 32; j_sz >>= 1) {
                for (int i = tid; i < (P >> 1); i += TQ_TOPK_THREADS) {
                    const int lo = (i & ~(j_sz - 1)) << 1;
                    const int idx = lo | (i & (j_sz - 1));
                    const int ixj = idx | j_sz;
                    const unsigned int av = s_packed[idx];
                    const unsigned int bv = s_packed[ixj];
                    const bool asc = ((idx & k_sz) == 0);
                    if ((av > bv) == asc) {
                        s_packed[idx] = bv;
                        s_packed[ixj] = av;
                    }
                }
                __syncthreads();
            }
            for (int base = warp * 32; base < P; base += (TQ_TOPK_THREADS >> 5) * 32) {
                unsigned int v = s_packed[base + lane];
                const bool asc_w = ((base & k_sz) == 0);
                #pragma unroll
                for (int j_w = 16; j_w > 0; j_w >>= 1) {
                    const unsigned int other = __shfl_xor_sync(0xFFFFFFFFu, v, j_w);
                    const bool hi = (lane & j_w) != 0;
                    const bool want_max = (hi == asc_w);
                    v = want_max ? (v > other ? v : other) : (v < other ? v : other);
                }
                s_packed[base + lane] = v;
            }
            __syncthreads();
        }

        const int max_pre = a.max_union > n_fp ? a.max_union - n_fp : 0;
        const int u_pre = U < max_pre ? U : max_pre;
        for (int u = tid; u < u_pre; u += TQ_TOPK_THREADS) {
            const unsigned int pk = s_packed[u];
            const int col = (int)(pk >> 16);
            a.union_pages[u] = a.block_table[col < a.width ? col : a.width - 1];
            a.page_token_mask[u] = (uint16_t)(pk & 0xFFFFu);
        }
        for (int f = tid; f < n_fp; f += TQ_TOPK_THREADS) {
            if (u_pre + f < a.max_union) {
                const int col = first_fp + f;
                a.union_pages[u_pre + f] = a.block_table[col < a.width ? col : a.width - 1];
                a.page_token_mask[u_pre + f] = (uint16_t)s_fmask[f];
            }
        }
        if (tid == 0) {
            const int total_u = (u_pre + n_fp) < a.max_union ? (u_pre + n_fp) : a.max_union;
            a.indptr[0] = 0;
            a.indptr[1] = total_u;
            a.num_union[0] = total_u;
            a.last_page_len[0] = (seq - 1) % a.page_size + 1;
        }
        return;
    }

    // Fallback (> 262k tokens or M * K > 4,096): O(M * K) parallel 2-way merge.
    const int cap = a.m * a.k > 0 ? a.m * a.k : 1;
    unsigned int* buf_a = union_smem;
    unsigned int* buf_b = union_smem + cap;

    // Each row r is sorted ascending with -1 padding at the end: binary-search
    // the pre-frontier prefix length per row in parallel (1 thread per row).
    if (tid < a.m) {
        const int64_t* srow = a.selected_ids + (size_t)tid * (size_t)a.sel_s0;
        int lo = 0, hi = a.k;
        while (lo < hi) {
            const int mid = (lo + hi) >> 1;
            const int64_t v = srow[mid];
            if (v >= 0 && v < first_fp) {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        s_off[tid + 1] = lo;
        // Scan trailing frontier elements (at most n_fp <= 32).
        const unsigned int rbit = 1u << tid;
        for (int j = lo; j < a.k; ++j) {
            const int col = (int)srow[j];
            if (col < 0 || col > last_fp) break;
            if (col >= first_fp && (col - first_fp) < 32) {
                atomicOr(&s_fmask[col - first_fp], rbit);
            }
        }
    }
    __syncthreads();
    if (tid == 0) {
        int acc = 0;
        s_off[0] = 0;
        for (int r = 0; r < a.m; ++r) {
            acc += s_off[r + 1];
            s_off[r + 1] = acc;
        }
    }
    __syncthreads();
    const int total = s_off[a.m];
    // Flat parallel copy of all M rows into buf_a.
    for (int r = 0; r < a.m; ++r) {
        const int r0 = s_off[r];
        const int rlen = s_off[r + 1] - r0;
        const int64_t* srow = a.selected_ids + (size_t)r * (size_t)a.sel_s0;
        for (int j = tid; j < rlen; j += TQ_TOPK_THREADS) {
            buf_a[r0 + j] = (((unsigned int)srow[j]) << 4) | (unsigned int)r;
        }
    }
    __syncthreads();

    // Parallel all-pairs 2-way binary-search merge (all pairs in parallel per stage!).
    unsigned int* src = buf_a;
    unsigned int* dst = buf_b;
    int n_runs = a.m;
    while (n_runs > 1) {
        const int pairs = n_runs >> 1;
        const int tpp = TQ_TOPK_THREADS / pairs;
        const int p = tid / tpp;
        const int ltid = tid - p * tpp;
        if (p < pairs) {
            const int a0 = s_off[2 * p];
            const int a1 = s_off[2 * p + 1];
            const int b1 = s_off[2 * p + 2];
            const int nA = a1 - a0;
            const int nB = b1 - a1;
            const unsigned int* A = src + a0;
            const unsigned int* B = src + a1;
            unsigned int* out = dst + a0;
            for (int i = ltid; i < nA; i += tpp) {
                const unsigned int x = A[i];
                out[i + lower_bound_u32(B, nB, x)] = x;
            }
            for (int i = ltid; i < nB; i += tpp) {
                const unsigned int y = B[i];
                out[i + lower_bound_u32(A, nA, y)] = y;
            }
        }
        if (n_runs & 1) {
            const int c0 = s_off[n_runs - 1];
            const int c1 = s_off[n_runs];
            for (int i = c0 + tid; i < c1; i += TQ_TOPK_THREADS) {
                dst[i] = src[i];
            }
        }
        __syncthreads();
        if (tid == 0) {
            const int next_runs = (n_runs + 1) >> 1;
            for (int q = 0; q < pairs; ++q) {
                s_off[q + 1] = s_off[2 * q + 2];
            }
            if (n_runs & 1) {
                s_off[next_runs] = s_off[n_runs];
            }
        }
        __syncthreads();
        n_runs = (n_runs + 1) >> 1;
        unsigned int* tmp = src;
        src = dst;
        dst = tmp;
    }

    // Deduplicate sorted src[0..total) in ONE scan_sum pass!
    const int max_pre = a.max_union > n_fp ? a.max_union - n_fp : 0;
    const int per = (total + TQ_TOPK_THREADS - 1) / TQ_TOPK_THREADS;
    const int s0 = tid * per;
    const int s1 = (s0 + per < total) ? (s0 + per) : total;
    int my_new = 0;
    for (int i = s0; i < s1; ++i) {
        if (i == 0 || (src[i] >> 4) != (src[i - 1] >> 4)) {
            ++my_new;
        }
    }
    const tq_select::Scan sc = tq_select::scan_sum(my_new, sh.warp_sums);
    const int u_pre = sc.total < max_pre ? sc.total : max_pre;
    for (int u = tid; u < u_pre; u += TQ_TOPK_THREADS) {
        dst[u] = 0u;
    }
    __syncthreads();
    if (s0 < s1) {
        int u = sc.excl;
        int i = s0;
        // If s0 continues the previous thread's column, atomicOr into u - 1.
        if (i > 0 && (src[i] >> 4) == (src[i - 1] >> 4)) {
            const unsigned int prev_col = src[i] >> 4;
            unsigned int m = 0u;
            while (i < s1 && (src[i] >> 4) == prev_col) {
                m |= 1u << (src[i] & 15u);
                ++i;
            }
            if (u - 1 < max_pre) {
                atomicOr(&dst[u - 1], m);
            }
        }
        while (i < s1) {
            const unsigned int col = src[i] >> 4;
            unsigned int m = 0u;
            while (i < s1 && (src[i] >> 4) == col) {
                m |= 1u << (src[i] & 15u);
                ++i;
            }
            if (u < max_pre) {
                atomicOr(&dst[u], m);
                a.union_pages[u] = a.block_table[(int)col < a.width ? (int)col : a.width - 1];
            }
            ++u;
        }
    }
    __syncthreads();

    for (int u = tid; u < u_pre; u += TQ_TOPK_THREADS) {
        a.page_token_mask[u] = (uint16_t)dst[u];
    }
    for (int f = tid; f < n_fp; f += TQ_TOPK_THREADS) {
        if (u_pre + f < a.max_union) {
            const int col = first_fp + f;
            a.union_pages[u_pre + f] = a.block_table[col < a.width ? col : a.width - 1];
            a.page_token_mask[u_pre + f] = (uint16_t)s_fmask[f];
        }
    }
    if (tid == 0) {
        const int total_u = (u_pre + n_fp) < a.max_union ? (u_pre + n_fp) : a.max_union;
        a.indptr[0] = 0;
        a.indptr[1] = total_u;
        a.num_union[0] = total_u;
        a.last_page_len[0] = (seq - 1) % a.page_size + 1;
    }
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
    (const void*)tq_sparse_topk_kernel,        (const void*)tq_sparse_index_plan_kernel,
    (const void*)tq_sparse_index_score_kernel, (const void*)tq_sparse_index_score_ring_kernel,
    (const void*)tq_sparse_index_key_store_kernel,
    (const void*)tq_sparse_index_score_verify_kernel,
    (const void*)tq_sparse_index_select_verify_kernel,
    (const void*)tq_sparse_index_merge_verify_kernel,
    (const void*)tq_build_union_pages_kernel};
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
        t->k[kTopkIndexScoreRing] = (const void*)tq_sparse_index_score_ring_kernel;
        t->k[kTopkIndexKeyStore] = (const void*)tq_sparse_index_key_store_kernel;
        t->k[kTopkIndexScoreVerify] = (const void*)tq_sparse_index_score_verify_kernel;
        t->k[kTopkIndexSelectVerify] = (const void*)tq_sparse_index_select_verify_kernel;
        t->k[kTopkIndexMergeVerify] = (const void*)tq_sparse_index_merge_verify_kernel;
        t->k[kTopkBuildUnionPages] = (const void*)tq_build_union_pages_kernel;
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

void tq_sparse_index_key_store(std::vector<c10::optional<torch::Tensor>> tensors,
                               std::vector<int64_t> ints)
{
    tkv_aux::sparse_index_key_store(in_process_topk(), tensors, ints);
}

void tq_build_union_pages(torch::Tensor selected_ids, torch::Tensor block_table,
                          torch::Tensor seq_len, torch::Tensor union_pages,
                          torch::Tensor page_token_mask, torch::Tensor indptr,
                          torch::Tensor last_page_len, torch::Tensor num_union, int64_t page_size)
{
    tkv_aux::build_union_pages(in_process_topk(), selected_ids, block_table, seq_len, union_pages,
                               page_token_mask, indptr, last_page_len, num_union, page_size);
}
#endif
