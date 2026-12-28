// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City
//
// Pure C++ planner for libtkv.so:
//   1. KV cache byte layout (ported 1:1 from tkv/core.py + tkv/kernels/cuda_compress_store.py)
//   2. Dense/ring single-token decode & MTP verify planner
//      (ported 1:1 from tkv/runtime/autotune.py, _autotune_dispatch.py, _tile_width.py, decode_plan.py)
//   3. Recent s8 ring planner (ported 1:1 from tkv/runtime/recent_ring.py)
//   4. Int8 prefill choice planner (wraps existing pure-C++ tkv/kernels/cuda/prefill/_prefill_choice.h)
//
// Zero Python, zero PyTorch, zero CUDA dependencies.

#include "tkv.h"
#include "tkv_devmod.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "cuda/prefill/_prefill_choice.h"

namespace {

constexpr int32_t kSlotLayoutVersion = 4;
constexpr int32_t kNormBytes = 2;
constexpr int32_t kRowAlign = 16;
constexpr int32_t kSectorBytes = 32;

inline int32_t align_up(int32_t x, int32_t a) { return ((x + a - 1) / a) * a; }
inline int32_t ceil_div32(int32_t a, int32_t b) { return (a + b - 1) / b; }

inline int32_t next_pow2(int32_t n)
{
    if (n <= 0) return 1;
    int32_t p = 1;
    while (p < n) p <<= 1;
    return p;
}

inline int32_t padded_dim(int32_t head_dim)
{
    if (head_dim == 80) return 80;  // EXACT_HEAD_DIMS = (80,)
    return next_pow2(head_dim);
}

inline int32_t lane_dim(int32_t head_dim) { return next_pow2(padded_dim(head_dim)); }

inline bool is_exact_head(int32_t head_dim) { return padded_dim(head_dim) != lane_dim(head_dim); }

inline int32_t packed_dim(int32_t bit_width, int32_t head_dim)
{
    const int32_t pd = padded_dim(head_dim);
    if (pd != lane_dim(head_dim)) {
        return ceil_div32(pd * bit_width, 32) * 4;
    }
    if (bit_width == 2) return pd / 4;
    if (bit_width == 3) return (pd * 3 + 7) / 8;
    if (bit_width == 4) return pd / 2;
    return (pd * bit_width + 7) / 8;
}

inline int32_t sectors_touched(const std::pair<int32_t, int32_t> spans[4])
{
    std::set<int32_t> sectors;
    for (int i = 0; i < 4; ++i) {
        int32_t off = spans[i].first;
        int32_t n = spans[i].second;
        if (n <= 0) continue;
        int32_t s0 = off / kSectorBytes;
        int32_t s1 = (off + n - 1) / kSectorBytes;
        for (int32_t s = s0; s <= s1; ++s) sectors.insert(s);
    }
    return (int32_t)sectors.size();
}

// ── Decode planner constants (matching tkv/runtime/autotune.py & _autotune_*.py) ──

constexpr int32_t kSeqLenBuckets[] = {1024, 4096, 8192, 16384, 65536, 262144};
constexpr int32_t kNumSeqLenBuckets = (int32_t)(sizeof(kSeqLenBuckets) / sizeof(kSeqLenBuckets[0]));

constexpr int32_t kTargetWavesDefault = 4;
constexpr int32_t kMtpSplitsMax = 128;
constexpr int32_t kSplitsMax = 256;
constexpr int32_t kDefaultTileTokens = 4;
constexpr int32_t kStaticMmaCtasPerSm = 2;
constexpr int32_t kStaticMmaTileTokens = 16;
constexpr int32_t kStaticMmaHighKTileTokens = 8;
constexpr int32_t kDecodeHpwMma = 8;
constexpr int32_t kInvariantPickBatchDefault = 8;
constexpr int32_t kKvTileTokensDefault = 128;
constexpr int32_t kReferenceSeqLenDefault = 2048;

constexpr int32_t kLengthAwareLadder[] = {2, 4, 8, 16, 32, 64, 128, 256};
constexpr int32_t kLengthAwareLadderLen =
    (int32_t)(sizeof(kLengthAwareLadder) / sizeof(kLengthAwareLadder[0]));
constexpr int32_t kLengthAwareTargetTokensPerCta = 256;
constexpr int32_t kLengthAwareReduceCeilingNum = 512;

constexpr int32_t kSharedTileTokens[] = {4, 8, 16};

inline bool is_shared_tile_tokens(int32_t tt)
{
    for (int32_t v : kSharedTileTokens) {
        if (v == tt) return true;
    }
    return false;
}

inline int32_t seq_len_bucket(int32_t seq_len)
{
    if (seq_len <= 0) return kSeqLenBuckets[0];
    for (int32_t b : kSeqLenBuckets) {
        if (seq_len <= b) return b;
    }
    return kSeqLenBuckets[kNumSeqLenBuckets - 1];
}

inline int32_t representative_capture_seq_len(int32_t max_context_len)
{
    if (max_context_len <= 0) return 0;
    if (max_context_len <= kSeqLenBuckets[0]) return kSeqLenBuckets[0];
    if (max_context_len >= kSeqLenBuckets[kNumSeqLenBuckets - 1])
        return kSeqLenBuckets[kNumSeqLenBuckets - 1];
    const double lc = std::log((double)max_context_len);
    int32_t best = kSeqLenBuckets[0];
    double best_dist = std::abs(std::log((double)best) - lc);
    for (int i = 1; i < kNumSeqLenBuckets; ++i) {
        double d = std::abs(std::log((double)kSeqLenBuckets[i]) - lc);
        if (d < best_dist) {
            best_dist = d;
            best = kSeqLenBuckets[i];
        }
    }
    return best;
}

inline int32_t decode_pick_batch(int32_t batch, int32_t batch_invariant, int32_t pick_batch)
{
    if (!batch_invariant) return std::max<int32_t>(1, batch);
    return pick_batch > 0 ? pick_batch : kInvariantPickBatchDefault;
}

inline int32_t static_mma_tile_tokens(int32_t k_bw, int32_t v_bw)
{
    if (k_bw >= 8 || (k_bw == 4 && v_bw >= 8)) return kStaticMmaHighKTileTokens;
    return kStaticMmaTileTokens;
}

struct Pick {
    int32_t variant;
    int32_t num_splits;
    int32_t tile_tokens;
    int32_t min_blocks;
    int32_t hpw;
};

inline Pick static_mma_pick(int32_t grid_blocks, int32_t num_sms, int32_t max_seq_len,
                            int32_t k_bw, int32_t v_bw)
{
    const int32_t tt = static_mma_tile_tokens(k_bw, v_bw);
    const int32_t slots = kStaticMmaCtasPerSm * std::max<int32_t>(1, num_sms);
    const int32_t gb = std::max<int32_t>(1, grid_blocks);
    int32_t splits = std::max<int32_t>(1, slots / gb);
    if (max_seq_len > 0) {
        const int32_t step = 4 * tt;
        const int32_t max_useful = std::max<int32_t>(1, (max_seq_len + step - 1) / step);
        splits = std::min(splits, max_useful);
    }
    return Pick{TKV_DECODE_VARIANT_SPLITK, std::min(splits, kSplitsMax), tt, -1, kDecodeHpwMma};
}

inline Pick static_splits_heuristic(const tkv_decode_plan_req_t& req, int32_t grid_blocks)
{
    if (grid_blocks <= 0) {
        return Pick{TKV_DECODE_VARIANT_SPLITK, 2, kDefaultTileTokens, -1, -1};
    }
    if (req.num_kv_heads > 0) {
        const int32_t b = std::max<int32_t>(1, grid_blocks / req.num_kv_heads);
        grid_blocks = decode_pick_batch(b, req.decode_batch_invariant, req.decode_pick_batch)
                      * req.num_kv_heads;
    }
    const int32_t hpw_ov = req.hpw_override < 0 ? 0 : req.hpw_override;
    if (req.mma_allowed && (hpw_ov == 0 || hpw_ov == kDecodeHpwMma)
        && !(req.accept_invariant || req.tile_width_invariant)) {
        return static_mma_pick(grid_blocks, req.num_sms, req.max_seq_len, req.k_bits, req.v_bits);
    }
    const int32_t tile = req.kv_tile_tokens > 0 ? req.kv_tile_tokens : kKvTileTokensDefault;
    const int32_t ref_seq =
        req.reference_seq_len > 0 ? req.reference_seq_len : kReferenceSeqLenDefault;
    const int32_t occ_splits = (kTargetWavesDefault * req.num_sms + grid_blocks - 1) / grid_blocks;
    int32_t tile_splits = (ref_seq + tile - 1) / tile;
    const int32_t eff_bw = std::max(req.k_bits, req.v_bits);
    if (eff_bw >= 5) {
        tile_splits = (tile_splits * eff_bw + 3) / 4;
    }
    const int32_t splits = std::min(kSplitsMax, std::max<int32_t>({2, occ_splits, tile_splits}));
    return Pick{TKV_DECODE_VARIANT_SPLITK, splits, kDefaultTileTokens, -1, -1};
}

inline int32_t resolve_tile_tokens_from_table(const tkv_autotune_entry_t* table, int32_t table_len,
                                              int32_t max_seq_len)
{
    if (!table || table_len <= 0) return kDefaultTileTokens;
    std::vector<int32_t> buckets;
    for (int32_t i = 0; i < table_len; ++i) buckets.push_back(table[i].seq_len_bucket);
    std::sort(buckets.begin(), buckets.end());
    buckets.erase(std::unique(buckets.begin(), buckets.end()), buckets.end());
    if (buckets.empty()) return kDefaultTileTokens;

    const int32_t target = seq_len_bucket(std::max<int32_t>(1, max_seq_len));
    int32_t bucket = buckets.back();
    for (int32_t b : buckets) {
        if (b >= target) {
            bucket = b;
            break;
        }
    }
    std::vector<int32_t> widths;
    for (int32_t i = 0; i < table_len; ++i) {
        if (table[i].seq_len_bucket == bucket) widths.push_back(table[i].tile_tokens);
    }
    if (widths.empty()) return kDefaultTileTokens;
    std::sort(widths.begin(), widths.end());
    int32_t best_w = widths[0], best_cnt = 0;
    for (size_t i = 0; i < widths.size();) {
        size_t j = i;
        while (j < widths.size() && widths[j] == widths[i]) ++j;
        int32_t cnt = (int32_t)(j - i);
        if (cnt > best_cnt || (cnt == best_cnt && widths[i] < best_w)) {
            best_cnt = cnt;
            best_w = widths[i];
        }
        i = j;
    }
    return is_shared_tile_tokens(best_w) ? best_w : kDefaultTileTokens;
}

inline Pick length_aware_splits(Pick p, int32_t batch, int32_t seq_len, int32_t h_kv,
                                int32_t num_sms, int32_t enabled, int32_t batch_inv,
                                int32_t pick_batch)
{
    if (!enabled) return p;
    if (p.variant != TKV_DECODE_VARIANT_SPLITK) return p;
    if (seq_len <= 0 || h_kv <= 0) return p;
    if (p.hpw == kDecodeHpwMma) return p;
    if (p.num_splits > kLengthAwareLadder[kLengthAwareLadderLen - 1]) return p;

    const int32_t work_floor =
        (seq_len + kLengthAwareTargetTokensPerCta - 1) / kLengthAwareTargetTokensPerCta;
    const int32_t reduce_ceiling =
        std::max<int32_t>(64, kLengthAwareReduceCeilingNum / std::max<int32_t>(1, h_kv));
    const int32_t bH = std::max<int32_t>(1, decode_pick_batch(batch, batch_inv, pick_batch)) * h_kv;
    const int32_t saturation_cap = std::max<int32_t>(1, (4 * std::max<int32_t>(1, num_sms) + bH - 1) / bH);

    int32_t desired = std::min({work_floor, reduce_ceiling, saturation_cap});
    desired = std::max(desired, p.num_splits);
    desired = std::min(desired, kLengthAwareLadder[kLengthAwareLadderLen - 1]);
    if (desired < kLengthAwareLadder[0]) return p;
    int32_t final_splits = kLengthAwareLadder[0];
    for (int32_t r : kLengthAwareLadder) {
        if (r <= desired) final_splits = r;
    }
    p.num_splits = final_splits;
    return p;
}

inline int32_t mtp_verify_closed_form_splits(int32_t num_seqs, int32_t num_kv_heads,
                                             int32_t num_sms, int32_t target_blocks)
{
    const int32_t waves = target_blocks > 0 ? target_blocks : kTargetWavesDefault;
    const int32_t grid = std::max<int32_t>(1, num_seqs * num_kv_heads);
    const int32_t splits = std::max<int32_t>(1, ceil_div32(waves * num_sms, grid));
    return std::min(kMtpSplitsMax, splits);
}

inline int32_t mtp_verify_most_splits(int32_t num_seqs, int32_t num_kv_heads, int32_t num_sms,
                                      int32_t target_blocks, int32_t pin)
{
    if (pin > 0) return std::max<int32_t>(1, pin);
    const int32_t closed = mtp_verify_closed_form_splits(num_seqs, num_kv_heads, num_sms, target_blocks);
    return next_pow2(closed);
}

inline int32_t window_split_cap(int32_t splits, int32_t sliding_window, int32_t keys)
{
    if (keys <= 0 || sliding_window <= 0) return splits;
    return std::max<int32_t>(1, std::min(splits, sliding_window / keys));
}

// ── Ring planner constants (matching tkv/runtime/recent_ring.py) ──

constexpr int32_t kRingMaxHeadDim = 512;
constexpr int32_t kRingCodeBits = 8;
constexpr int32_t kRingWWide = 128;
constexpr int32_t kRingWNarrow = 64;
constexpr double kRingWideShare = 0.02;
constexpr int32_t kRingMinLanes = 8;
constexpr int32_t kRingChunk = 16;
constexpr int32_t kRingMap = 1 << 16;
constexpr int32_t kRingSearch = 16;

inline int64_t ring_chunks_per_lane(int32_t w, int32_t drafts)
{
    const int64_t span = (int64_t)w + std::max<int64_t>((int64_t)drafts - 1, 0);
    return ((span - 1 + kRingChunk - 1) / kRingChunk) + 1;
}

inline int64_t slot_ring_chunks(int32_t w, int32_t seqs, int32_t drafts)
{
    const int64_t per = (int64_t)w + std::max<int64_t>(drafts, 0);
    const int64_t need = (2 * std::max<int64_t>(1, seqs) * per + kRingChunk - 1) / kRingChunk;
    return std::max(need, 2 * ring_chunks_per_lane(w, drafts));
}

inline int64_t ring_plan_bytes(int32_t w, int32_t lanes, int32_t drafts, int32_t max_tokens,
                               int32_t num_kv_heads, int32_t head_dim, int32_t num_layers,
                               bool slot_keyed, int64_t* out_rows)
{
    const int64_t chunks =
        slot_keyed ? slot_ring_chunks(w, lanes, drafts) : (int64_t)lanes * ring_chunks_per_lane(w, drafts);
    const int64_t rows = chunks * kRingChunk;
    if (out_rows) *out_rows = rows;
    int64_t shared = 0;
    if (slot_keyed) {
        shared = (rows + kRingMap) * 4 + rows * 8 + 5 * chunks * 8 + (int64_t)kRingMap * 8 + 3 * 8;
    } else {
        const int64_t lane_of_bytes = 2 * (1LL << kRingSearch) * 4 + (int64_t)lanes * 16;
        shared = (rows + kRingMap) * 4 + rows * 8 + 2 * (int64_t)lanes * 4 + lane_of_bytes;
    }
    const int64_t per_row = 2LL * num_kv_heads * (head_dim + 4);
    const int64_t layers_bytes = (int64_t)num_layers * rows * per_row;
    return shared + layers_bytes + (int64_t)max_tokens * 8;
}

}  // namespace

extern "C" {

TKV_API const char* tkv_last_error(void) { return tkv_internal::g_last_error.c_str(); }

TKV_API tkv_status_t tkv_compute_layout(int32_t num_kv_heads, int32_t head_dim, int32_t k_bits,
                                        int32_t v_bits, int32_t page_size,
                                        tkv_layout_t* out_layout)
{
    tkv_internal::clear_error();
    if (!out_layout || num_kv_heads <= 0 || head_dim <= 0 || k_bits < 2 || k_bits > 8
        || v_bits < 2 || v_bits > 8) {
        tkv_internal::set_error("tkv_compute_layout: invalid arguments");
        return TKV_ERR_INVALID_ARG;
    }

    const int32_t k_pd = packed_dim(k_bits, head_dim);
    const int32_t v_pd = packed_dim(v_bits, head_dim);
    const int32_t kb = num_kv_heads * k_pd;
    const int32_t vb = num_kv_heads * v_pd;
    const int32_t kn = num_kv_heads * kNormBytes;
    const int32_t vn = num_kv_heads * kNormBytes;

    struct Cand {
        int32_t vpo, kno, vno, end;
    };
    Cand cands[3];
    // 1. Both norm sections after V codes
    {
        int32_t vpo = align_up(kb, kRowAlign);
        int32_t kno = align_up(vpo + vb, 4);
        int32_t vno = align_up(kno + kn, 4);
        cands[0] = {vpo, kno, vno, vno + vn};
    }
    // 2. K norms before V codes, V norms after
    {
        int32_t kno = align_up(kb, 4);
        int32_t vpo = align_up(kno + kn, kRowAlign);
        int32_t vno = align_up(vpo + vb, 4);
        cands[1] = {vpo, kno, vno, vno + vn};
    }
    // 3. Both norm sections before V codes
    {
        int32_t kno = align_up(kb, 4);
        int32_t vno = align_up(kno + kn, 4);
        int32_t vpo = align_up(vno + vn, kRowAlign);
        cands[2] = {vpo, kno, vno, vpo + vb};
    }

    auto cost = [&](const Cand& c) {
        std::pair<int32_t, int32_t> spans[4] = {{0, kb}, {c.vpo, vb}, {c.kno, kn}, {c.vno, vn}};
        return std::make_pair(align_up(c.end, kRowAlign), sectors_touched(spans));
    };

    int best_idx = 0;
    auto best_cost = cost(cands[0]);
    for (int i = 1; i < 3; ++i) {
        auto ci = cost(cands[i]);
        if (ci < best_cost) {
            best_cost = ci;
            best_idx = i;
        }
    }
    const Cand& best = cands[best_idx];
    const int32_t row_total = align_up(best.end, kRowAlign);

    std::memset(out_layout, 0, sizeof(*out_layout));
    out_layout->layout_version = kSlotLayoutVersion;
    out_layout->head_dim = head_dim;
    out_layout->padded_dim = padded_dim(head_dim);
    out_layout->lane_dim = lane_dim(head_dim);
    out_layout->num_kv_heads = num_kv_heads;
    out_layout->k_bits = k_bits;
    out_layout->v_bits = v_bits;
    out_layout->k_packed_dim = k_pd;
    out_layout->v_packed_dim = v_pd;

    if (page_size > 0 && page_size % 16 == 0) {
        const int32_t vpo = align_up(kb, kRowAlign);
        const int32_t code_stride = align_up(vpo + vb, kRowAlign);
        const int32_t norm_stride = align_up(kn, 4) + align_up(vn, 4);
        if (code_stride + norm_stride < row_total) {
            const int32_t tail = page_size * code_stride;
            out_layout->k_packed_off = 0;
            out_layout->v_packed_off = vpo;
            out_layout->k_norm_off = tail;
            out_layout->v_norm_off = tail + align_up(kn, 4);
            out_layout->norm_stride = norm_stride;
            out_layout->code_stride = code_stride;
            out_layout->total_bytes = code_stride + norm_stride;
            out_layout->page_size = page_size;
            out_layout->page_tail = 1;
            return TKV_OK;
        }
    }

    out_layout->k_packed_off = 0;
    out_layout->v_packed_off = best.vpo;
    out_layout->k_norm_off = best.kno;
    out_layout->v_norm_off = best.vno;
    out_layout->norm_stride = 0;
    out_layout->code_stride = row_total;
    out_layout->total_bytes = row_total;
    out_layout->page_size = 0;
    out_layout->page_tail = 0;
    return TKV_OK;
}

TKV_API tkv_status_t tkv_plan_decode(const tkv_decode_plan_req_t* req, tkv_decode_plan_t* out)
{
    tkv_internal::clear_error();
    if (!req || !out) {
        tkv_internal::set_error("tkv_plan_decode: null argument");
        return TKV_ERR_INVALID_ARG;
    }
    if (req->struct_size != sizeof(tkv_decode_plan_req_t)) {
        tkv_internal::set_error("tkv_plan_decode: tkv_decode_plan_req_t struct_size mismatch");
        return TKV_ERR_ABI_MISMATCH;
    }
    if (req->num_kv_heads <= 0 || req->num_q_heads <= 0 || req->head_dim <= 0
        || req->num_sms <= 0) {
        tkv_internal::set_error("tkv_plan_decode: invalid arguments");
        return TKV_ERR_INVALID_ARG;
    }

    std::memset(out, 0, sizeof(*out));
    const int32_t orig_batch = req->batch_size;
    const int32_t batch = decode_pick_batch(orig_batch, req->decode_batch_invariant, req->decode_pick_batch);
    const int32_t grid_blocks = orig_batch * req->num_kv_heads;

    Pick p{};
    if (!req->table || req->table_len <= 0) {
        p = static_splits_heuristic(*req, grid_blocks);
    } else {
        // Table lookup matching tkv.runtime.autotune._select_picks
        std::vector<int32_t> avail_buckets;
        for (int32_t i = 0; i < req->table_len; ++i)
            avail_buckets.push_back(req->table[i].seq_len_bucket);
        std::sort(avail_buckets.begin(), avail_buckets.end());
        avail_buckets.erase(std::unique(avail_buckets.begin(), avail_buckets.end()),
                            avail_buckets.end());

        const int32_t target_bucket = seq_len_bucket(req->max_seq_len);
        int32_t bucket = avail_buckets.back();
        for (int32_t b : avail_buckets) {
            if (b >= target_bucket) {
                bucket = b;
                break;
            }
        }
        // _bucket_holding_batch
        int32_t covering_bucket = -1;
        for (int32_t b : avail_buckets) {
            if (b > bucket) break;
            bool has_ge = false;
            for (int32_t i = 0; i < req->table_len; ++i) {
                if (req->table[i].seq_len_bucket == b && req->table[i].batch >= batch) {
                    has_ge = true;
                    break;
                }
            }
            if (has_ge) covering_bucket = b;
        }
        if (covering_bucket >= 0) bucket = covering_bucket;

        // Nearest batch key at bucket (tie-break: smaller batch key)
        int32_t best_idx = -1;
        int32_t best_dist = std::numeric_limits<int32_t>::max();
        int32_t best_bkey = std::numeric_limits<int32_t>::max();
        for (int32_t i = 0; i < req->table_len; ++i) {
            if (req->table[i].seq_len_bucket != bucket) continue;
            int32_t bk = req->table[i].batch;
            int32_t dist = std::abs(bk - batch);
            if (dist < best_dist || (dist == best_dist && bk < best_bkey)) {
                best_dist = dist;
                best_bkey = bk;
                best_idx = i;
            }
        }
        const tkv_autotune_entry_t& e = req->table[best_idx];
        p = Pick{e.variant, e.num_splits, e.tile_tokens, e.min_blocks, e.hpw};
        if (req->tile_width_invariant) {
            int32_t new_tt = resolve_tile_tokens_from_table(req->table, req->table_len, req->max_seq_len);
            if (new_tt != p.tile_tokens) p.hpw = 1;
            p.tile_tokens = new_tt;
        }
        p = length_aware_splits(p, batch, req->max_seq_len, req->num_kv_heads, req->num_sms,
                                req->decode_length_heuristic, req->decode_batch_invariant,
                                req->decode_pick_batch);
    }

    out->variant = p.variant;
    out->num_splits = p.num_splits;
    out->tile_tokens = p.tile_tokens;
    out->min_blocks = p.min_blocks;
    out->hpw = p.hpw;
    out->use_mma = (p.hpw == kDecodeHpwMma) ? 1 : 0;

    // Decode work-list balance (matches tkv/runtime/decode_plan.py)
    const int32_t b_eff = std::max<int32_t>(1, orig_batch);
    out->balance_enabled =
        (req->decode_balance && orig_batch > 1 && orig_batch <= 1024 && !req->accept_invariant
         && !req->decode_batch_invariant)
            ? 1
            : 0;
    out->plan_items = b_eff * (out->num_splits + 1);
    out->plan_rows = out->plan_items + 17 * b_eff;

    // Reduce strategy (matches _turbo_attn_decode_host.h::split_reduce & decode_codec)
    const int32_t warp_max = req->warp_reduce_max_splits > 0 ? req->warp_reduce_max_splits : 8;
    const int32_t base_nchunk = req->reduce_nchunk > 0 ? req->reduce_nchunk : 1;
    const int32_t rows = b_eff * req->num_q_heads;
    out->reduce_nchunk = (rows * 2 >= req->num_sms) ? 1 : base_nchunk;
    if (out->num_splits == 1 && req->single_final_capable) {
        out->reduce_kind = TKV_REDUCE_SINGLE_FINAL;
    } else if (out->num_splits <= warp_max) {
        out->reduce_kind = TKV_REDUCE_WARP;
    } else {
        out->reduce_kind = TKV_REDUCE_SPLIT;
    }

    out->capture_seq_len_bucket = representative_capture_seq_len(req->max_seq_len);

    // MTP verify fields
    const int32_t closed = mtp_verify_closed_form_splits(
        b_eff, req->num_kv_heads, req->num_sms, req->mtp_target_blocks);
    out->mtp_closed_form_splits =
        window_split_cap(closed, req->sliding_window, req->mtp_window_split_keys);
    out->mtp_most_splits = mtp_verify_most_splits(
        b_eff, req->num_kv_heads, req->num_sms, req->mtp_target_blocks, req->mtp_decode_splits_pin);

    return TKV_OK;
}

TKV_API tkv_status_t tkv_plan_ring(const tkv_ring_plan_req_t* req, tkv_ring_plan_t* out)
{
    tkv_internal::clear_error();
    if (!req || !out) {
        tkv_internal::set_error("tkv_plan_ring: null argument");
        return TKV_ERR_INVALID_ARG;
    }
    if (req->struct_size != sizeof(tkv_ring_plan_req_t)) {
        tkv_internal::set_error("tkv_plan_ring: tkv_ring_plan_req_t struct_size mismatch");
        return TKV_ERR_ABI_MISMATCH;
    }
    std::memset(out, 0, sizeof(*out));
    if (!req->enabled || req->num_layers <= 0) {
        out->active = 0;
        return TKV_OK;
    }

    const int32_t d_pad = req->d_pad > 0 ? req->d_pad : req->head_dim;
    if (req->head_dim >= kRingMaxHeadDim) {
        std::snprintf(out->refusal_reason, sizeof(out->refusal_reason),
                      "head_dim %d >= %d has no SMEM decode path", req->head_dim, kRingMaxHeadDim);
        return TKV_OK;
    }
    if (d_pad != req->head_dim) {
        std::snprintf(out->refusal_reason, sizeof(out->refusal_reason),
                      "head_dim %d is padded to %d; the decode reads no ring there",
                      req->head_dim, d_pad);
        return TKV_OK;
    }
    if (is_exact_head(req->head_dim)) {
        std::snprintf(out->refusal_reason, sizeof(out->refusal_reason),
                      "head_dim %d is stored at its own width inside %d lanes",
                      req->head_dim, lane_dim(req->head_dim));
        return TKV_OK;
    }
    if (std::min(req->k_bits, req->v_bits) >= kRingCodeBits) {
        std::snprintf(out->refusal_reason, sizeof(out->refusal_reason),
                      "min(k_bits=%d, v_bits=%d) >= %d: ring adds no fidelity",
                      req->k_bits, req->v_bits, kRingCodeBits);
        return TKV_OK;
    }

    const bool pinned = req->pinned_w > 0;
    int32_t w = pinned ? req->pinned_w : kRingWWide;
    int32_t lanes = std::max<int32_t>(1, req->max_seqs);
    if (req->recent_ring_seqs_cap > 0) lanes = std::min(lanes, req->recent_ring_seqs_cap);
    const int32_t drafts = std::max<int32_t>(0, req->drafts);
    const int32_t max_tokens = std::max<int32_t>(1, req->max_tokens);
    const bool slot_keyed = (req->page_size > 0 && (req->page_size % kRingChunk) != 0);

    int64_t rows = 0;
    int64_t bytes = ring_plan_bytes(w, lanes, drafts, max_tokens, req->num_kv_heads, req->head_dim,
                                    req->num_layers, slot_keyed, &rows);
    const int64_t sibling = std::max<int64_t>(0, req->sibling_bytes);
    if (!pinned && req->kv_budget_bytes > 0 && w == kRingWWide
        && (double)(bytes + sibling) > kRingWideShare * (double)req->kv_budget_bytes) {
        w = kRingWNarrow;
        bytes = ring_plan_bytes(w, lanes, drafts, max_tokens, req->num_kv_heads, req->head_dim,
                                req->num_layers, slot_keyed, &rows);
    }

    out->active = 1;
    out->w = w;
    out->lanes = lanes;
    out->slot_keyed = slot_keyed ? 1 : 0;
    out->entries_per_layer = rows;
    out->total_ring_bytes = bytes;
    return TKV_OK;
}

TKV_API tkv_status_t tkv_plan_prefill_int8_choice(const tkv_prefill_choice_req_t* req,
                                                  tkv_prefill_choice_out_t* out)
{
    tkv_internal::clear_error();
    if (!req || !out) {
        tkv_internal::set_error("tkv_plan_prefill_int8_choice: null argument");
        return TKV_ERR_INVALID_ARG;
    }
    if (req->struct_size != sizeof(tkv_prefill_choice_req_t)) {
        tkv_internal::set_error(
            "tkv_plan_prefill_int8_choice: tkv_prefill_choice_req_t struct_size mismatch");
        return TKV_ERR_ABI_MISMATCH;
    }
    if (req->q_len <= 0 || req->kv_len <= 0 || req->num_q_heads <= 0
        || req->num_kv_heads <= 0 || req->num_sms <= 0) {
        tkv_internal::set_error("tkv_plan_prefill_int8_choice: invalid arguments");
        return TKV_ERR_INVALID_ARG;
    }
    // Directly uses turbo-attn's existing pure-C++ _prefill_choice.h!
    const int64_t m_blocks = tkv_prefill::ceil_div(req->q_len, tkv_prefill::kTileM);
    const int64_t key_tiles = tkv_prefill::ceil_div(req->kv_len, tkv_prefill::kTileN);
    const int64_t base_ctas = std::max<int64_t>(1, req->batch_size) * req->num_q_heads * m_blocks;
    // Generic heuristic costs when no calibrated device cost table is supplied
    const tkv_prefill::Costs c{/*per_tile=*/0.8, /*per_cta=*/2.0, /*per_partial_row=*/0.02,
                               /*per_launch=*/4.0, /*per_launch_tile=*/0.0, /*known=*/1};
    const tkv_prefill::Grid g{base_ctas, key_tiles, (int64_t)req->batch_size * req->q_len,
                              req->num_sms};
    const tkv_prefill::Fastest f = tkv_prefill::fastest_splits(c, g, c, 64);

    out->build_id = (int32_t)tkv_prefill::kInLoop;
    out->num_splits = (int32_t)f.splits;
    out->block_m = (int32_t)tkv_prefill::kTileM;
    out->block_n = (int32_t)tkv_prefill::kTileN;
    return TKV_OK;
}

}  // extern "C"
