// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// What an int8 prefill launches, chosen from host lengths alone: how a mixed
// step is cut into runs, which build a run takes, its KV split count, the grid
// parts of a pre-decoded launch and the pieces of a walk longer than its
// scratch. Pure functions of their arguments: no torch, no Python, no CUDA and
// no state, so the native runner and the Python launcher ask the same code.
//
// Times are estimated in IEEE doubles, and ties are decided by order: build it
// with -ffp-contract=off, or two compilers may break a tie differently.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <functional>
#include <limits>
#include <vector>

namespace tkv_prefill {

// Tile of the served builds: query rows per CTA and keys per ring stage. The
// verify build walks half the keys per stage; prices count in kTileN.
constexpr int64_t kTileM = 128;
constexpr int64_t kTileN = 64;

// -(-a // b) of Python, for any a and b > 0.
constexpr int64_t ceil_div(int64_t a, int64_t b) { return a > 0 ? (a + b - 1) / b : -(-a / b); }
constexpr int64_t floor_div(int64_t a, int64_t b) { return a >= 0 ? a / b : -ceil_div(-a, b); }

enum Build : int32_t {
    kInLoop = 0,      // decodes each key tile in the mainloop
    kVerify = 1,      // kInLoop for a split walk over a short context
    kPredec = 2,      // a side kernel decodes the keys once, ahead of the mainloop
    kPredecWide = 3,  // kPredec in the two-CTAs-per-SM layout, a grid part's build
};
constexpr bool predecodes(int32_t build) { return build == kPredec || build == kPredecWide; }

// ---- measured prices ------------------------------------------------------

struct Costs {
    double per_tile, per_cta, per_partial_row, per_launch, per_launch_tile;  // us
    int64_t known;  // 0: not measured

    double time(int64_t splits, int64_t base_ctas, int64_t key_tiles, int64_t rows,
                int64_t sms) const
    {
        const double waves = std::ceil((double)(base_ctas * splits) / (double)sms);
        const double walk = per_cta + per_tile * std::ceil((double)key_tiles / (double)splits);
        const double combine =
            splits > 1 ? per_partial_row * (double)splits * (double)rows : 0.0;
        return per_launch + per_launch_tile * (double)key_tiles + waves * walk + combine;
    }
    // Lower bound of any split count's time: a part no count changes, and what
    // each further split adds.
    double floor(int64_t base, int64_t tiles, int64_t sms) const
    {
        return per_launch + per_launch_tile * (double)tiles
               + per_tile * (double)base * (double)tiles / (double)sms;
    }
    double grow(int64_t base, int64_t rows, int64_t sms) const
    {
        return per_cta * (double)base / (double)sms + per_partial_row * (double)rows;
    }
};

struct Grid {  // of an unsplit launch
    int64_t base_ctas, key_tiles, rows, sms;
};

// The split counts a chooser may take: every count up to the walk's tiles, or
// up to a bound (0: none).
inline int64_t split_limit(int64_t tiles, int64_t max_splits)
{
    return max_splits > 0 ? std::min(tiles, max_splits) : tiles;
}

struct Fastest {
    int64_t splits;
    double us, unsplit_us;
};

inline Fastest fastest_splits(const Costs& c, const Grid& g, const Costs& unsplit,
                              int64_t max_splits)
{
    const int64_t tiles = std::max<int64_t>(1, g.key_tiles), base = std::max<int64_t>(1, g.base_ctas);
    const int64_t sms = std::max<int64_t>(1, g.sms), limit = split_limit(tiles, max_splits);
    const double t1 = unsplit.time(1, base, tiles, g.rows, sms);
    Fastest best{1, t1, t1};
    const double floor = c.floor(base, tiles, sms), grow = c.grow(base, g.rows, sms);
    for (int64_t s = 2; s <= limit; ++s) {
        if (floor + (double)s * grow >= best.us) break;
        const double t = c.time(s, base, tiles, g.rows, sms);
        if (t < best.us) best = {s, t, t1};
    }
    return best;
}

// The most splits whose time is within `budget` of the fastest count's: more
// splits quantise P on a finer grid.
inline int64_t fidelity_splits(const Costs& c, const Grid& g, double budget, const Costs& unsplit,
                               int64_t max_splits)
{
    const Fastest fast = fastest_splits(c, g, unsplit, max_splits);
    if (budget <= 0) return fast.splits;
    const int64_t tiles = std::max<int64_t>(1, g.key_tiles), base = std::max<int64_t>(1, g.base_ctas);
    const int64_t sms = std::max<int64_t>(1, g.sms), limit = split_limit(tiles, max_splits);
    const double cap = (1.0 + budget) * fast.us;
    const double floor = c.floor(base, tiles, sms), grow = c.grow(base, g.rows, sms);
    int64_t best = fast.splits;
    for (int64_t s = fast.splits + 1; s <= limit; ++s) {
        if (floor + (double)s * grow > cap) break;
        if (c.time(s, base, tiles, g.rows, sms) <= cap) best = s;
    }
    return best;
}

// Where a split launch of one sequence is faster decoding in the mainloop: up
// to m_blocks[i] m-blocks per KV head from keys[i] keys on, ascending.
constexpr int kRungs = 5;
struct Crossover {
    int64_t keys[kRungs], m_blocks[kRungs];
    int64_t rungs;  // 0: never in the mainloop
    int64_t known;  // 0: not measured

    bool in_loop(int64_t m_blocks_, int64_t keys_) const
    {
        if (rungs <= 0) return false;
        int64_t at = 0;
        for (int64_t i = 0; i < rungs; ++i)
            if (keys[i] <= keys_) at = i;
        return m_blocks_ <= m_blocks[at];
    }
};

struct Prices {
    Costs in_loop, predec;
    Crossover crossover;
};

// A price the choice needs and was not given.
enum Missing : int32_t {
    kNothing = 0,
    kInLoopCosts = 1,
    kPredecCosts = 2,
    kCrossover = 3,
};

// ---- the build of one launch ----------------------------------------------

// The measured thresholds. A race that measures one passes its own copy.
struct PrefixCell {
    int64_t head_dim, k_bits, v_bits, rows, prefix;
};
struct Rules {
    // Fewest query rows every sequence of a batch has for the batch to
    // pre-decode: at head_dim 256, and at any other width.
    int64_t batch_rows_256 = 256, batch_rows = 512;
    // Fewest query rows of a sequence that is cut out of a mixed step into a
    // launch of its own, and fewest keys it reads. The cut costs a second chain
    // of launches; it buys the chunk a build and a split that the shortest
    // sequence of the batch would deny it.
    int64_t cut_rows = 2048, cut_keys = 4096;
    // The same on a step whose chunks are attended before they are stored, at
    // any number of keys: there one launch would attend them on the bf16 path.
    int64_t cut_rows_fresh_256 = 512, cut_rows_fresh = 2048;
    // When a mixed step's one-token rows go to the decode kernel. It reads keys
    // faster than the prefill launch, but issues a call of its own: a run is
    // routed where the step's device work hides that, by its own keys or by the
    // chunks beside it. Work is keys (or causal pairs) x KV heads x head width.
    int64_t route_work = int64_t(1) << 27;
    int64_t route_work_beside_chunks = int64_t(1) << 25;
    int64_t route_chunk_work = int64_t(1) << 30;
    // Fewer rows that suffice at these widths over a cached prefix: it is
    // decoded once for every m-block of its sequence, so it repays a short chunk.
    PrefixCell cells[12] = {
        {128, 8, 8, 384, 1024}, {128, 7, 7, 384, 1024}, {128, 6, 6, 384, 1024},
        {256, 8, 8, 128, 2048}, {256, 7, 7, 128, 2048}, {256, 6, 6, 128, 2048},
        {256, 8, 4, 128, 2048}, {256, 4, 8, 128, 2048}, {256, 6, 4, 192, 2048},
    };

    int64_t min_batch_rows(int64_t head_dim) const
    {
        return head_dim == 256 ? batch_rows_256 : batch_rows;
    }
};

// Longest KV extent at which the verify build wins.
constexpr int64_t kVerifyMaxKeys = 2048;

struct Batch {
    int64_t num_seqs;
    int64_t min_rows;    // the fewest query rows of a sequence; 0: unknown
    int64_t min_prefix;  // the shortest cached prefix
    int64_t requant;     // the batch gains from pre-decoding: a row-requantized
                         // side, or a chunk quantised with the keys
    int64_t head_dim, k_bits, v_bits;
};

inline bool batch_predecodes(const Batch& b, const Rules& r)
{
    if (!b.requant) return false;
    if (b.min_rows >= r.min_batch_rows(b.head_dim)) return true;
    for (const PrefixCell& c : r.cells)
        if (c.head_dim == b.head_dim && c.k_bits == b.k_bits && c.v_bits == b.v_bits)
            return b.min_rows >= c.rows && b.min_prefix >= c.prefix;
    return false;
}

inline Build served_build(int64_t num_splits, int64_t max_keys, const Batch& b, const Rules& r)
{
    if (num_splits > 1 && max_keys <= kVerifyMaxKeys) return kVerify;
    if (num_splits == 1 && (b.num_seqs == 1 || (b.num_seqs > 1 && batch_predecodes(b, r))))
        return kPredec;
    return kInLoop;
}

constexpr Build in_loop_of(Build b) { return predecodes(b) ? kInLoop : b; }

// Keys the longest sequence of a launch can walk: a sliding layer's rows read
// at most the window ending at each row, whatever the bound.
inline int64_t walk_keys(int64_t max_keys, int64_t total_q, int64_t window_left)
{
    return window_left < 0 ? max_keys : std::min(max_keys, window_left + total_q);
}

// ---- its split count ------------------------------------------------------

// M-blocks per KV head of the grid. One sequence has a grid axis of its own;
// in a batch the flat index leaves up to num_seqs - 1 slots without an owner.
inline int64_t grid_m_blocks(int64_t total_q, int64_t num_seqs, int64_t gqa)
{
    const int64_t batch = std::max<int64_t>(1, num_seqs), blocks = ceil_div(total_q * gqa, kTileM);
    return batch <= 1 ? blocks : blocks + batch - 1;
}

// Those of them that walk keys, for even sequences.
inline int64_t priced_m_blocks(int64_t total_q, int64_t num_seqs, int64_t gqa)
{
    const int64_t batch = std::max<int64_t>(1, num_seqs);
    const int64_t even = batch * ceil_div(ceil_div(total_q, batch) * gqa, kTileM);
    return std::min(even, grid_m_blocks(total_q, batch, gqa));
}

// Fewest splits of a batched walk: no CTA accumulates more keys than a piece
// of a pre-decoded walk does. One sequence is bounded by its pieces.
inline int64_t split_floor(int64_t keys, int64_t num_seqs, int64_t window_keys)
{
    if (num_seqs <= 1 || window_keys <= 0) return 1;
    return std::max<int64_t>(1, ceil_div(keys, window_keys));
}

struct SplitPlan {
    int64_t splits;
    Build build;
    Missing missing;
};

// The split count and build of a grid whose unsplit launch takes `unsplit`.
// `predec_fits`: the pre-decode scratch holds the whole walk, which a split
// launch cannot take in pieces.
inline SplitPlan plan_splits(const Grid& g, int64_t num_kv_heads, Build unsplit, bool predec_fits,
                             const Prices& p, double budget, int64_t max_splits)
{
    if (!predecodes(unsplit)) {
        if (!p.in_loop.known) return {0, unsplit, kInLoopCosts};
        return {fidelity_splits(p.in_loop, g, budget, p.in_loop, max_splits), unsplit, kNothing};
    }
    int64_t n = 1;
    if (predec_fits) {
        if (!p.predec.known) return {0, unsplit, kPredecCosts};
        n = fidelity_splits(p.predec, g, budget, p.predec, max_splits);
        if (!p.crossover.known) return {0, unsplit, kCrossover};
        const int64_t blocks = std::max<int64_t>(1, g.base_ctas / std::max<int64_t>(1, num_kv_heads));
        if (!p.crossover.in_loop(blocks, g.key_tiles * kTileN)) return {n, unsplit, kNothing};
    }
    if (!p.in_loop.known) return {0, unsplit, kInLoopCosts};
    const int64_t m = fidelity_splits(p.in_loop, g, budget, p.in_loop, max_splits);
    return m > 1 ? SplitPlan{m, kInLoop, kNothing} : SplitPlan{n, unsplit, kNothing};
}

struct SplitAsk {
    Batch batch;
    int64_t total_q, num_q_heads, num_kv_heads;
    int64_t max_keys, window_left;  // window_left < 0: none
    int64_t sms;
    int64_t in_loop;      // the run's launch does not pre-decode
    int64_t max_splits;   // what the partials' scratch holds; 0: no bound
    int64_t predec_fits;
    int64_t window_keys;  // keys of a pre-decoded walk's piece; 0: unbounded
    double budget;
};

struct SplitChoice {
    int64_t splits;
    int64_t build;
    int64_t missing;
    int64_t keys, split_floor;
    Grid grid;
};

inline SplitChoice choose_splits(const SplitAsk& a, const Prices& p, const Rules& r)
{
    const int64_t gqa = std::max<int64_t>(1, a.num_q_heads / std::max<int64_t>(1, a.num_kv_heads));
    const int64_t batch = std::max<int64_t>(1, a.batch.num_seqs);
    Batch b = a.batch;
    b.num_seqs = batch;
    Build served = served_build(1, a.max_keys, b, r);
    if (a.in_loop) served = in_loop_of(served);
    const bool batch_predec = batch > 1 && predecodes(served);
    // Admitted by a prefix cell alone. Its short chunks leave the unsplit grid
    // thinner than the prices were measured on, so it keeps a split.
    const bool by_cell = batch_predec && b.min_rows < r.min_batch_rows(b.head_dim);
    // A batch is priced in-loop, and keeps that build on a split.
    const Build unsplit = batch_predec ? kInLoop : served;

    SplitChoice out{};
    out.keys = walk_keys(a.max_keys, a.total_q, a.window_left);
    out.grid = {priced_m_blocks(a.total_q, batch, gqa) * a.num_kv_heads,
                ceil_div(out.keys, kTileN), a.total_q, a.sms};
    out.split_floor = split_floor(out.keys, batch, a.window_keys);
    const SplitPlan plan = plan_splits(out.grid, a.num_kv_heads, unsplit, a.predec_fits != 0, p,
                                       a.budget, a.max_splits);
    if (plan.missing) {
        out.missing = plan.missing;
        return out;
    }
    int64_t n = plan.splits;
    Build build = plan.build;
    auto time = [&](const Costs& c, int64_t splits) {
        return c.time(splits, out.grid.base_ctas, out.grid.key_tiles, out.grid.rows, out.grid.sms);
    };
    if (n < out.split_floor && !(batch_predec && n == 1)) {
        // Of the floor and the count above it, which may land the grid on whole
        // waves where the floor leaves a part wave, the faster; ties to fewer.
        if (!p.in_loop.known) {
            out.missing = kInLoopCosts;
            return out;
        }
        build = in_loop_of(unsplit);
        int64_t lo = out.split_floor, hi = lo + 1;
        if (a.max_splits > 0) {
            lo = std::min(lo, a.max_splits);
            hi = std::min(hi, a.max_splits);
        }
        n = time(p.in_loop, hi) < time(p.in_loop, lo) ? hi : lo;
    }
    if (batch_predec && n > 1 && !by_cell) {
        if (!p.predec.known) {
            out.missing = kPredecCosts;
            return out;
        }
        if (time(p.predec, 1) <= time(p.in_loop, n)) n = 1;
    }
    if (batch_predec && n == 1) build = served;
    out.splits = n;
    out.build = build;
    return out;
}

// Partials a pooled launch of `splits` CTAs per slot reserves: one sequence of
// a skewed batch may take most of the pool, but never more than a wave.
constexpr int64_t kMaxVerifySplits = 64;
inline int64_t pooled_partials(int64_t splits, int64_t num_seqs, int64_t num_kv_heads, int64_t sms)
{
    splits = std::max<int64_t>(1, splits);
    if (splits == 1 || num_seqs <= 1) return splits;
    const int64_t wave = sms / std::max<int64_t>(1, num_kv_heads);
    return std::max(splits, std::min({splits * num_seqs, wave, kMaxVerifySplits}));
}

// What the longest plan of any step of a layer takes of its scratch.
struct ScratchAsk {
    int64_t rows, seqs, keys, splits;  // of the longest step; the most splits a caller asks for
    int64_t num_q_heads, num_kv_heads, head_dim;
    int64_t partials, key_bytes;  // what the choices are made for
    int64_t pinned_splits, ring_w, sms;
    int64_t align;  // each buffer is rounded up to it
};
inline int64_t scratch_bytes(const ScratchAsk& a)
{
    const int64_t cells = a.rows * a.num_q_heads, gqa = a.num_q_heads / a.num_kv_heads;
    const int64_t pooled = pooled_partials(std::max(a.splits, a.pinned_splits), a.seqs,
                                           a.num_kv_heads, a.sms);
    const int64_t slots = grid_m_blocks(a.rows, a.seqs, gqa) + 1;
    // A pooled launch's own count is chosen under the arena's bound; the map
    // holds at most kMaxVerifySplits of them a slot.
    const int64_t map = slots * std::max(pooled, kMaxVerifySplits) * 4 * 4;
    const int64_t takes[] = {cells * a.head_dim, cells * 4,
                             a.seqs * a.num_kv_heads * 4, a.partials * 4,
                             a.partials / a.head_dim * 4, a.key_bytes, cells * 4, map,
                             a.seqs * a.ring_w * 4};
    int64_t out = 0;
    for (int64_t t : takes) out += t + a.align;
    return out;
}

// ---- the runs of a mixed step ---------------------------------------------

struct Run {
    int64_t s0, s1;
    int64_t flag;
};

template <typename Flag>
inline void runs_of(int64_t n, Flag flag, std::vector<Run>& out)
{
    out.clear();
    bool any = false, all = true;
    for (int64_t i = 0; i < n; ++i) {
        const bool f = flag(i);
        any |= f;
        all &= f;
        if (!out.empty() && (out.back().flag != 0) == f)
            out.back().s1 = i + 1;
        else
            out.push_back({i, i + 1, f ? 1 : 0});
    }
    if (all || !any) out.clear();  // one launch
}

// Runs of the sequences that are cut out (flag 1) and the rest; empty: one
// launch serves the step.
inline void mixed_runs(const int64_t* q_lens, const int64_t* kv_lens, int64_t n, int64_t min_rows,
                       int64_t fresh_head_dim, const Rules& r, std::vector<Run>& out)
{
    out.clear();
    if (n < 2) return;
    const bool fresh = fresh_head_dim >= 0;
    const int64_t rows = std::max(
        min_rows, !fresh ? r.cut_rows : fresh_head_dim == 256 ? r.cut_rows_fresh_256 : r.cut_rows_fresh);
    const int64_t keys = fresh ? 0 : r.cut_keys;
    runs_of(n, [&](int64_t i) { return q_lens[i] >= rows && kv_lens[i] >= keys; }, out);
}

// Runs of one-token rows (flag 1) and the rest; empty: they stay in the prefill.
inline void decode_runs(const int64_t* q_lens, const int64_t* kv_lens, int64_t n, int64_t key_width,
                        const Rules& rules, std::vector<Run>& out)
{
    out.clear();
    if (n < 2) return;
    runs_of(n, [&](int64_t i) { return q_lens[i] == 1; }, out);
    int64_t pairs = 0;
    for (const Run& r : out)
        for (int64_t i = r.s0; i < r.s1 && !r.flag; ++i)
            pairs += q_lens[i] * kv_lens[i] - q_lens[i] * (q_lens[i] - 1) / 2;
    const bool beside_chunks = pairs * key_width >= rules.route_chunk_work;
    for (const Run& r : out) {
        if (!r.flag) continue;
        int64_t work = 0;
        for (int64_t i = r.s0; i < r.s1; ++i) work += kv_lens[i];
        work *= key_width;
        if (work >= rules.route_work) continue;
        if (beside_chunks && work >= rules.route_work_beside_chunks) continue;
        out.clear();
        return;
    }
}

inline int64_t min_prefix(const int64_t* q_lens, const int64_t* kv_lens, int64_t s0, int64_t s1)
{
    if (s1 <= s0) return 0;
    int64_t least = std::numeric_limits<int64_t>::max();
    for (int64_t i = s0; i < s1; ++i) least = std::min(least, kv_lens[i] - q_lens[i]);
    return std::max<int64_t>(0, least);
}

// ---- the scratch of a pre-decoded walk ------------------------------------

constexpr int64_t kWindowKeys = 32768;  // a piece's keys unless the caller states them

inline int64_t tile_keys(int64_t keys) { return ceil_div(std::max<int64_t>(1, keys), kTileN) * kTileN; }
// An s8 K row, an s8 V row and two fp32 norms per KV head.
constexpr int64_t predec_key_bytes(int64_t num_kv_heads, int64_t head_dim)
{
    return num_kv_heads * (2 * head_dim + 12);
}

struct WalkAsk {
    int64_t keys, batch, key_bytes;
    int64_t window;         // keys of a piece; 0: unbounded
    int64_t pieceable, groupable;
    int64_t extra_bytes;    // ride behind the keys when they fit
    int64_t capacity;       // scratch bytes; < 0: not reserved, ask for what is needed
    int64_t widened_window; // the piece the scratch was reserved for, 0: as `window`
};

struct WalkPlan {
    int64_t window;  // keys per piece; 0: one piece
    int64_t group;   // sequences per launch
    int64_t bytes;   // of scratch; 0: none holds it, take the in-loop build
    int64_t wanted;  // bytes that would have held the batch's whole walk
};

inline WalkPlan plan_walk(const WalkAsk& a)
{
    const int64_t batch = std::max<int64_t>(1, a.batch), keys = std::max<int64_t>(1, a.keys);
    const int64_t per = a.key_bytes, whole = tile_keys(keys);
    const int64_t extra = (std::max<int64_t>(0, a.extra_bytes) + 15) / 16 * 16;
    const int64_t full = batch * whole * per + extra;
    int64_t w = a.pieceable ? a.window : 0;
    if (a.capacity < 0) {
        const int64_t slab = w <= 0 || keys <= w ? whole : w;
        return {slab == whole ? 0 : w, batch, batch * slab * per + extra, full};
    }
    int64_t slab;
    if (w <= 0) {
        slab = a.capacity >= whole * per ? whole : 0;
    } else {
        const int64_t held = a.capacity / per / kTileN * kTileN;
        if (held <= 0) return {0, batch, 0, full};
        w = std::min(std::max(w, a.widened_window), held);
        slab = keys <= w ? whole : w;
    }
    int64_t group = 0;
    if (slab && a.groupable)
        group = std::min(batch, a.capacity / (slab * per));
    else if (slab && a.capacity >= batch * slab * per)
        group = batch;
    if (group <= 0) return {0, batch, 0, full};
    const int64_t end = group * slab * per;
    return {slab == whole ? 0 : w, group, end + extra <= a.capacity ? end + extra : end, full};
}

struct Piece {
    int64_t lo, hi;  // keys [lo, hi); hi 0: to the end
};
inline int64_t walk_pieces(int64_t keys, int64_t window)
{
    return std::max<int64_t>(1, ceil_div(keys, window));
}
inline Piece walk_piece(int64_t i, int64_t pieces, int64_t window)
{
    return {i * window, i + 1 < pieces ? (i + 1) * window : 0};
}

// ---- the grid parts of a pre-decoded launch of one sequence ----------------

enum WaveKind : int32_t { kNarrow = 0, kWide = 1, kComposed = 2 };

struct WaveCosts {
    double per_tile, per_cta;
    int64_t ctas_per_sm;
};

struct WavePlan {
    int64_t kind;
    int64_t wide_m_blocks;  // kComposed: the longest m-blocks, which run first
    double us[3];           // by WaveKind; < 0: not a candidate
};

struct Walk {
    int64_t total_q, gqa, keys, causal, window_left, kv_lo, kv_hi, splits;
    int64_t tile_m, tile_n;
};

// Key tiles a CTA of each m-block walks, in the order the grid hands them out:
// the last rows of a causal sequence, whose walk is the longest, first.
inline void m_block_tiles(const Walk& a, std::vector<int64_t>& out)
{
    const int64_t q0 = a.keys - a.total_q, m = ceil_div(a.total_q * a.gqa, a.tile_m);
    const int64_t end = a.kv_hi > 0 ? a.kv_hi : a.keys;
    out.clear();
    for (int64_t fm = 0; fm < m; ++fm) {
        const int64_t r0 = (m - 1 - fm) * a.tile_m, first = r0 / a.gqa;
        const int64_t last = std::min(a.total_q, ceil_div(r0 + a.tile_m, a.gqa));
        const int64_t hi = std::min(end, a.causal ? q0 + last : a.keys);
        int64_t lo = a.kv_lo;
        if (a.window_left >= 0) lo = std::max(lo, q0 + first - a.window_left);
        const int64_t tiles =
            std::max<int64_t>(0, ceil_div(hi, a.tile_n) - std::max<int64_t>(0, lo) / a.tile_n);
        out.push_back(ceil_div(tiles, std::max<int64_t>(1, a.splits)));
    }
}

// When the last of the CTAs of m-blocks [first, last) ends: the card hands
// them out in order to whichever slot frees first.
inline double makespan(const std::vector<int64_t>& tiles, size_t first, size_t last,
                       int64_t per_block, int64_t sms, const WaveCosts& c, std::vector<double>& heap)
{
    if (first >= last) return 0.0;
    heap.assign((size_t)std::max<int64_t>(1, sms * std::max<int64_t>(1, c.ctas_per_sm)), 0.0);
    const auto later = std::greater<double>();
    double end = 0.0;
    for (size_t m = first; m < last; ++m) {
        const double cost = c.per_cta + c.per_tile * (double)std::max<int64_t>(0, tiles[m]);
        for (int64_t i = 0; i < std::max<int64_t>(1, per_block); ++i) {
            std::pop_heap(heap.begin(), heap.end(), later);
            heap.back() += cost;
            end = std::max(end, heap.back());
            std::push_heap(heap.begin(), heap.end(), later);
        }
    }
    return end;
}

// The most m-blocks that are whole waves of the wide build; 0 when that is
// none of them, or all.
inline int64_t composed_wide_m_blocks(int64_t m_blocks, int64_t per_block, int64_t wide_slots)
{
    const int64_t per = std::max<int64_t>(1, per_block), slots = std::max<int64_t>(1, wide_slots);
    const int64_t f = m_blocks * per / slots * slots / per;
    return f > 0 && f < m_blocks ? f : 0;
}

// The wide build runs only in whole waves: a part-empty last wave leaves its
// SMs one CTA, half the rows its price assumes.
inline WavePlan choose_waves(const std::vector<int64_t>& tiles, int64_t per_block, int64_t sms,
                             const WaveCosts& narrow, const WaveCosts& wide,
                             std::vector<double>& heap)
{
    const int64_t m = (int64_t)tiles.size(), per = std::max<int64_t>(1, per_block);
    const int64_t slots = sms * std::max<int64_t>(1, wide.ctas_per_sm);
    WavePlan out{kNarrow, 0, {makespan(tiles, 0, tiles.size(), per, sms, narrow, heap), -1, -1}};
    double best = out.us[kNarrow];
    if (m * per % slots == 0) {
        out.us[kWide] = makespan(tiles, 0, tiles.size(), per, sms, wide, heap);
        if (out.us[kWide] < best) {
            best = out.us[kWide];
            out.kind = kWide;
        }
    }
    if (const int64_t f = composed_wide_m_blocks(m, per, slots)) {
        out.us[kComposed] = makespan(tiles, 0, (size_t)f, per, sms, wide, heap)
                            + makespan(tiles, (size_t)f, tiles.size(), per, sms, narrow, heap)
                            + narrow.per_cta;
        if (out.us[kComposed] < best) {
            out.kind = kComposed;
            out.wide_m_blocks = f;
        }
    }
    return out;
}

// ---- the block-sparse walk ------------------------------------------------

struct SparseAsk {
    int64_t total_q, num_q_heads, num_kv_heads;
    int64_t walk_keys;  // keys of the blocks a row selects
    int64_t sms, tile_m, tile_n, ctas_per_sm;
    int64_t max_splits, max_keys;
};

// Splits that pack a grid into fuller waves, where the gain exceeds what the
// partials' write and combine cost; a short context never repays them.
inline int64_t choose_sparse_splits(const SparseAsk& a)
{
    if (a.sms <= 0 || a.total_q <= 0 || a.num_kv_heads <= 0 || a.num_q_heads <= 0) return 1;
    if (a.max_keys > 0 && a.max_keys <= 8192) return 1;
    const int64_t gqa = std::max<int64_t>(1, a.num_q_heads / a.num_kv_heads);
    const int64_t base = ceil_div(a.total_q * gqa, a.tile_m) * a.num_kv_heads;
    const int64_t slots = std::max<int64_t>(1, a.sms * std::max<int64_t>(1, a.ctas_per_sm));
    if (a.walk_keys < 4 * a.tile_n) return 1;
    const int64_t waves = ceil_div(base, slots);
    int64_t best = 1;
    double best_cost = (double)waves;
    const int64_t cap = std::min(std::max<int64_t>(1, a.max_splits),
                                 std::max<int64_t>(1, a.walk_keys / (2 * a.tile_n)));
    for (int64_t s = 2; s <= cap; ++s) {
        const double cost = (double)ceil_div(base * s, slots) / (double)s
                            + 0.035 * (double)waves * (double)(s - 1);
        if (cost < best_cost) {
            best_cost = cost;
            best = s;
        }
    }
    return best_cost < (double)waves * 0.96 ? best : 1;
}

}  // namespace tkv_prefill
