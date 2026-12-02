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

// Bin value no digit can take, marking a lane that contributes no count.
#define TQ_TOPK_NO_BIN 0xFFFFFFFFu

namespace tq_select {

// Order-preserving unsigned image of a float under the ordering the reference
// `Tensor.topk` imposes: NaN of either sign above every number, and -0.0 equal
// to +0.0 so the two tie instead of ordering by sign bit.
__device__ __forceinline__ unsigned int key_of(float v)
{
    if (v != v) {
        return 0xFFFFFFFFu;
    }
    unsigned int b = __float_as_uint(v);
    if (b == 0x80000000u) {
        b = 0u;
    }
    return b ^ ((b & 0x80000000u) ? 0xFFFFFFFFu : 0x80000000u);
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
    int warp_sums[TQ_TOPK_WARPS];
    int digit;
    int above;
    int at;
    int need;
    int carry_out;
    int carry_eq;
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
    __syncthreads();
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

// The descent over the first `n` entries of a row. `entry_at(i)` answers an
// entry's key and whether it competes; `k` caps the selection, which is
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

        for (int tile = 0; tile < n; tile += TQ_TOPK_THREADS) {
            const int i = tile + threadIdx.x;
            unsigned int bin = TQ_TOPK_NO_BIN;
            if (i < n) {
                const Entry e = entry_at(i);
                const bool in_subtree =
                    (above_shift >= 32) || ((e.key >> above_shift) == (prefix >> above_shift));
                if (e.ok && in_subtree) {
                    bin = (e.key >> shift) & (unsigned int)(n_bins - 1);
                }
            }
            // Warp-aggregate before the shared atomic: a row whose entries
            // collapse into one bin (an all-invalid tail, an all-equal row)
            // would otherwise serialise one atomic per entry on one address.
            const unsigned int peers = __match_any_sync(0xFFFFFFFFu, bin);
            if (bin != TQ_TOPK_NO_BIN && (threadIdx.x & 31) == (__ffs((int)peers) - 1)) {
                atomicAdd(&hist[bin], (unsigned int)__popc(peers));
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

// Emit the selection in ascending index order: `emit(rank, i)` once per
// selected entry, ranks 0..n_sel-1. Returns n_sel.
template <class EntryAt, class Emit>
__device__ int emit_index_order(EntryAt entry_at, int n, const Threshold& th, Shared& sh,
                                Emit emit)
{
    if (th.n_sel == 0) {
        return 0;
    }
    if (threadIdx.x == 0) {
        sh.carry_out = 0;
        sh.carry_eq = 0;
    }
    __syncthreads();
    for (int tile = 0; tile < n; tile += TQ_TOPK_THREADS) {
        const int i = tile + threadIdx.x;
        int is_gt = 0;
        int is_eq = 0;
        if (i < n) {
            const Entry e = entry_at(i);
            if (e.ok) {
                const unsigned int hi = e.key >> th.shift;
                const unsigned int ph = th.prefix >> th.shift;
                is_gt = (hi > ph) ? 1 : 0;
                is_eq = (hi == ph) ? 1 : 0;
            }
        }
        const int carry_eq = sh.carry_eq;
        const int carry_out = sh.carry_out;
        const Scan se = scan_pred(is_eq, sh.warp_counts);
        const int take = is_gt || (is_eq && carry_eq + se.excl < th.need);
        const Scan st = scan_pred(take, sh.warp_counts);
        if (take) {
            emit(carry_out + st.excl, i);
        }
        if (threadIdx.x == 0) {
            sh.carry_eq = carry_eq + se.total;
            sh.carry_out = carry_out + st.total;
        }
        __syncthreads();
        if (sh.carry_out >= th.n_sel) {
            break;
        }
    }
    return th.n_sel;
}

}  // namespace tq_select
