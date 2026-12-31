// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The launches of one int8 prefill call: grids, blocks, shared memory and
// argument values from the build's constants, the call's addresses and its host
// lengths. The torch pipeline (_turbo_attn_int8_host.h) submits them as they
// come; the native planner records them. Plain C++ over addresses, so there is
// one description of a launch and both take it.
//
// `Out` receives them:
//   launch(role, grid, block, smem, args...)   in order
//   clear(role, grid, block, smem, args...)    the same, never overlapping the
//                                              launch before or after it
//   take<T>(count, what)                       card memory that lives until the
//                                              call's last launch has run
//   Grid                                       its extent type, {x, y, z}
#pragma once

#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <stdexcept>
#include <string>

#include "_turbo_attn_int8_meta.h"

namespace ni8_emit {

inline void need(bool ok, const char* what)
{
    if (!ok) throw std::runtime_error(std::string("int8 prefill: ") + what);
}

// The kernel a role launches.
inline const char* role_kernel(int role)
{
    switch (role) {
    case kNi8QuantizeQ: return "ni8_quantize_q_kernel";
    case kNi8Vmax: return "ni8_vmax_kernel";
    case kNi8Predecode: return "ni8_predecode_kernel";
    case kNi8Prefill: return "ni8_prefill_kernel";
    case kNi8PrefillPair: return "ni8_prefill_pair_kernel";
    case kNi8SparseTiles: return "ni8_sparse_tiles_kernel";
    case kNi8SparseMark: return "ni8_sparse_mark_kernel";
    case kNi8SparseScan: return "ni8_sparse_scan_kernel";
    }
    return "";
}

// Which launches of a call run.
enum Phase : int64_t { kQuantiseQ = 1, kDecodeKeys = 2, kMainloop = 4, kAll = 7 };

struct Call {
    // Everything the mainloop takes by value that no length decides: the
    // cache's layout, tables, scales, modifiers, ring, and the addresses of
    // Q, its quantised scratch, the outputs and the partials.
    Ni8HostParams fixed;
    int64_t total_q, num_seqs;
    int64_t table_pages;   // the block table's width
    int64_t cache_pages;   // the cache's page count
    int64_t max_keys;      // the longest sequence's keys; 0: the table's bound
    int64_t fresh_rows;    // rows of the chunk handed in beside the cache
    int64_t fresh_s8;      // the pre-decode launch quantises them
    int64_t splits;        // partials reserved
    int64_t pool_splits;   // CTAs per slot of a pooled launch; 0: not pooled
    int64_t kv_lo, kv_hi, carry;
    int64_t phases;
    int64_t mb_part;       // a grid part: +F the F longest m-blocks, -F the rest
    int64_t sms, resident; // SMs of the card, mainloop CTAs one of them holds
    uint8_t* key_scratch;  // of a pre-decoding build
    int64_t key_scratch_bytes;
    const int* sparse_ids; // (total_q, k) selected blocks, or null
    int64_t sparse_k, sparse_stride, sparse_block;
};

// Keys the pre-decode scratch holds per sequence, its rows and its bytes.
struct KeyRows {
    int64_t keys, vpad, rows, bytes;
};

inline KeyRows key_rows(const Ni8Meta& m, const Call& c)
{
    const bool pd_fresh = !m.fresh && m.predec && c.fresh_rows > 0 && c.fresh_s8;
    // Rows for every key a sequence can hold, from host bounds only. The chunk
    // a pre-decode launch quantises follows the cached prefix and need not be
    // addressable by the block table, so its rows widen the bound.
    int64_t keys = c.table_pages * c.fixed.page_size;
    if (pd_fresh) keys += c.fresh_rows;
    if (m.fresh) keys = c.max_keys;
    if (c.max_keys > 0) keys = std::min(keys, c.max_keys);
    keys -= c.kv_lo;
    if (c.kv_hi > 0) keys = std::min(keys, c.kv_hi - c.kv_lo);
    keys = std::max<int64_t>(keys, 1);
    if (m.sparse && m.predec) {
        const int64_t bs = std::max<int64_t>(c.sparse_block, 1);
        keys = (std::max<int64_t>(c.max_keys, 1) + bs - 1) / bs * bs;
    }
    // The codec pre-decoded build lays V out in 32-key slabs per head, so its
    // regions hold whole 64-key tiles.
    const bool vt = m.predec && !m.fresh && !m.sparse;
    const int64_t vpad = vt ? (keys + 63) / 64 * 64 : 0;
    const int64_t heads = c.fixed.num_kv_heads;
    const int64_t rows = m.fresh ? c.fresh_rows * heads : c.num_seqs * (vt ? vpad : keys) * heads;
    // Per row: s8 K and V, their two scales; a fresh or score-folded build's V
    // scale also has its reciprocal.
    const bool has_iv = m.fresh || m.vfold;
    return {keys, vpad, rows, rows * (2 * m.d + (has_iv ? 12 : 8))};
}

// M-blocks of the mainloop's grid. `q0` is the run's first row in the batch: a
// flat index over a slice of the offsets starts at q0's own slot, and where q0
// is inside a tile the last sequence's blocks may end one slot later than the
// run's rows alone say.
inline int64_t grid_slots(const Ni8Meta& m, int64_t total_q, int64_t num_seqs, int64_t gqa,
                          int64_t q0)
{
    const int64_t blocks = (total_q * gqa + m.tm - 1) / m.tm;
    if (m.seqgrid) return blocks;
    return blocks + num_seqs - 1 + (q0 * gqa % m.tm != 0 ? 1 : 0);
}

// Zeroes `n` 32-bit words with the Q quantiser over no rows.
template <class Out>
inline void clear_words(Out& out, void* words, int64_t n)
{
    using Grid = typename Out::Grid;
    need(n <= INT32_MAX, "a cleared buffer is too long");
    Ni8HostParams ring{};
    Ni8HostInit init{};
    init.vmax = (float*)words;
    init.n_vmax = (int)n;
    const unsigned blocks = (unsigned)std::max<int64_t>(1, std::min<int64_t>((n + 255) / 256, 1024));
    out.clear(kNi8QuantizeQ, Grid{blocks, 1, 1}, Grid{256, 1, 1}, (size_t)0, (const void*)nullptr,
              (int8_t*)nullptr, (float*)nullptr, (int)0, (float)0, ring, init);
}

// `q0` is the call's first row in the step its offsets number: 0 where the
// offsets start at 0. Buffers indexed by row are given at row 0's address.
template <class Out>
inline void emit(const Ni8Meta& m, const Call& c, Out& out, int64_t q0 = 0)
{
    using Grid = typename Out::Grid;
    const Ni8HostParams& f = c.fixed;
    const int D = m.d, TN = m.tn, TM = m.tm, TNF = m.tnf, B = (int)c.num_seqs, G = f.gqa;
    const int total_q = (int)c.total_q, rows = total_q * f.num_q_heads;
    const unsigned heads = (unsigned)f.num_kv_heads;
    const int64_t head0 = q0 * f.num_q_heads;
    if (rows == 0) return;
    const bool fresh_build = m.fresh != 0, has_fresh = c.fresh_rows > 0;
    const bool pd_fresh = !fresh_build && m.predec && has_fresh && c.fresh_s8;
    const bool windowed = f.wsl >= 0 || f.wsr >= 0;
    need(G >= 1 && G <= TM, "heads per KV head out of the tile's range");
    need(c.splits >= 1, "a launch has at least one split");
    need(c.kv_lo >= 0 && c.kv_lo % TN == 0
             && (c.kv_hi <= 0 || (c.kv_hi % TN == 0 && c.kv_hi > c.kv_lo)),
         "a walk's piece is whole key tiles");
    need(c.carry == 0 || c.splits == 1, "a carried walk is unsplit");

    const KeyRows pd = key_rows(m, c);
    if (m.predec)
        need(c.key_scratch && c.key_scratch_bytes >= pd.bytes && (uintptr_t)c.key_scratch % 16 == 0,
             "the pre-decoded build's scratch is missing, short or unaligned");

    // Pooled splits (ni8_pool_build): `splits` is the partials reserved and
    // pool_splits the CTAs per slot; the vmax pre-pass writes the pool's map in
    // a block of its own, hidden behind its walk. A launch the pool does not
    // describe takes pool_splits per sequence inside the same partials: the
    // ones it leaves unwritten keep their -inf marker.
    const bool vmax_runs = m.need_vmax && !m.predec;
    Ni8HostInit pool{};
    if (c.pool_splits > 0) {
        need(c.splits > 1 && c.pool_splits <= c.splits, "a pool needs partials for its splits");
        const bool poolable = !m.seqgrid && !m.pair && c.mb_part == 0 && !has_fresh && !windowed
                              && c.kv_lo == 0 && c.kv_hi <= 0 && !c.carry && m.need_qscratch
                              && (c.phases & kQuantiseQ) && !fresh_build && vmax_runs;
        if (poolable) {
            int64_t s = c.pool_splits;
            if (c.max_keys > 0)
                s = std::max<int64_t>(1, std::min<int64_t>(s, (c.max_keys + TN - 1) / TN));
            const int64_t slots = grid_slots(m, total_q, B, G, q0);
            pool.pool = (int)s;
            pool.pool_items = (int)(slots * s);
            pool.pool_map = out.template take<int>(slots * s * 4, "pool map");
            pool.pool_wave = std::max(1, (int)(c.sms * std::max<int64_t>(1, c.resident)) / f.num_kv_heads);
            pool.num_splits = (int)c.splits;
            pool.cu_q = f.cu_q;
            pool.cu_k = f.cu_k;
            pool.num_seqs = B;
            pool.gqa = G;
            pool.causal = f.causal;
        }
    }

    Ni8HostParams ring{};
    if (m.ring) {
        ring.ring_q = f.ring_q;
        ring.ring_s = f.ring_s;
        ring.ring_tag = f.ring_tag;
        ring.ring_w = f.ring_w;
        ring.ring_entries = f.ring_entries;
        ring.ring_idx = f.ring_idx;
        ring.v_unit = f.v_unit;
        ring.block_table = f.block_table;
        ring.cu_k = f.cu_k;
        ring.page_size = f.page_size;
        ring.bt_row_stride = f.bt_row_stride;
        ring.num_seqs = B;
    }
    if (m.need_qscratch && (c.phases & kQuantiseQ) && !fresh_build) {
        // It also initialises what the call's later launches accumulate into.
        Ni8HostInit init{};
        if (m.need_vmax) {
            init.vmax = const_cast<float*>(f.vmax);
            init.n_vmax = B * f.num_kv_heads;
        }
        if (c.splits > 1 || c.carry) {
            init.lse = f.lse_accum + head0;
            init.n_lse = (long long)c.splits * rows;
        }
        constexpr int kThreads = 256;
        const int ring_blocks =
            m.ring_idx && !m.vmax_ring_idx ? (B * f.ring_w + kThreads - 1) / kThreads : 0;
        const int blocks = (rows + kThreads / 32 - 1) / (kThreads / 32) + ring_blocks;
        out.launch(kNi8QuantizeQ, Grid{(unsigned)blocks, 1, 1}, Grid{kThreads, 1, 1}, (size_t)0,
                   (const void*)((const char*)f.q_bf16 + head0 * D * 2),
                   const_cast<int8_t*>(f.q_i8) + head0 * D, const_cast<float*>(f.q_scale) + head0,
                   rows,
                   f.scale_log2e, ring, init);
    }

    // Block-sparse: the blocks any row selected, per sequence. They bound the
    // vmax walk of the in-loop build and pack the pre-decoded build's rows.
    const int sp_bs = (int)c.sparse_block;
    const int64_t sp_nb =
        m.sparse ? (std::max<int64_t>(c.max_keys, 1) + sp_bs - 1) / std::max(sp_bs, 1) : 0;
    const int sp_nbw = (int)((sp_nb + 31) / 32);
    uint32_t* sp_ubits = nullptr;
    if (m.sparse) {
        need(c.sparse_ids && sp_bs >= 1 && c.max_keys > 0,
             "the block-sparse walk needs its ids, block size and key bound");
        need(!has_fresh && !windowed && !f.ancestor && !c.carry && c.kv_lo == 0 && c.kv_hi <= 0
                 && c.mb_part == 0 && c.pool_splits == 0,
             "the block-sparse walk reads every key from the cache in one launch");
        if (c.phases & (kDecodeKeys | kMainloop)) {
            sp_ubits = out.template take<uint32_t>((int64_t)B * sp_nbw, "selected blocks");
            clear_words(out, sp_ubits, (int64_t)B * sp_nbw);
            out.launch(kNi8SparseMark, Grid{(unsigned)std::max(1, (total_q + 7) / 8), 1, 1},
                       Grid{256, 1, 1}, (size_t)sp_nbw * 4, c.sparse_ids, (int)c.sparse_k,
                       (long long)c.sparse_stride, f.cu_q, f.cu_k, B, sp_bs, sp_nbw, sp_ubits);
        }
    }
    if (vmax_runs) {
        // Slices sized to the host's key bound: enough chains in flight to hide
        // the page -> norm latency.
        const int64_t bound = c.table_pages * f.page_size;
        const unsigned z =
            (unsigned)std::min<int64_t>(128, std::max<int64_t>(1, (bound + 1023) / 1024));
        out.launch(kNi8Vmax, Grid{(unsigned)B + (pool.pool_map ? 1u : 0u), heads, z},
                   Grid{256, 1, 1}, (size_t)0, f.kv, f.block_table, f.cu_k, f.cu_q,
                   has_fresh ? f.cached_len : (const int*)nullptr, has_fresh ? 1 : 0,
                   f.num_kv_heads, f.page_size, f.bt_row_stride, f.page_stride, f.v_norm_off,
                   f.code_stride, f.norm_pull, const_cast<float*>(f.vmax), ring, f.wsl, pool,
                   (const uint32_t*)sp_ubits, sp_nbw, std::max(sp_bs, 1));
    }

    Ni8HostParams p = f;
    p.has_fresh = has_fresh && !fresh_build ? 1 : 0;
    p.num_splits = (int)c.splits;
    p.kv_lo = (int)c.kv_lo;
    p.kv_hi = (int)std::max<int64_t>(c.kv_hi, 0);
    p.carry = (int)c.carry;
    p.q_rows_total = rows;
    p.num_seqs = B;
    if (m.predec) {
        const uint8_t* s = c.key_scratch;
        p.pd_k = (const int8_t*)s;
        p.pd_v = (const int8_t*)(s + pd.rows * D);
        p.pd_kn = (const float*)(s + 2 * pd.rows * D);
        p.pd_vn = (const float*)(s + 2 * pd.rows * D + 4 * pd.rows);
        if (fresh_build || m.vfold) p.pd_iv = (const float*)(s + 2 * pd.rows * D + 8 * pd.rows);
        // The product of a relative bias rides behind the keys when it fits.
        const int64_t at = (pd.bytes + 15) / 16 * 16, table = (int64_t)f.rel_e * 32;
        if (m.relbias == 3 && f.rel_e > 0 && c.key_scratch_bytes >= at + table)
            p.rel_pt = (const uint32_t*)(s + at);
    }
    p.pd_keys = (int)pd.keys;
    p.pd_vpad = (int)pd.vpad;
    // The pre-decode launch reads the chunk (it keeps has_fresh); the mainloop
    // then walks every key as a codec tile.
    p.pd_fresh = pd_fresh ? 1 : 0;

    auto decode_keys = [&] {
        int64_t z = std::min<int64_t>(128, std::max<int64_t>(1, (pd.keys + 255) / 256));
        unsigned qx = 0;
        if (fresh_build) {
            // It reads bf16 rows at full bandwidth only with the SMs filled, so
            // its slices come from the grid: about one wave of 8 blocks per SM,
            // never fewer keys per slice than one block pass.
            const int64_t per_block = 256 / (D / 32), plane = (int64_t)B * heads;
            const int64_t want = (8 * c.sms + plane - 1) / plane;
            z = std::min<int64_t>({std::max<int64_t>(want, 1),
                                   (pd.keys + per_block - 1) / per_block, 128});
            p.pd_z = (int)z;
            // Its Q rows ride in the same launch: x past the sequences, 8 rows
            // per block over the (KV head, z) plane.
            if (c.phases & kQuantiseQ) {
                const int64_t q_plane = (int64_t)heads * z * 8;
                qx = (unsigned)((rows + q_plane - 1) / q_plane);
            }
        }
        out.launch(kNi8Predecode, Grid{(unsigned)B + qx, heads, (unsigned)z}, Grid{256, 1, 1},
                   (size_t)0, p);
    };
    if (m.predec && (c.phases & kDecodeKeys) && !m.sparse) decode_keys();
    if (pd_fresh) p.has_fresh = 0;
    need(!(m.codec_only && p.has_fresh), "a codec-only build cannot attend a bf16 chunk");

    int64_t slots = grid_slots(m, total_q, B, G, q0);
    // A split whose slice starts past the longest key walk is empty: the grid
    // covers only the splits the host's key bound can reach.
    int64_t splits = c.splits;
    if (splits > 1 && c.max_keys > 0) {
        const int64_t span = (c.kv_hi > 0 ? std::min(c.kv_hi, c.max_keys) : c.max_keys) - c.kv_lo;
        int64_t tiles = (std::max<int64_t>(span, 1) + TN - 1) / TN;
        if (p.has_fresh && !pd_fresh && c.kv_hi <= 0)
            tiles += (std::min<int64_t>(total_q, c.max_keys) + TNF - 1) / TNF + 1;
        splits = std::max<int64_t>(1, std::min(splits, tiles));
    }
    // One part of a grid of two launches. M-blocks are handed out longest
    // first; the coordinates are the whole grid's, so a row's arithmetic is the
    // one-launch build's.
    int64_t launched = slots;
    if (c.mb_part != 0) {
        const int64_t part = std::abs(c.mb_part);
        need(B == 1 && !m.persist && !m.pair && part < slots,
             "a grid part is some of one sequence's m-blocks");
        if (c.mb_part < 0) slots -= part;
        launched = c.mb_part > 0 ? part : slots;
    }
    p.num_m_blocks = (int)slots;
    if (c.pool_splits > 0) {
        if (!pool.pool_map) p.num_splits = (int)c.pool_splits;
        splits = std::min(splits, c.pool_splits);
        need(!pool.pool_map || splits == pool.pool, "the pool's map and the grid disagree");
        p.pool = pool.pool_map ? pool.pool : 0;
        p.pool_map = pool.pool_map;
    }
    p.splits_launch = (int)splits;
    p.n_items = (int)(launched * splits * f.num_kv_heads * (m.seqgrid ? B : 1));
    Grid grid{(unsigned)(launched * splits), heads, m.seqgrid ? (unsigned)B : 1u};
    if (m.persist && !m.pair) grid = Grid{(unsigned)std::min<int64_t>(p.n_items, c.sms), 1, 1};

    if (m.sparse) {
        // Per m-block, the union of its rows' selections, built ahead of the
        // mainloop. A slot's list holds at most its rows' ids and at most the
        // longest sequence's blocks.
        const int64_t k = c.sparse_k, n = (int64_t)total_q * G / TM + B + 1;
        const int64_t row_max = (TM - 1) / G + 2;
        const int mw = (int)((row_max + 31) / 32);
        const int64_t held =
            std::max<int64_t>(1, std::min(std::min<int64_t>(row_max, total_q) * k, sp_nb));
        // Even, so each slot's visibility words start 8-byte aligned.
        const int64_t cap = (held + 1) / 2 * 2;
        const int tfw = (int)((cap * sp_bs / TN + 31) / 32 + 1);
        int* cnt = out.template take<int>(n, "sparse counts");
        int* idx = out.template take<int>(n * cap, "sparse blocks");
        uint32_t* mask = out.template take<uint32_t>(n * cap * mw, "sparse row masks");
        uint32_t* kmask = out.template take<uint32_t>(n * cap * sp_bs * mw, "sparse key masks");
        uint32_t* tfull = out.template take<uint32_t>(n * tfw, "sparse full tiles");
        const int* uoff = nullptr;
        int* cidx = nullptr;
        if (m.predec) {
            // Every selected block is decoded once, packed ascending per
            // sequence, before the lists that index the packed rows are built.
            need((c.phases & 6) == 6, "a pre-decoded block-sparse call decodes and walks at once");
            int* off = out.template take<int>((int64_t)B * sp_nbw, "sparse offsets");
            int* page = out.template take<int>((int64_t)B * sp_nb, "sparse pages");
            int* count = out.template take<int>(B, "sparse packed counts");
            cidx = out.template take<int>(n * cap, "sparse packed blocks");
            out.launch(kNi8SparseScan, Grid{(unsigned)B, 1, 1}, Grid{256, 1, 1}, (size_t)0,
                       (const uint32_t*)sp_ubits, f.cu_k, sp_bs, sp_nbw, (int)sp_nb, off, page,
                       count);
            uoff = off;
            p.sp_upage = page;
            p.sp_ucnt = count;
            p.sp_ucap = (int)sp_nb;
            p.sp_bs = sp_bs;
            decode_keys();
            p.sp_cidx = cidx;
        }
        const int ps = f.page_size;
        const bool direct = !m.predec && ps > 0 && (ps & (ps - 1)) == 0 && ps % sp_bs == 0
                            && c.cache_pages * ps < (1LL << 30);
        if (c.phases & kMainloop)
            out.launch(kNi8SparseTiles, Grid{(unsigned)n, 1, 1}, Grid{256, 1, 1},
                       (size_t)2 * ((sp_nb + 31) / 32) * 4, c.sparse_ids, (int)k,
                       (long long)c.sparse_stride, f.cu_q, f.cu_k, B, G, sp_bs, (int)cap, mw, cnt,
                       idx, mask, m.predec ? (const uint32_t*)sp_ubits : (const uint32_t*)nullptr,
                       uoff, sp_nbw, cidx, f.causal, kmask, tfull, tfw, f.block_table,
                       f.bt_row_stride, ps, direct ? 1 : 0);
        p.sp_cnt = cnt;
        p.sp_idx = idx;
        p.sp_kmask = kmask;
        p.sp_tfull = tfull;
        p.sp_tfw = tfw;
        p.sp_cap = (int)cap;
        p.sp_bs = sp_bs;
        p.sp_mw = mw;
        p.sp_direct = direct ? 1 : 0;
    }
    if (m.pair || (c.phases & kMainloop))
        out.launch(m.pair ? kNi8PrefillPair : kNi8Prefill, grid, Grid{(unsigned)m.nthreads, 1, 1},
                   (size_t)m.smem_bytes, p);
}

}  // namespace ni8_emit
