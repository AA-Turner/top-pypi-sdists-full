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
#include <cuda_runtime.h>
#include <mma.h>

#include "_tkv_aux_meta.h"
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

// Key tile `tile` (TQ_INDEX_COLS columns of the row), each key rotated at its
// column's position. `page` is tile_page() of this thread's column.
__device__ __forceinline__ void stage_keys(const TqIndexScoreArgs& a, __nv_bfloat16* ks, int row,
                                           int t, int tile, int max_live, int ld, int page)
{
    const int D = a.dim;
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

// (rows_pad x D) . (D x TQ_INDEX_COLS) on the s8 tensor cores: each group of
// TQ_INDEX_S8_GROUP channels is one m16n8k32 step summed exactly in int32,
// then scaled by its query and key scales and added in fp32 in group order.
// Stored to `acc_s`, which nothing being scored overlaps, so no barrier
// separates the products from the stores.
__device__ __forceinline__ void score_tile_s8(const unsigned char* q8, const unsigned char* ks,
                                              float* acc_s, int rows_pad)
{
    constexpr int kNTiles = TQ_INDEX_COLS / 8;
    constexpr int kGroups = TQ_INDEX_MAX_DIM / TQ_INDEX_S8_GROUP;
    const int lane = threadIdx.x & 31;
    const int gid = lane >> 2;
    const int t4 = lane & 3;
    const int items = (rows_pad / 16) * kNTiles;
    for (int f = threadIdx.x >> 5; f < items; f += TQ_TOPK_WARPS) {
        const int m = f / kNTiles;
        const int nt = f - m * kNTiles;
        const unsigned char* qa = q8 + (size_t)(m * 16 + gid) * TQ_INDEX_S8_SLOT;
        const unsigned char* qb = qa + 8 * TQ_INDEX_S8_SLOT;
        const unsigned char* kc = ks + (size_t)(nt * 8 + gid) * TQ_INDEX_S8_SLOT;
        const unsigned char* k0 = ks + (size_t)(nt * 8 + 2 * t4) * TQ_INDEX_S8_SLOT;
        const unsigned char* k1 = k0 + TQ_INDEX_S8_SLOT;
        float out[4] = {0.f, 0.f, 0.f, 0.f};
#pragma unroll
        for (int g = 0; g < kGroups; ++g) {
            const int o = g * TQ_INDEX_S8_GROUP + 4 * t4;
            int32_t c[4] = {0, 0, 0, 0};
            tq_mma::mma_16832_s8(c, *(const uint32_t*)(qa + o), *(const uint32_t*)(qb + o),
                                 *(const uint32_t*)(qa + o + 16), *(const uint32_t*)(qb + o + 16),
                                 *(const uint32_t*)(kc + o), *(const uint32_t*)(kc + o + 16));
            const float sa = ((const float*)(qa + TQ_INDEX_MAX_DIM))[g];
            const float sb = ((const float*)(qb + TQ_INDEX_MAX_DIM))[g];
            const float s0 = ((const float*)(k0 + TQ_INDEX_MAX_DIM))[g];
            const float s1 = ((const float*)(k1 + TQ_INDEX_MAX_DIM))[g];
            out[0] = fmaf(sa * s0, (float)c[0], out[0]);
            out[1] = fmaf(sa * s1, (float)c[1], out[1]);
            out[2] = fmaf(sb * s0, (float)c[2], out[2]);
            out[3] = fmaf(sb * s1, (float)c[3], out[3]);
        }
        float* r0 = acc_s + (size_t)(m * 16 + gid) * TQ_INDEX_ACC_LD + nt * 8 + 2 * t4;
        *(float2*)r0 = make_float2(out[0], out[1]);
        *(float2*)(r0 + 8 * TQ_INDEX_ACC_LD) = make_float2(out[2], out[3]);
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

// Token t's selection by `m` CTAs, this one of rank `r`: each takes an equal
// run of the token's tiles. Every CTA of the m reads the same sums and so
// derives the same digits and walks the same levels; one CTA alone needs no
// global histogram, no counts and no barrier.
// l0_summed: the level-0 histogram was summed while scoring, and the group's
// barrier after the scores ordered it (persist_group).
__device__ void persist_select(const TqIndexScoreArgs& a, int t, int row, int r, int m,
                               unsigned int* hist, tq_select::Shared& sh, PersistState& s,
                               bool l0_summed)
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
    unsigned int* words = persist_token_words(a, t);
    int* bar = persist_token_bar(a, t);
    int phase = 0;
    const float* srow = a.scores + (size_t)t * (size_t)a.sc_s0;
    if (threadIdx.x == 0) {
        s.prefix = 0u;
        s.above_shift = 32;
        s.need = a.k;
        s.cnt_gt = 0;
        s.n_sel = 0;
        s.shift = 0;
        s.open = 1;
    }
    __syncthreads();

    const int level_bits[3] = {TQ_TOPK_L0_BITS, TQ_TOPK_L1_BITS, TQ_TOPK_L2_BITS};
    const int level_base[3] = {0, 1 << TQ_TOPK_L0_BITS,
                               (1 << TQ_TOPK_L0_BITS) + (1 << TQ_TOPK_L1_BITS)};
    for (int level = 0; level < 3; ++level) {
        if (!s.open) {
            break;
        }
        const int bits = level_bits[level];
        const int n_bins = 1 << bits;
        const unsigned int prefix = s.prefix;
        const int above_shift = s.above_shift;
        const int shift = above_shift - bits;
        if (level == 0 && l0_summed) {
            const unsigned int* gh = words;
            for (int b = threadIdx.x; b < n_bins; b += TQ_TOPK_THREADS) {
                hist[b] = __ldcg(gh + b);
            }
            __syncthreads();
        } else {
        for (int b = threadIdx.x; b < n_bins; b += TQ_TOPK_THREADS) {
            hist[b] = 0u;
        }
        __syncthreads();
        for (int i0 = c0; i0 < hi; i0 += TQ_TOPK_THREADS) {
            const int i = i0 + (int)threadIdx.x;
            unsigned int bin = TQ_TOPK_NO_BIN;
            if (i < hi) {
                const unsigned int key = tq_select::key_of(__ldcg(srow + i));
                const bool in =
                    above_shift >= 32 || (key >> above_shift) == (prefix >> above_shift);
                if (in) {
                    bin = (key >> shift) & (unsigned int)(n_bins - 1);
                }
            }
            const unsigned int peers = __match_any_sync(0xFFFFFFFFu, bin);
            if (bin != TQ_TOPK_NO_BIN && (threadIdx.x & 31) == (__ffs((int)peers) - 1)) {
                atomicAdd(&hist[bin], (unsigned int)__popc(peers));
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
        tq_select::find_digit(hist, n_bins, s.need, level == 0, sh);
        if (threadIdx.x == 0) {
            const int need = sh.need;
            if (level == 0) {
                s.n_sel = need;
            }
            if (need == 0) {
                s.need = 0;
                s.open = 0;
            } else {
                s.cnt_gt += sh.above;
                s.need = need - sh.above;
                s.prefix |= ((unsigned int)sh.digit) << shift;
                s.above_shift = shift;
                s.shift = shift;
                if (s.need == sh.at || level == 2) {
                    s.open = 0;
                }
            }
        }
        __syncthreads();
    }

    // Each CTA's count of its selected columns, then the index-order write.
    const PersistState st = s;
    int bg = 0;
    int be = 0;
    if (m > 1) {
        const unsigned int ph = st.prefix >> st.shift;
        int gt = 0;
        int eq = 0;
        if (st.n_sel > 0) {
            for (int i = c0 + (int)threadIdx.x; i < hi; i += TQ_TOPK_THREADS) {
                const unsigned int h = tq_select::key_of(__ldcg(srow + i)) >> st.shift;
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
        const ScratchEntries entries{a.scores + (size_t)t * (size_t)a.sc_s0 + c0};
        const PageEmitter emit{&a, t, row};
        tq_select::emit_index_order(
            entries, hi - c0, th, sh, [&](int rank, int i, unsigned int) { emit(rank, c0 + i); },
            bg, be);
    }
    __syncthreads();
    if (r == 0) {
        finish_token(a, t, row, st.n_sel);
    }
    __syncthreads();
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
    const int t0 = (int)(((long long)tiles * p) / P);
    const int t1 = (int)(((long long)tiles * (p + 1)) / P);
    const int D = a.dim;
    const int ld = D + TQ_INDEX_PAD;
    const int rows = n_tok * a.heads;
    const int rows_pad = (rows + 15) & ~15;
    __nv_bfloat16* ks = (__nv_bfloat16*)tile_smem;
    float* acc_s = (float*)tile_smem;
    unsigned int* hist = (unsigned int*)tile_smem;
    int* bar = a.counters + g;
    int* gone = a.counters + gridDim.x + (size_t)g * (size_t)a.max_chunks;
    int phase = 0;

    // Zero this CTA's share of the group's histograms; the first barrier
    // orders it before any CTA adds to them.
    for (int j = 0; j < n_tok; ++j) {
        unsigned int* w = persist_token_words(a, start + j);
        const int lo = (int)(((long long)TQ_PERSIST_HIST_WORDS * p) / P);
        const int hi = (int)(((long long)TQ_PERSIST_HIST_WORDS * (p + 1)) / P);
        for (int i = lo + (int)threadIdx.x; i < hi; i += TQ_TOPK_THREADS) {
            w[i] = 0u;
        }
        if (p == 0 && threadIdx.x == 0) {
            *persist_token_bar(a, start + j) = 0;
        }
    }

    // The zeroing's half of a barrier: waited on only once the scores are
    // in, where the level-0 histogram summed while scoring is added.
    persist_arrive(bar, phase);
    // One token's level-0 histogram summed as its scores are written: its
    // selection's CTAs and column runs are the scoring's (persist_select).
    unsigned int* l0 = a.l0_off > 0 && n_tok == 1 ? (unsigned int*)(tile_smem + a.l0_off) : nullptr;
    if (l0 != nullptr) {
        for (int b = threadIdx.x; b < (1 << TQ_TOPK_L0_BITS); b += TQ_TOPK_THREADS) {
            l0[b] = 0u;
        }
    }
    // int8 keys score on the s8 tensor cores from the queries' int8 codes,
    // which follow the bf16 rows.
    unsigned char* q8 = RING && a.key_fmt == 2 ? (unsigned char*)qs + (size_t)rows_pad * ld * 2
                                               : nullptr;
    // With a ring, tile c + 1's raw keys are in flight while tile c is
    // rotated and scored; its page index is read a tile further ahead still.
    // int8 keys ring through a.ring_n slots, a.ring_n - 1 tiles in flight,
    // and score into an accumulator area of their own past the slots.
    int page = 0;
    const int S = a.ring_n;
    if (q8 != nullptr) {
        for (int i = 0; i < S - 1; ++i) {
            if (t0 + i < t1) {
                fetch_keys_s8(a, tile_smem + (size_t)i * (size_t)a.ring, t0 + i, max_live,
                              tile_page(a, row, start, t0 + i, max_live));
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
        stage_queries(a, qs, start, rows, rows_pad, ld, q8);
    }
    for (int c = t0; c < t1; ++c) {
        __syncthreads();
        if (q8 != nullptr) {
            const int nx = c + S - 1;
            if (nx < t1) {
                fetch_keys_s8(a, tile_smem + (size_t)((nx - t0) % S) * (size_t)a.ring, nx,
                              max_live, clamp_page(a, page));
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
            score_tile_s8(q8, tile_smem + (size_t)((c - t0) % S) * (size_t)a.ring, acc_s,
                          rows_pad);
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
                v = tile_score(a, acc_s, j, t, n);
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
    persist_wait(bar, P, phase);  // histograms and token barriers zeroed
    if (l0 != nullptr) {
        unsigned int* gh = persist_token_words(a, start);
        for (int b = threadIdx.x; b < (1 << TQ_TOPK_L0_BITS); b += TQ_TOPK_THREADS) {
            const unsigned int v = l0[b];
            if (v != 0u) {
                atomicAdd(gh + b, v);
            }
        }
    }
    __threadfence();
    persist_barrier(bar, P, phase);  // scores written, level-0 histogram summed

    // Each token selects on a share of the group's CTAs of its own (all of
    // them for one token, one CTA for several tokens when there are fewer
    // CTAs than tokens), over the scores every CTA wrote: the scoring shares
    // the key tiles, the selection never walks a group's tokens serially.
    for (int j = 0; j < n_tok; ++j) {
        const int lo = (int)(((long long)P * j) / n_tok);
        int hi = (int)(((long long)P * (j + 1)) / n_tok);
        hi = hi > lo ? hi : lo + 1;
        if (p >= lo && p < hi) {
            persist_select(a, start + j, row, p - lo, hi - lo, hist, sh, *st, l0 != nullptr);
        }
    }
    // The last CTA out rewinds the group's barrier for the next launch.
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
#endif

}  // namespace

// One warp per pooled key (TqIndexKeyStoreArgs), four channels per lane, the
// layout the Hadamard takes: the key is rotated as the score kernel rotates a
// key (rotated_key8: fp32 products, rounded to bf16), then stored as int8.
__device__ __forceinline__ void index_key_store(const TqIndexKeyStoreArgs& a)
{
    const int lane = threadIdx.x & 31;
    const int r = (int)blockIdx.x * TQ_TOPK_WARPS + ((int)threadIdx.x >> 5);
    if (r >= a.n) {
        return;
    }
    const int page = a.pages[r];
    if (page < 0 || page >= a.num_pages) {
        return;
    }
    const __nv_bfloat16* src = (const __nv_bfloat16*)a.rows + (size_t)r * (size_t)a.rows_s0;
    const float2 lo = __bfloat1622float2(*(const __nv_bfloat162*)(src + 4 * lane));
    const float2 hi = __bfloat1622float2(*(const __nv_bfloat162*)(src + 4 * lane + 2));
    float x[4] = {lo.x, lo.y, hi.x, hi.y};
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
    // The queries come first (ringing int8 keys, their int8 codes after
    // them); the key tile, its accumulators and the selection's histogram take
    // turns after them.
    __nv_bfloat16* qs = (__nv_bfloat16*)tq_index_smem;
    unsigned char* tile_smem =
        tq_index_smem + (size_t)rows_pad * ld * 2
        + (RING && a.key_fmt == 2 ? (size_t)rows_pad * TQ_INDEX_S8_SLOT : 0);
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
        return;
    }
    if (a.n_chunks == 0) {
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
    stage_queries(a, qs, start, rows, rows_pad, ld);
    for (int j = threadIdx.x; j < n_tok; j += TQ_TOPK_THREADS) {
        s_cnt[j] = 0;
        s_tau[j] = 0u;
        s_on[j] = 0;
    }
    int page = tile_page(a, row, start, tile_lo, max_live);
    for (int tile = tile_lo; tile < tile_hi; ++tile) {
        __syncthreads();
        // Make room: a slot one more tile could overflow keeps its top k, and
        // the k-th key becomes the token's threshold.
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
        stage_keys(a, ks, row, start, tile, max_live, ld, page);
        __syncthreads();
        page = tile_page(a, row, start, tile + 1, max_live);
        score_tile(qs, ks, acc_s, rows_pad, D, ld);
        // Append what can still reach the token's top k, in column order:
        // one warp per token, a ballot per 32 columns.
        const unsigned int below = (1u << lane) - 1u;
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
                        key = tq_select::key_of(tile_score(a, acc_s, j, t, n));
                        take = !on || key > tau;
                    }
                } else {
                    // A unit's lanes reduce to its best live column; its first lane appends.
                    float v = w < lv ? tile_score(a, acc_s, j, t, n) : -INFINITY;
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
            }
        }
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

__global__ __launch_bounds__(TQ_TOPK_THREADS) void tq_sparse_index_key_store_kernel(const __grid_constant__ TqIndexKeyStoreArgs a)
{
    index_key_store(a);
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
    (const void*)tq_sparse_index_score_kernel, (const void*)tq_sparse_index_score_ring_kernel,
    (const void*)tq_sparse_index_key_store_kernel};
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
#endif
