// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// A prefill or mixed step of one layer as launches: from the layer's fixed
// facts and the step's host lengths to a tkv_plan::Plan. The choices are
// _prefill_choice.h's and the launches _prefill_emit.h's; this file walks a
// step through them in order. Plain C++, no card memory read or allocated.
//
// The rows of a step are never sliced or renumbered: a launch over sequences
// [s0, s1) takes the step's own offsets from s0 on, and buffers it indexes by
// row at the address their row 0 would have.
#pragma once

#include <algorithm>
#include <cstdint>
#include <string>
#include <vector>

#include "_tkv_combine_emit.h"
#include "_tkv_plan.h"
#include "_prefill_choice.h"
#include "_prefill_emit.h"

namespace tkv_prefill {

using tkv_plan::Address;
using tkv_plan::Limits;
using tkv_plan::Plan;
using tkv_plan::Refused;

// The most rows per sequence a verify attends beside prompt chunks
// (tkv.kernels.verify_shape).
constexpr int64_t kMixedVerifyMaxWidth = 8;

enum Family : int32_t { kInt8 = 0, kCombine = 1 };

// One compiled int8 build: the choice's build, over one sequence (its grid has
// a sequence axis) or a flat batch. `hybrid`: a build that otherwise leaves
// out the phase that attends a chunk's own bf16 keys, with it. The in-loop
// build always has it.
struct Variant {
    int64_t build, one_sequence, hybrid;

    // Kernel::build of its launches.
    int32_t id() const { return (int32_t)(build * 4 + one_sequence * 2 + hybrid); }
};
constexpr int kVariantIds = 32;

// Launch::kernel is a fixed numbering, so a kernel keeps its index whichever
// builds a layer loads: the int8 builds' roles, then the combine's two widths.
constexpr int32_t kKernelCount = kVariantIds * kNi8RoleCount + 2;
// The most arguments of one launch.
constexpr uint32_t kMaxArgs = 22;

struct Loaded {
    int64_t resident;  // mainloop CTAs an SM holds; 0: the variant is not loaded
    Ni8Meta meta;
};

// The longest step a layer is bound for.
struct Bounds {
    int64_t rows, seqs, keys;  // of the step, of the step, of a sequence
    int64_t splits;            // the most a caller asks for; 1: it asks for none
};

struct Layer {
    Bounds bounds;
    int64_t head_dim, k_bits, v_bits, num_q_heads, num_kv_heads;
    int64_t requant;       // a side is requantized per row
    int64_t window_left;   // < 0: none
    int64_t window_right;
    int64_t causal;
    int64_t sink;          // 0 none, 1 a logit per head, 2 per token and head
    int64_t relbias;       // 0 none, 1 factors, 2 logits, 3 factors on tensor cores
    int64_t rel_extent;
    // Kernels of its own take rows of a mixed step: 1 decode and verify rows, 2 verify rows alone.
    int64_t splits_rows_out;
    // The pre-decode quantises a chunk that is not in the cache yet.
    int64_t fresh_s8;
    int64_t window_build;  // a sliding window's build is picked for its walk
    int64_t pinned_splits; // 0: chosen
    int64_t batch_invariant;  // never let the batch's shape pick the splits
    int64_t window_keys;   // keys of a pre-decoded walk's piece; 0: unbounded
    int64_t widened_window;
    double split_budget;
    // Scratch the choices are made for: bytes of decoded keys, and fp32
    // partials (rows x heads x head_dim x splits).
    int64_t key_bytes, partials;
    int64_t sms;
    Prices prices;
    Costs wide;
    Rules rules;
    // The mainloop's fixed parameters: layout, tables, scales, modifiers.
    Ni8HostParams fixed;
    Loaded loaded[kVariantIds];
};

// Addresses, whole-step: row 0 and sequence 0 first.
struct Buffers {
    Address q;             // (rows, heads, head_dim) bf16, contiguous
    Address out, lse_out;  // lse_out 0: not wanted
    int64_t out_stride;    // values between tokens
    int64_t out_head_stride;
    Address kv, block_table, cu_q, cu_k;
    int64_t cache_pages, table_pages, table_stride;
    // A chunk attended before it is stored.
    Address fresh_k, fresh_v, cached_len, fresh_off;
    int64_t fresh_rows;
    Address sink;          // (heads) or (rows, heads) fp32
    Address rel_r, rel_p;
    Address ancestor;      // tree mask, (1 or seqs, m, m)
    int64_t ancestor_m, ancestor_seqs;
};

// Refuses a step whose layer, sizes or flags ask for a buffer that has no
// address. A chunk's lengths may come without a chunk: they are not read then,
// and neither is a table of factors by a bias that comes as logits.
inline void check_inputs(const Layer& l, const Buffers& b)
{
    const auto need = [](bool told, Address at, const char* what) {
        tkv_plan::need(told, at, "an int8 prefill step", what);
    };
    need(true, b.q, "q");
    need(true, b.out, "out");
    need(true, b.kv, "kv");
    need(true, b.block_table, "block_table");
    need(true, b.cu_q, "cu_q");
    need(true, b.cu_k, "cu_k");
    const bool chunk = b.fresh_rows > 0;
    need(chunk, b.fresh_k, "fresh_k");
    need(chunk, b.fresh_v, "fresh_v");
    need(chunk, b.cached_len, "cached_len");
    need(chunk, b.fresh_off, "fresh_off");
    need(l.sink != 0, b.sink, "sink");
    need(l.relbias != 0, b.rel_r, "rel_r");
    need(l.relbias == 1 || l.relbias == 3, b.rel_p, "rel_p");
    need(b.ancestor_m > 0 || b.ancestor_seqs > 0, b.ancestor, "ancestor");
}

struct Step {
    const int64_t* q_lens;
    const int64_t* kv_lens;
    int64_t num_seqs;
    int64_t verify_seqs;  // the first sequences verify a draft
    int64_t max_keys;     // host bound on a sequence's keys; 0: the longest KV length
    int64_t splits;       // 1: chosen here; more: the caller's
    int64_t capturing;    // the launches are recorded for lengths other than these
};

struct Range {
    int64_t s0, s1, r0, r1;
};

class Planner {
  public:
    Planner(const Layer& layer, const Step& step, const Buffers& buffers,
            tkv_plan::Scratch& scratch, Plan& plan)
        : l_(layer), step_(step), b_(buffers), scratch_(scratch), plan_(plan)
    {
    }

    void run()
    {
        plan_.clear();
        const int64_t n = step_.num_seqs;
        if (n <= 0) return;
        starts_.assign(1, 0);
        max_keys_ = step_.max_keys;
        for (int64_t i = 0; i < n; ++i) {
            if (step_.q_lens[i] < 0 || step_.kv_lens[i] < step_.q_lens[i])
                throw Refused("sequence " + std::to_string(i) + " queries "
                              + std::to_string(step_.q_lens[i]) + " rows over "
                              + std::to_string(step_.kv_lens[i]) + " keys");
            starts_.push_back(starts_.back() + step_.q_lens[i]);
            if (step_.max_keys <= 0) max_keys_ = std::max(max_keys_, step_.kv_lens[i]);
        }
        if (starts_.back() > 0) check_inputs(l_, b_);
        within("rows", starts_.back(), l_.bounds.rows);
        within("sequences", n, l_.bounds.seqs);
        within("keys", max_keys_, l_.bounds.keys);
        within("splits", step_.splits, std::max<int64_t>(1, l_.bounds.splits));
        const int64_t verify = verify_rows() ? step_.verify_seqs : 0;
        if (verify) {
            own(tkv_plan::PartKind::kVerify, 0, verify);
            // The rest is a step of its own, chosen for its own keys.
            if (step_.max_keys <= 0)
                max_keys_ = *std::max_element(step_.kv_lens + verify, step_.kv_lens + n);
        }
        prompts(verify, n);
        plan_.scratch_used = peak_;
    }

  private:
    const Layer& l_;
    const Step& step_;
    const Buffers& b_;
    tkv_plan::Scratch& scratch_;
    Plan& plan_;
    std::vector<int64_t> starts_, tiles_;
    std::vector<double> heap_;
    std::vector<Run> runs_;
    int64_t max_keys_ = 0;
    uint64_t peak_ = 0;

    static void within(const char* what, int64_t asked, int64_t limit)
    {
        if (asked > limit)
            throw Refused("a step of " + std::to_string(asked) + " " + what
                          + " passes the layer's limit of " + std::to_string(limit));
    }

    // Another kernel can take rows out of the step: it numbers them itself, so
    // nothing the step indexes by row may be in play.
    bool divisible() const
    {
        return l_.splits_rows_out && !step_.capturing && !l_.relbias && l_.sink != 2 && !b_.ancestor;
    }

    bool verify_rows() const
    {
        const int64_t n = step_.verify_seqs, width = step_.q_lens[0];
        if (n <= 0 || n >= step_.num_seqs || !divisible()) return false;
        if (width < 2 || width > kMixedVerifyMaxWidth) return false;
        for (int64_t i = 0; i < step_.num_seqs; ++i)
            if (i < n ? step_.q_lens[i] != width : step_.q_lens[i] <= 0) return false;
        return true;
    }

    void own(tkv_plan::PartKind kind, int64_t s0, int64_t s1)
    {
        int64_t keys = 0;
        for (int64_t i = s0; i < s1; ++i) keys = std::max(keys, step_.kv_lens[i]);
        plan_.parts.push_back({kind, (int32_t)s0, (int32_t)(s1 - s0), (int32_t)starts_[s0],
                               (int32_t)(starts_[s1] - starts_[s0]), (int32_t)keys,
                               (uint32_t)plan_.launches.size(), 0});
    }

    void prompts(int64_t first, int64_t last)
    {
        const int64_t* q = step_.q_lens + first;
        const int64_t* kv = step_.kv_lens + first;
        const int64_t n = last - first;
        const bool whole = step_.splits > 1 || b_.ancestor;
        if (!whole && l_.splits_rows_out == 1 && divisible()) {
            decode_runs(q, kv, n, l_.num_kv_heads * l_.head_dim, l_.rules, runs_);
            if (!runs_.empty()) {
                for (const Run& r : runs_) {
                    if (r.flag)
                        own(tkv_plan::PartKind::kDecode, first + r.s0, first + r.s1);
                    else
                        launches(first + r.s0, first + r.s1, false);
                }
                return;
            }
        }
        if (!whole)
            mixed_runs(q, kv, n, l_.rules.min_batch_rows(l_.head_dim),
                       b_.cached_len ? l_.head_dim : -1, l_.rules, runs_);
        else
            runs_.clear();
        if (runs_.empty()) return launches(first, last, false);
        for (const Run& r : runs_) launches(first + r.s0, first + r.s1, !r.flag);
    }

    // The launches of sequences [s0, s1), as one part.
    void launches(int64_t s0, int64_t s1, bool in_loop)
    {
        const Range r{s0, s1, starts_[s0], starts_[s1]};
        if (r.r1 == r.r0) return;
        own(tkv_plan::PartKind::kLaunches, s0, s1);
        const uint64_t mark = scratch_.mark();
        attend(r, in_loop);
        peak_ = std::max(peak_, scratch_.mark());
        scratch_.release(mark);
        tkv_plan::Part& part = plan_.parts.back();
        part.launches = (uint32_t)plan_.launches.size() - part.first_launch;
    }

    struct Chosen {
        int64_t splits;
        Build build;
    };

    int64_t split_bound(int64_t rows) const
    {
        return std::max<int64_t>(1, l_.partials / (rows * l_.num_q_heads * l_.head_dim));
    }

    Chosen choose(const Range& r, bool in_loop) const
    {
        const int64_t n = r.s1 - r.s0, rows = r.r1 - r.r0;
        Batch batch{};
        batch.num_seqs = n;
        batch.min_rows = *std::min_element(step_.q_lens + r.s0, step_.q_lens + r.s1);
        batch.min_prefix = min_prefix(step_.q_lens, step_.kv_lens, r.s0, r.s1);
        // The pre-decoded build is the one that quantises a chunk handed in
        // beside the cache, so a batch wants it at every width.
        batch.requant = l_.requant || (b_.fresh_rows > 0 && l_.fresh_s8);
        batch.head_dim = l_.head_dim;
        batch.k_bits = l_.k_bits;
        batch.v_bits = l_.v_bits;
        if (step_.splits > 1) {
            const int64_t keys =
                l_.window_build ? walk_keys(max_keys_, rows, l_.window_left) : max_keys_;
            const Build b = served_build(step_.splits, keys, batch, l_.rules);
            return {step_.splits, in_loop ? in_loop_of(b) : b};
        }
        Build unsplit = served_build(1, max_keys_, batch, l_.rules);
        if (in_loop) unsplit = in_loop_of(unsplit);
        const bool eligible = !l_.sink && !b_.lse_out && !b_.ancestor;
        if (!eligible || step_.capturing) return {1, unsplit};
        const int64_t bound = split_bound(rows);
        if (l_.pinned_splits) return {std::min(l_.pinned_splits, bound), unsplit};
        if (l_.batch_invariant) return {1, unsplit};
        SplitAsk ask{};
        ask.batch = batch;
        ask.total_q = rows;
        ask.num_q_heads = l_.num_q_heads;
        ask.num_kv_heads = l_.num_kv_heads;
        ask.max_keys = max_keys_;
        ask.window_left = l_.window_left;
        ask.sms = l_.sms;
        ask.in_loop = in_loop;
        ask.max_splits = bound;
        ask.predec_fits = n * tile_keys(max_keys_) * predec_key_bytes(l_.num_kv_heads, l_.head_dim)
                          <= l_.key_bytes;
        ask.window_keys = l_.window_keys;
        ask.budget = l_.split_budget;
        const SplitChoice got = choose_splits(ask, l_.prices, l_.rules);
        if (got.missing) throw Refused("a split price this layer needs was not measured at boot");
        return {std::max<int64_t>(1, got.splits), (Build)got.build};
    }

    // The kernels of a launch and where their arguments go.
    struct Out {
        using Grid = tkv_plan::Grid;
        Plan& plan;
        tkv_plan::Scratch& scratch;
        int32_t variant;
        // A dependent launch starts before the one ahead of it is done, and the
        // quantiser initialises its scratch before it waits: the first launch
        // of a part must not, as the part before it used the same scratch.
        bool alone;

        template <typename T>
        T* take(int64_t count, const char* what)
        {
            return reinterpret_cast<T*>(scratch.take((uint64_t)count * sizeof(T), what));
        }
        template <typename... A>
        void launch(int role, Grid g, Grid b, size_t smem, A... args)
        {
            put(alone ? tkv_plan::How::kPlain : tkv_plan::How::kPdl, role, g, b, smem, args...);
            alone = false;
        }
        template <typename... A>
        void clear(int role, Grid g, Grid b, size_t smem, A... args)
        {
            put(tkv_plan::How::kPlain, role, g, b, smem, args...);
        }
        template <typename... A>
        void put(tkv_plan::How how, int role, Grid g, Grid b, size_t smem, A... args)
        {
            plan.launch(kernel_index(kInt8, variant, role), how, g, b, (uint32_t)smem, args...);
        }
    };

  public:
    // Launch::kernel, and the position in kernels() of the same kernel.
    static int32_t kernel_index(int32_t family, int32_t build, int32_t role)
    {
        return family == kInt8 ? build * kNi8RoleCount + role
                               : kVariantIds * kNi8RoleCount + build;
    }

  private:
    const Loaded& loaded(const Variant& v) const
    {
        const Loaded& got = l_.loaded[v.id()];
        if (!got.resident)
            throw Refused("the prefill build " + std::to_string(v.build)
                          + (v.one_sequence ? " for one sequence" : " for a batch")
                          + (v.hybrid ? " with a bf16 chunk" : "") + " was not loaded at boot");
        return got;
    }

    template <typename T>
    static T* at(Address base, int64_t bytes = 0)
    {
        return base ? reinterpret_cast<T*>(base + (uint64_t)bytes) : nullptr;
    }

    void attend(const Range& r, bool in_loop)
    {
        const int64_t rows = r.r1 - r.r0, n = r.s1 - r.s0, heads = l_.num_q_heads, d = l_.head_dim;
        Chosen chosen = choose(r, in_loop);
        if (chosen.splits > 1 && b_.lse_out)
            throw Refused("a split prefill returns no log-sum-exp");

        // Splits of a skewed batch are pooled across its sequences.
        int64_t splits = chosen.splits, pool = 0;
        if (splits > 1 && n > 1 && !l_.sink && !b_.fresh_rows && l_.window_left < 0
            && l_.window_right < 0) {
            const int64_t held =
                std::min(pooled_partials(splits, n, l_.num_kv_heads, l_.sms), split_bound(rows));
            if (held > splits) pool = splits, splits = held;
        }
        const bool sink_in_combine = l_.sink && splits > 1;

        ni8_emit::Call c{};
        Ni8HostParams& f = c.fixed;
        f = l_.fixed;
        const int64_t row0 = r.r0 * heads;  // of buffers indexed by row and head
        f.q_bf16 = at<void>(b_.q);
        f.q_i8 = at<int8_t>(scratch_.take(rows * heads * d, "quantised queries"), -row0 * d);
        f.q_scale = at<float>(scratch_.take(rows * heads * 4, "query scales"), -row0 * 4);
        f.q_tok = heads * d;
        f.kv = at<uint8_t>(b_.kv);
        const Address vmax = scratch_.take(n * l_.num_kv_heads * 4, "value bounds");
        f.num_q_heads = (int)heads;
        f.num_kv_heads = (int)l_.num_kv_heads;
        f.gqa = (int)(heads / l_.num_kv_heads);
        f.causal = l_.causal ? 1 : 0;
        f.wsl = (int)l_.window_left;
        f.wsr = (int)l_.window_right;
        f.out = at<void>(b_.out);
        f.out_tok_stride = b_.out_stride;
        f.lse = at<float>(b_.lse_out);
        f.sink = sink_in_combine ? nullptr : at<float>(b_.sink);
        f.sink_tok = l_.sink == 2 && !sink_in_combine ? 1 : 0;
        f.rel_r = at<float>(b_.rel_r);
        f.rel_p = at<float>(b_.rel_p);
        f.rel_e = (int)l_.rel_extent;
        f.ancestor = at<int>(b_.ancestor);
        f.ancestor_m = (int)b_.ancestor_m;
        f.ancestor_seq_stride = b_.ancestor_seqs > 1 ? (int)(b_.ancestor_m * b_.ancestor_m) : 0;
        f.bt_row_stride = (int)b_.table_stride;
        f.fresh_k = at<void>(b_.fresh_k);
        f.fresh_v = at<void>(b_.fresh_v);
        f.total_fresh = (int)b_.fresh_rows;
        if (f.ring_w > 0)
            f.ring_idx = at<int>(scratch_.take(n * f.ring_w * 4, "ring rows"));
        Address o_accum = 0, lse_accum = 0;
        if (splits > 1) {
            if (splits > split_bound(rows))
                throw Refused("a " + std::to_string(splits) + "-way split of " + std::to_string(rows)
                              + " rows passes the layer's limit of " + std::to_string(l_.partials)
                              + " partial values");
            o_accum = scratch_.take(splits * rows * heads * d * 4, "split partials");
            lse_accum = scratch_.take(splits * rows * heads * 4, "split log-sum-exps");
            f.o_accum = at<float>(o_accum, -row0 * d * 4);
            f.lse_accum = at<float>(lse_accum, -row0 * 4);
        }

        c.total_q = rows;
        c.table_pages = b_.table_pages;
        c.cache_pages = b_.cache_pages;
        c.max_keys = max_keys_;
        c.fresh_rows = b_.fresh_rows;
        c.splits = splits;
        c.pool_splits = pool;
        c.sms = l_.sms;

        // The scratch of the decoded keys decides the walk's pieces, and
        // whether the build can run at all.
        Build build = chosen.build;
        int64_t window = 0, group = n;
        const bool whole = splits > 1 || b_.ancestor || step_.capturing;
        c.fresh_s8 = b_.fresh_rows > 0 && predecodes(build) && l_.fresh_s8;
        int64_t keys = b_.table_pages * l_.fixed.page_size + (c.fresh_s8 ? b_.fresh_rows : 0);
        keys = std::max<int64_t>(1, std::min(keys, max_keys_));
        if (predecodes(build)) {
            WalkAsk ask{};
            ask.keys = keys;
            ask.batch = n;
            ask.key_bytes = predec_key_bytes(l_.num_kv_heads, d);
            ask.window = l_.window_keys;
            ask.pieceable = !whole && !l_.sink && !b_.lse_out;
            ask.groupable = !whole;
            ask.extra_bytes = l_.relbias == 1 || l_.relbias == 3 ? l_.rel_extent * 32 : 0;
            ask.capacity = l_.key_bytes;
            ask.widened_window = l_.widened_window;
            const WalkPlan walk = plan_walk(ask);
            if (walk.bytes) {
                window = walk.window;
                group = walk.group;
                c.key_scratch = at<uint8_t>(scratch_.take(walk.bytes, "decoded keys"));
                c.key_scratch_bytes = walk.bytes;
            } else {
                build = kInLoop;
                c.fresh_s8 = 0;
            }
        }
        if (window) {
            lse_accum = scratch_.take(rows * heads * 4, "carried log-sum-exps");
            f.lse_accum = at<float>(lse_accum, -row0 * 4);
        }

        Variant v{};
        v.build = build;
        v.one_sequence = n == 1;
        v.hybrid = build != kInLoop && b_.fresh_rows > 0 && !c.fresh_s8;
        const Loaded& main = loaded(v);
        c.resident = main.resident;
        Out out{plan_, scratch_, v.id(), true};
        if (group < n) ni8_emit::clear_words(out, at<void>(vmax), n * l_.num_kv_heads);
        bool first = true;
        for (int64_t s = 0; s < n; s += group) {
            const int64_t s0 = r.s0 + s, held = std::min(group, n - s);
            c.num_seqs = held;
            f.vmax = at<float>(vmax, s * l_.num_kv_heads * 4);
            f.cu_q = at<int>(b_.cu_q, s0 * 4);
            f.cu_k = at<int>(b_.cu_k, s0 * 4);
            f.block_table = at<int>(b_.block_table, s0 * b_.table_stride * 4);
            f.cached_len = at<int>(b_.cached_len, s0 * 4);
            f.fresh_off = at<int>(b_.fresh_off, s0 * 4);
            const int64_t pieces = window ? walk_pieces(keys, window) : 1;
            for (int64_t i = 0; i < pieces; ++i) {
                const Piece p = window ? walk_piece(i, pieces, window) : Piece{0, 0};
                if (i) ni8_emit::clear_words(out, at<void>(vmax, s * l_.num_kv_heads * 4),
                                             held * l_.num_kv_heads);
                c.kv_lo = p.lo;
                c.kv_hi = p.hi;
                c.carry = !window ? 0 : i + 1 == pieces ? 2 : 1;
                c.phases = first ? ni8_emit::kAll : ni8_emit::kDecodeKeys | ni8_emit::kMainloop;
                first = false;
                waves(v, main, c, keys, r.r0, out);
            }
        }
        if (splits > 1) combine(r, splits, o_accum, lse_accum, sink_in_combine);
    }

    // One call's grid, in one launch or as the longest m-blocks on the wide
    // build and the rest on the narrow one.
    void waves(const Variant& v, const Loaded& main, ni8_emit::Call& c, int64_t keys, int64_t row0,
               Out& out)
    {
        const bool plannable = v.build == kPredec && v.one_sequence && l_.head_dim == 128;
        if (!plannable) return part(main, c, 0, row0, out);
        Variant wide = v;
        wide.build = kPredecWide;
        const Loaded& w = loaded(wide);
        if (!l_.prices.predec.known || !l_.wide.known)
            throw Refused("a pre-decoded build's price was not measured at boot");
        Walk walk{};
        walk.total_q = c.total_q;
        walk.gqa = c.fixed.gqa;
        walk.keys = keys;
        walk.causal = l_.causal;
        walk.window_left = l_.window_left;
        walk.kv_lo = c.kv_lo;
        walk.kv_hi = c.kv_hi;
        walk.splits = c.pool_splits ? c.pool_splits : c.splits;
        walk.tile_m = kTileM;
        walk.tile_n = kTileN;
        m_block_tiles(walk, tiles_);
        const WavePlan plan =
            choose_waves(tiles_, l_.num_kv_heads * walk.splits, l_.sms,
                         {l_.prices.predec.per_tile, l_.prices.predec.per_cta, main.resident},
                         {l_.wide.per_tile, l_.wide.per_cta, w.resident}, heap_);
        if (plan.kind == kNarrow) return part(main, c, 0, row0, out);
        out.variant = wide.id();
        part(w, c, plan.kind == kComposed ? plan.wide_m_blocks : 0, row0, out);
        out.variant = v.id();
        if (plan.kind == kComposed) {
            c.phases = ni8_emit::kMainloop;
            part(main, c, -plan.wide_m_blocks, row0, out);
        }
    }

    void part(const Loaded& on, ni8_emit::Call& c, int64_t m_blocks, int64_t row0, Out& out)
    {
        c.mb_part = m_blocks;
        ni8_emit::Call call = c;
        // Tables a build does not read are not its parameters.
        if (!(on.meta.prmt_k || on.meta.rq_k)) call.fixed.k_tab = nullptr;
        if (!(on.meta.prmt_v || on.meta.rq_v)) call.fixed.v_tab = nullptr;
        if (!on.meta.need_vmax) call.fixed.vmax = nullptr;
        ni8_emit::emit(on.meta, call, out, row0);
    }

    void combine(const Range& r, int64_t splits, Address o, Address lse, bool sink)
    {
        const int64_t rows = r.r1 - r.r0, heads = l_.num_q_heads, d = l_.head_dim;
        tkv_combine::Call c{};
        c.o_accum = at<float>(o);
        c.lse_accum = at<float>(lse);
        c.out = at<void>(b_.out, r.r0 * b_.out_stride * 2);
        c.splits = (int)splits;
        c.tokens = (int)rows;
        c.heads = (int)heads;
        c.head_dim = (int)d;
        c.o_head = d, c.o_tok = heads * d, c.o_split = rows * heads * d;
        c.lse_head = 1, c.lse_tok = heads, c.lse_split = rows * heads;
        c.out_tok = b_.out_stride, c.out_head = b_.out_head_stride;
        if (sink) {
            c.sink_tok = l_.sink == 2 ? heads : 0;
            c.sink_head = 1;
            c.sink = at<float>(b_.sink, r.r0 * c.sink_tok * 4);
        }
        c.consume = true;
        const int64_t threads = tkv_combine::threads(rows * heads, l_.sms);
        tkv_combine::emit(c, threads, [&](unsigned grid, unsigned block, size_t smem, auto... args) {
            plan_.launch(kernel_index(kCombine, threads == tkv_combine::kWideThreads, 0),
                         tkv_plan::How::kPdl, {grid, 1, 1}, {block, 1, 1}, (uint32_t)smem, args...);
        });
    }
};

// ---- at boot --------------------------------------------------------------

// The builds a step of the layer can pick, to load before the first one. Reads
// the layer's facts alone.
inline std::vector<Variant> variants(const Layer& l, bool fresh_chunks)
{
    std::vector<Variant> out;
    const bool batch = l.bounds.seqs > 1;
    for (int64_t one = batch ? 0 : 1; one <= 1; ++one) {
        out.push_back({kInLoop, one, 0});
        if (l.bounds.splits > 1) {
            out.push_back({kVerify, one, 0});
            if (fresh_chunks) out.push_back({kVerify, one, 1});
        }
        const bool bf16_chunk = fresh_chunks && !l.fresh_s8;
        for (int64_t hybrid = 0; hybrid <= (bf16_chunk ? 1 : 0); ++hybrid) {
            if (one || l.requant || (fresh_chunks && l.fresh_s8))
                out.push_back({kPredec, one, hybrid});
            if (one && l.head_dim == 128) out.push_back({kPredecWide, one, hybrid});
        }
    }
    return out;
}

// Every kernel a plan of the layer can launch, once its builds are loaded:
// Launch::kernel is Kernel's position in the full numbering (kernel_index).
struct Launchable {
    int32_t index;
    tkv_plan::Kernel kernel;
};
inline std::vector<Launchable> kernels(const Layer& l, bool fresh_chunks)
{
    std::vector<Launchable> out;
    auto add = [&](int32_t family, int32_t build, int32_t role) {
        out.push_back({Planner::kernel_index(family, build, role), {family, build, role}});
    };
    for (const Variant& v : variants(l, fresh_chunks)) {
        add(kInt8, v.id(), kNi8QuantizeQ);
        if (predecodes((int32_t)v.build))
            add(kInt8, v.id(), kNi8Predecode);
        else if (v.build != kVerify)
            add(kInt8, v.id(), kNi8Vmax);
        add(kInt8, v.id(), kNi8Prefill);
    }
    add(kCombine, 0, 0);
    add(kCombine, 1, 0);
    return out;
}

// What the longest plan of any step within the bounds takes.
inline Limits limits(const Layer& l)
{
    const Bounds& b = l.bounds;
    Limits out{};
    out.scratch = (uint64_t)scratch_bytes({b.rows, b.seqs, b.keys, b.splits, l.num_q_heads,
                                           l.num_kv_heads, l.head_dim, l.partials, l.key_bytes,
                                           l.pinned_splits, l.fixed.ring_w, l.sms,
                                           (int64_t)tkv_plan::Scratch::kAlign});

    // The narrowest piece a walk can be cut into: the reservation may hold less
    // than the window asks for.
    const int64_t per = predec_key_bytes(l.num_kv_heads, l.head_dim);
    const int64_t held = std::max<int64_t>(kTileN, l.key_bytes / per / kTileN * kTileN);
    const int64_t window = l.window_keys <= 0 ? b.keys : std::min(l.window_keys, held);
    const int64_t pieces = std::max<int64_t>(1, ceil_div(b.keys + b.rows, window));
    // Per sequence: a clear, a quantiser, a side kernel and two grid parts for
    // each piece, then a clear for its group and a combine for its run.
    out.launches = b.seqs * (pieces * 5 + 2);
    return out;
}

inline void plan_step(const Layer& layer, const Step& step, const Buffers& buffers, Address scratch,
                      uint64_t scratch_bytes, Plan& plan)
{
    tkv_plan::Scratch s(scratch, scratch_bytes);
    Planner(layer, step, buffers, s, plan).run();
}

}  // namespace tkv_prefill
