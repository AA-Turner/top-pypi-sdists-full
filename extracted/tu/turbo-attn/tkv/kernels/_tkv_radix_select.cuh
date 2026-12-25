// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// Block-wide radix selection of the k highest float scores of one row, shared
// by the generic sparse top-k (_cuda_sparse_topk.cu, tq_sparse_topk_kernel)
// and the fused indexer score-select (tq_sparse_index_score_kernel).
//
// The threshold is found by a radix descent (11/11/10 bits) over a monotone
// unsigned image of the score, so no sorted permutation of the row is ever
// materialised. Each level's digit is found by a block-wide suffix scan of the
// histogram, never by one thread walking the bins: a serial walk costs one
// shared-memory read per bin per level, and at a served width it was the
// kernel's whole runtime.
//
// A pass visits the row in sweeps of TQ_TOPK_RUN sub-tiles of one entry per
// thread: every load of a sweep is issued before any is used, so a thread
// keeps TQ_TOPK_RUN reads in flight instead of one, and the emission's rank
// scan is taken once per sweep. A row is read through an accessor with
// `Raw fetch(i)`, the loads alone, and `Entry decode(raw, i)`, which turns
// what they read into the entry's key and whether it competes. `kCollapses`
// says whether many entries of a warp can share one histogram bin (masked or
// padded rows): the histogram then aggregates them per warp before its
// shared atomic instead of letting them serialise on one address.
//
// One CTA owns one row. Every function here must be reached by every thread
// of the CTA: they hold barriers.
#pragma once

#include <cuda_runtime.h>

#include <cstdint>

#ifndef TQ_TOPK_THREADS
#define TQ_TOPK_THREADS 256
#endif

#define TQ_TOPK_WARPS (TQ_TOPK_THREADS / 32)

// Digit widths of the radix descent, most significant first. They sum to 32,
// so the last level resolves the key exactly and anything still tied there
// holds an equal score rather than an equal digit prefix.
#define TQ_TOPK_L0_BITS 11
#define TQ_TOPK_L1_BITS 11
#define TQ_TOPK_L2_BITS 10
#define TQ_TOPK_MAX_BINS (1 << TQ_TOPK_L0_BITS)

// Sub-tiles per sweep of a pass: as many loads in flight as the fused
// score-select's register budget (four resident CTAs) holds without a spill;
// tests/kernels/test_sparse_topk_kernel.py::test_ptxas_gate checks it.
#ifndef TQ_TOPK_RUN
#define TQ_TOPK_RUN 6
#endif
#define TQ_TOPK_SWEEP (TQ_TOPK_THREADS * TQ_TOPK_RUN)

// Bin value no digit can take, marking a lane that contributes no count.
#define TQ_TOPK_NO_BIN 0xFFFFFFFFu

namespace tq_select {

// Order-preserving unsigned image of a float under the ordering the reference
// `Tensor.topk` imposes: NaN of either sign above every number, and -0.0 equal
// to +0.0 so the two tie instead of ordering by sign bit.
__device__ __forceinline__ unsigned int key_of(float v)
{
    // Branch-free: a branch here sits between a sweep's loads and keeps the
    // compiler from issuing them together.
    unsigned int b = __float_as_uint(v);
    b = b == 0x80000000u ? 0u : b;
    const unsigned int key = b ^ ((b & 0x80000000u) ? 0xFFFFFFFFu : 0x80000000u);
    return v != v ? 0xFFFFFFFFu : key;
}

// The float whose image is `key`: key_of(score_of(k)) == k for every k.
__device__ __forceinline__ float score_of(unsigned int key)
{
    return __uint_as_float((key & 0x80000000u) ? (key ^ 0x80000000u) : ~key);
}

// One entry as the descent sees it: its key, and whether it competes at all.
struct Entry {
    unsigned int key;
    bool ok;
};

struct Scan {
    int excl;   // exclusive prefix of this thread's value over the CTA
    int total;  // CTA-wide sum
};

// Shared state of one selection; the kernel places it in static shared memory.
struct Shared {
    unsigned int warp_counts[TQ_TOPK_WARPS];
    // Per (sub-tile, warp) counts of one emission sweep, in index order:
    // above the threshold in the high half, at it in the low half; then
    // their exclusive prefix, and the sweep's sum.
    int sweep_cnt[TQ_TOPK_RUN * TQ_TOPK_WARPS];
    int sweep_sum;
    int warp_sums[TQ_TOPK_WARPS];
    int digit;
    int above;
    int at;
    int need;
};

// Every thread of every warp must reach this: the ballot is warp-wide, so a
// lane that branched away would drop out of its warp's count.
__device__ __forceinline__ Scan scan_pred(int pred, unsigned int* warp_counts)
{
    const unsigned int mask = __ballot_sync(0xFFFFFFFFu, pred != 0);
    const int lane = threadIdx.x & 31;
    const int warp = threadIdx.x >> 5;
    const int within = __popc(mask & ((1u << lane) - 1u));
    if (lane == 0) {
        warp_counts[warp] = (unsigned int)__popc(mask);
    }
    __syncthreads();
    Scan s;
    s.excl = within;
    s.total = 0;
    for (int w = 0; w < TQ_TOPK_WARPS; ++w) {
        const int c = (int)warp_counts[w];
        if (w < warp) {
            s.excl += c;
        }
        s.total += c;
    }
    __syncthreads();
    return s;
}

// Exclusive prefix sum of one int per thread, in thread order.
template <bool SYNC_TAIL = true>
__device__ __forceinline__ Scan scan_sum(int v, int* warp_sums)
{
    const int lane = threadIdx.x & 31;
    const int warp = threadIdx.x >> 5;
    int x = v;
#pragma unroll
    for (int o = 1; o < 32; o <<= 1) {
        const int y = __shfl_up_sync(0xFFFFFFFFu, x, o);
        if (lane >= o) {
            x += y;
        }
    }
    if (lane == 31) {
        warp_sums[warp] = x;
    }
    __syncthreads();
    Scan s;
    s.excl = x - v;
    s.total = 0;
    for (int w = 0; w < TQ_TOPK_WARPS; ++w) {
        const int c = warp_sums[w];
        if (w < warp) {
            s.excl += c;
        }
        s.total += c;
    }
    if constexpr (SYNC_TAIL) {
        __syncthreads();
    }
    return s;
}

// The digit of one level: the highest bin whose suffix count reaches `need`.
// Thread i owns a run of bins counted from the top, so an exclusive prefix
// over thread order is a suffix over bins; exactly one thread's run holds the
// crossing. With `clamp`, `need` is first cut to the histogram's total, which
// is how a selection over eligible entries learns how many there are.
__device__ __forceinline__ void find_digit(const unsigned int* hist, int n_bins, int need,
                                           bool clamp, Shared& sh)
{
    if (TQ_TOPK_THREADS == 256 && (n_bins == 2048 || n_bins == 1024)) {
        const uint4* h4 = (const uint4*)hist;
        const int rtid = 255 - (int)threadIdx.x;
        if (n_bins == 2048) {
            const uint4 v0 = h4[2 * rtid];
            const uint4 v1 = h4[2 * rtid + 1];
            const int local = (int)(v0.x + v0.y + v0.z + v0.w + v1.x + v1.y + v1.z + v1.w);
            const Scan s = scan_sum<false>(local, sh.warp_sums);
            if (clamp && s.total < need) {
                need = s.total;
            }
            if (need > 0 && s.excl < need && s.excl + local >= need) {
                const int lo = rtid * 8;
                int above = s.excl;
                int d = lo;
                int cb = (int)v1.w;
                if (above + cb >= need) { d = lo + 7; }
                else if (above += cb, cb = (int)v1.z, above + cb >= need) { d = lo + 6; }
                else if (above += cb, cb = (int)v1.y, above + cb >= need) { d = lo + 5; }
                else if (above += cb, cb = (int)v1.x, above + cb >= need) { d = lo + 4; }
                else if (above += cb, cb = (int)v0.w, above + cb >= need) { d = lo + 3; }
                else if (above += cb, cb = (int)v0.z, above + cb >= need) { d = lo + 2; }
                else if (above += cb, cb = (int)v0.y, above + cb >= need) { d = lo + 1; }
                else { above += cb; cb = (int)v0.x; d = lo; }
                sh.digit = d;
                sh.above = above;
                sh.at = cb;
            }
        } else {
            const uint4 v0 = h4[rtid];
            const int local = (int)(v0.x + v0.y + v0.z + v0.w);
            const Scan s = scan_sum<false>(local, sh.warp_sums);
            if (clamp && s.total < need) {
                need = s.total;
            }
            if (need > 0 && s.excl < need && s.excl + local >= need) {
                const int lo = rtid * 4;
                int above = s.excl;
                int d = lo;
                int cb = (int)v0.w;
                if (above + cb >= need) { d = lo + 3; }
                else if (above += cb, cb = (int)v0.z, above + cb >= need) { d = lo + 2; }
                else if (above += cb, cb = (int)v0.y, above + cb >= need) { d = lo + 1; }
                else { above += cb; cb = (int)v0.x; d = lo; }
                sh.digit = d;
                sh.above = above;
                sh.at = cb;
            }
        }
        if (threadIdx.x == 0) {
            sh.need = need;
        }
        __syncthreads();
        return;
    }
    const int per = (n_bins + TQ_TOPK_THREADS - 1) / TQ_TOPK_THREADS;
    const int hi = n_bins - 1 - (int)threadIdx.x * per;
    const int lo = hi - per + 1 < 0 ? 0 : hi - per + 1;
    int local = 0;
    for (int b = hi; b >= lo; --b) {
        local += (int)hist[b];
    }
    const Scan s = scan_sum(local, sh.warp_sums);
    if (clamp && s.total < need) {
        need = s.total;
    }
    if (need > 0 && s.excl < need && s.excl + local >= need) {
        int above = s.excl;
        for (int b = hi; b >= lo; --b) {
            const int cb = (int)hist[b];
            if (above + cb >= need) {
                sh.digit = b;
                sh.above = above;
                sh.at = cb;
                break;
            }
            above += cb;
        }
    }
    if (threadIdx.x == 0) {
        sh.need = need;
    }
    __syncthreads();
}

// Where the descent stopped: entries whose key, above bit `shift`, is greater
// than `prefix`'s are selected outright (`cnt_gt` of them); `need` of those
// equal to it are taken lowest index first. `n_sel` is the selection's size.
struct Threshold {
    unsigned int prefix;
    int shift;
    int need;
    int cnt_gt;
    int n_sel;
};

// The descent over the first `n` entries of a row, read through `entry_at`
// (fetch, decode: above); `k` caps the selection, which is
// further cut to the number of competing entries.
template <class EntryAt>
__device__ Threshold descend(EntryAt entry_at, int n, int k, unsigned int* hist, Shared& sh)
{
    Threshold th;
    th.prefix = 0u;
    th.shift = 0;
    th.need = 0;
    th.cnt_gt = 0;
    th.n_sel = 0;

    unsigned int prefix = 0u;
    int above_shift = 32;
    int need = k;
    int cnt_gt = 0;
    const int level_bits[3] = {TQ_TOPK_L0_BITS, TQ_TOPK_L1_BITS, TQ_TOPK_L2_BITS};
    for (int level = 0; level < 3 && need > 0; ++level) {
        const int bits = level_bits[level];
        const int n_bins = 1 << bits;
        const int shift = above_shift - bits;

        for (int b = threadIdx.x; b < n_bins; b += TQ_TOPK_THREADS) {
            hist[b] = 0u;
        }
        __syncthreads();

        for (int sweep = 0; sweep < n; sweep += TQ_TOPK_SWEEP) {
            typename EntryAt::Raw raw[TQ_TOPK_RUN];
#pragma unroll
            for (int r = 0; r < TQ_TOPK_RUN; ++r) {
                const int i = sweep + r * TQ_TOPK_THREADS + (int)threadIdx.x;
                if (i < n) {
                    raw[r] = entry_at.fetch(i);
                }
            }
#pragma unroll
            for (int r = 0; r < TQ_TOPK_RUN; ++r) {
                const int i = sweep + r * TQ_TOPK_THREADS + (int)threadIdx.x;
                Entry e;
                e.ok = false;
                e.key = 0u;
                if (i < n) {
                    e = entry_at.decode(raw[r], i);
                }
                const bool in_subtree =
                    (above_shift >= 32) || ((e.key >> above_shift) == (prefix >> above_shift));
                const unsigned int bin = (e.ok && in_subtree)
                                             ? (e.key >> shift) & (unsigned int)(n_bins - 1)
                                             : TQ_TOPK_NO_BIN;
                if (EntryAt::kCollapses) {
                    const unsigned int peers = __match_any_sync(0xFFFFFFFFu, bin);
                    if (bin != TQ_TOPK_NO_BIN && (threadIdx.x & 31) == (__ffs((int)peers) - 1)) {
                        atomicAdd(&hist[bin], (unsigned int)__popc(peers));
                    }
                } else if (bin != TQ_TOPK_NO_BIN) {
                    atomicAdd(&hist[bin], 1u);
                }
            }
        }
        __syncthreads();

        find_digit(hist, n_bins, need, level == 0, sh);
        need = sh.need;
        if (level == 0) {
            th.n_sel = need;
        }
        if (need == 0) {
            break;
        }
        const int digit = sh.digit;
        const int above = sh.above;
        const int at = sh.at;
        // Everything has read the shared answer before the next level's
        // histogram clear or find_digit can overwrite it.
        __syncthreads();

        cnt_gt += above;
        need -= above;
        prefix |= ((unsigned int)digit) << shift;
        above_shift = shift;
        th.prefix = prefix;
        th.shift = shift;
        th.need = need;
        th.cnt_gt = cnt_gt;
        if (need == at) {
            break;
        }
    }
    return th;
}

// Exclusive prefix, in place, of the sweep's packed (sub-tile, warp) counts,
// by one warp; every thread must reach it.
__device__ __forceinline__ void sweep_scan(Shared& sh)
{
    static_assert(TQ_TOPK_RUN * TQ_TOPK_WARPS <= 64, "one warp scans two slots per lane");
    __syncthreads();
    if (threadIdx.x < 32) {
        const int lane = threadIdx.x;
        const int slots = TQ_TOPK_RUN * TQ_TOPK_WARPS;
        const int v0 = 2 * lane < slots ? sh.sweep_cnt[2 * lane] : 0;
        const int v1 = 2 * lane + 1 < slots ? sh.sweep_cnt[2 * lane + 1] : 0;
        int x = v0 + v1;
#pragma unroll
        for (int o = 1; o < 32; o <<= 1) {
            const int y = __shfl_up_sync(0xFFFFFFFFu, x, o);
            x += lane >= o ? y : 0;
        }
        const int excl = x - v0 - v1;
        if (2 * lane < slots) {
            sh.sweep_cnt[2 * lane] = excl;
        }
        if (2 * lane + 1 < slots) {
            sh.sweep_cnt[2 * lane + 1] = excl + v0;
        }
        if (lane == 31) {
            sh.sweep_sum = x;
        }
    }
    __syncthreads();
}

// Emit the selection in ascending index order: `emit(rank, i, key)` once per
// selected entry, ranks 0..n_sel-1. Returns n_sel. Every entry of a sweep is
// read before any of its emits runs, and an entry's rank never exceeds its
// index, so an emit may overwrite the row at its rank.
//
// An entry above the threshold is always taken and one at it while fewer
// than `need` came before it, so with gt and eq the counts of each before
// an entry, its rank is gt + min(eq, need): one scan of both counts a sweep.
// `carry_gt` / `carry_eq`: the selected entries before entry 0 that sort above
// the threshold's prefix / on it, when the entries are one span of a longer row.
template <class EntryAt, class Emit>
__device__ int emit_index_order(EntryAt entry_at, int n, const Threshold& th, Shared& sh,
                                Emit emit, int carry_gt = 0, int carry_eq = 0)
{
    if (th.n_sel == 0) {
        return 0;
    }
    const int lane = threadIdx.x & 31;
    const int warp = threadIdx.x >> 5;
    const unsigned int below = (1u << lane) - 1u;
    const unsigned int ph = th.prefix >> th.shift;
    for (int sweep = 0; sweep < n && (carry_gt < th.cnt_gt || carry_eq < th.need);
         sweep += TQ_TOPK_SWEEP) {
        typename EntryAt::Raw raw[TQ_TOPK_RUN];
#pragma unroll
        for (int r = 0; r < TQ_TOPK_RUN; ++r) {
            const int i = sweep + r * TQ_TOPK_THREADS + (int)threadIdx.x;
            if (i < n) {
                raw[r] = entry_at.fetch(i);
            }
        }
        // Only the keys and one bit per entry live across the scan: the masks
        // are balloted again after it, which keeps the fused kernel's tail
        // inside its register budget.
        unsigned int key[TQ_TOPK_RUN];
        unsigned int ok = 0u;
#pragma unroll
        for (int r = 0; r < TQ_TOPK_RUN; ++r) {
            const int i = sweep + r * TQ_TOPK_THREADS + (int)threadIdx.x;
            key[r] = 0u;
            if (i < n) {
                const Entry e = entry_at.decode(raw[r], i);
                key[r] = e.key;
                ok |= e.ok ? (1u << r) : 0u;
            }
            const bool okr = (ok >> r) & 1u;
            const unsigned int hi = key[r] >> th.shift;
            const unsigned int gt = __ballot_sync(0xFFFFFFFFu, okr && hi > ph);
            const unsigned int eq = __ballot_sync(0xFFFFFFFFu, okr && hi == ph);
            if (lane == 0) {
                sh.sweep_cnt[r * TQ_TOPK_WARPS + warp] = (__popc(gt) << 16) | __popc(eq);
            }
        }
        sweep_scan(sh);
#pragma unroll
        for (int r = 0; r < TQ_TOPK_RUN; ++r) {
            const bool okr = (ok >> r) & 1u;
            const unsigned int hi = key[r] >> th.shift;
            const bool is_gt = okr && hi > ph;
            const bool is_eq = okr && hi == ph;
            const unsigned int gt_mask = __ballot_sync(0xFFFFFFFFu, is_gt);
            const unsigned int eq_mask = __ballot_sync(0xFFFFFFFFu, is_eq);
            if (is_gt || is_eq) {
                const int pre = sh.sweep_cnt[r * TQ_TOPK_WARPS + warp];
                const int gt = carry_gt + (pre >> 16) + __popc(gt_mask & below);
                const int eq = carry_eq + (pre & 0xFFFF) + __popc(eq_mask & below);
                if (is_gt || eq < th.need) {
                    emit(gt + (eq < th.need ? eq : th.need),
                         sweep + r * TQ_TOPK_THREADS + (int)threadIdx.x, key[r]);
                }
            }
        }
        const int sum = sh.sweep_sum;
        carry_gt += sum >> 16;
        carry_eq += sum & 0xFFFF;
    }
    return th.n_sel;
}

}  // namespace tq_select
