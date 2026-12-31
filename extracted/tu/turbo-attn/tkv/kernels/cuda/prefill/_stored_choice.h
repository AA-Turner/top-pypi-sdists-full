// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// How the bf16 prefill reads a step's keys, chosen from host lengths and prices
// measured on the card: where each work group gets them, into how many parts
// its walk is cut, and in which pieces keys are decoded that the scratch does
// not hold at once. Pure functions: no torch, no Python, no CUDA, no state.
//
// A time is estimated from every group's real walk, on the SM the card gives
// it: a group is slower beside a second one, so a long walk's time depends on
// what shares its SM. IEEE doubles, ties to the earlier candidate: build it
// with -ffp-contract=off (_prefill_choice.h).
#pragma once

#include <algorithm>
#include <cstdint>
#include <vector>

namespace tkv_stored {

constexpr int64_t kRows = 64;      // query head rows of a work group
constexpr int64_t kKeyBlock = 64;  // a sequence is cut into pieces at whole ones
constexpr int64_t kMaxSplits = 16;
// A step of a few rows, as a draft's verify is, has too few groups for a card's
// SMs in kMaxSplits parts. It may be cut further while its partials hold no
// more part rows than these, and into any count: a power of two seldom gives
// every SM as many groups as the next.
constexpr int64_t kFewRowsSplits = 128, kFewPartRows = 1024;
// Such counts are offered for up to this many groups to an SM.
constexpr int64_t kMostEven = 4;

enum Form : int64_t {
    kOwn = 0,     // nothing is stored yet: the kernel over plain keys reads the step's own
    kOnce = 1,    // a launch of its own decodes every key, then the kernel over plain keys
    kInLoop = 2,  // each group decodes the tiles it walks; takes no scratch
};

struct Price {
    double launch;  // us of a launch, whatever its grid
    double alone;   // us a key tile takes a group that has its SM to itself
    double shared;  // and with a second group on the SM
    double start;   // of a group, in key tiles
    double empty;   // of a group whose part holds none of its keys, in key tiles
    int64_t slots;  // groups to an SM: 1 or 2
    int64_t known;  // 0: not measured
};

constexpr int64_t kMergePoints = 4;

struct Prices {
    Price plain, in_loop;
    double merge_launch, merge_row;    // of a merge, by token row, were every part but one empty
    double merge_live[kMergePoints];   // us more for 1, 2, .. times `merge_step` part rows that are not
    double merge_step;                 // measured, since a merge is slower once they outgrow the card's cache
    double decode_launch, decode_key;  // of decoding, by key rounded up to a block
};

struct Ask {
    int64_t seqs, num_q_heads, num_kv_heads;
    int64_t key_tile;     // keys to a tile
    int64_t window_left;  // < 0: none
    int64_t causal;
    int64_t sms;
    int64_t all_own;
    int64_t whole;      // the launch can be neither cut into parts nor into pieces
    int64_t room_keys;  // keys the decode scratch holds
    int64_t room_rows;  // parts x token rows the partials' scratch holds; < 0: no bound
    int64_t pinned;     // parts someone fixed; 0: nobody
};

struct Choice {
    int64_t form, splits, pieces;
    int64_t parts;  // partials held at a time; 0: the launch writes its output
    double us;
};

struct Piece {
    int64_t first, count;  // keys, counted over the sequences
};

inline int64_t up(int64_t a, int64_t b) { return a > 0 ? (a + b - 1) / b : 0; }

// The step's keys in pieces of at most `room`, each sequence cut at whole blocks of its own keys.
inline void pieces_of(const int64_t* keys, int64_t seqs, int64_t room, std::vector<Piece>& out)
{
    out.clear();
    room = room / kKeyBlock * kKeyBlock;
    if (room <= 0) return;
    Piece at{0, 0};
    for (int64_t b = 0; b < seqs; ++b) {
        for (int64_t left = keys[b]; left > 0;) {
            const int64_t free = (room - at.count) / kKeyBlock * kKeyBlock;
            const int64_t take = std::min(left, free);
            if (take > 0) {
                at.count += take;
                left -= take;
            }
            if (left > 0) {
                out.push_back(at);
                at = {at.first + at.count, 0};
            }
        }
    }
    if (at.count > 0) out.push_back(at);
}

constexpr int64_t kNoGroup = -1;  // tiles of a place in the grid without rows: its block returns at once

struct Groups {  // `count` consecutive ones that walk `tiles`
    int64_t tiles, count;
};

// Every group of a launch over `piece` in `splits` parts, in the order they start.
inline void groups_of(const Ask& a, const int64_t* rows, const int64_t* keys, const Piece& piece,
                      int64_t splits, std::vector<Groups>& out)
{
    out.clear();
    const int64_t gqa = std::max<int64_t>(1, a.num_q_heads / std::max<int64_t>(1, a.num_kv_heads));
    const auto add = [&](int64_t tiles, int64_t count) {
        if (!out.empty() && out.back().tiles == tiles)
            out.back().count += count;
        else if (count > 0)
            out.push_back({tiles, count});
    };
    for (int64_t s = 0; s < splits; ++s) {
        int64_t before = 0, rows_before = 0;
        for (int64_t b = 0; b < a.seqs; before += keys[b], rows_before += rows[b], ++b) {
            const int64_t past = keys[b] - rows[b], head_rows = rows[b] * gqa;
            for (int64_t m = up(head_rows, kRows) - 1; m >= 0; --m) {
                const int64_t last = std::min((m + 1) * kRows, head_rows) - 1;
                int64_t end = up(a.causal ? past + last / gqa + 1 : keys[b], a.key_tile), begin = 0;
                if (a.window_left >= 0)
                    begin = std::max<int64_t>(0, past + m * kRows / gqa - a.window_left) / a.key_tile;
                if (piece.count > 0) {
                    const int64_t from = piece.first - before, to = from + piece.count;
                    begin = std::max(begin, std::max<int64_t>(0, from) / a.key_tile);
                    end = std::min(end, up(to, a.key_tile));
                }
                const int64_t part = up(end - begin, splits), at = begin + s * part;
                const int64_t tiles = std::max<int64_t>(0, std::min(at + part, end) - at);
                add(tiles, a.num_kv_heads);
            }
            // The grid gives a sequence the blocks its rows could take wherever they start.
            const int64_t given = (rows_before + rows[b]) * gqa / kRows + 1 - rows_before * gqa / kRows;
            add(kNoGroup, (given - up(head_rows, kRows)) * a.num_kv_heads);
        }
    }
}

// Work groups of one part.
inline int64_t blocks_of(const Ask& a, const int64_t* rows)
{
    const int64_t gqa = std::max<int64_t>(1, a.num_q_heads / std::max<int64_t>(1, a.num_kv_heads));
    int64_t blocks = 0;
    for (int64_t b = 0; b < a.seqs; ++b) blocks += up(rows[b] * gqa, kRows);
    return std::max<int64_t>(1, blocks * a.num_kv_heads);
}

// Part rows of a launch that hold something.
inline double live_rows(const Ask& a, const std::vector<Groups>& groups)
{
    int64_t held = 0;
    for (const Groups& g : groups)
        if (g.tiles > 0) held += g.count;
    const int64_t gqa = std::max<int64_t>(1, a.num_q_heads / std::max<int64_t>(1, a.num_kv_heads));
    return (double)(held * kRows) / (double)(gqa * std::max<int64_t>(1, a.num_kv_heads));
}

// A merge of `rows` token rows of which the parts hold `live` in all.
inline double merge_us(const Prices& p, double rows, double live)
{
    const double at = p.merge_step > 0 ? live / p.merge_step : 0;
    const int64_t below = std::min<int64_t>((int64_t)at, kMergePoints);
    double more;
    if (below == kMergePoints) {
        more = p.merge_live[kMergePoints - 1] * at / (double)kMergePoints;
    } else {
        const double lo = below > 0 ? p.merge_live[below - 1] : 0;
        more = lo + (p.merge_live[below] - lo) * (at - (double)below);
    }
    return p.merge_launch + p.merge_row * rows + more;
}

inline double work_of(const Price& p, const Groups& g)
{
    return g.tiles > 0 ? (double)g.tiles + p.start : g.tiles == 0 ? p.empty : 0;
}

// Which blocks of a launch an SM starts with where two fit: one block goes to
// every SM and then a second, except that every two blocks beyond the slots let
// one more SM, from the first on, take two neighbours, once that is two SMs or
// more. CUDA promises no order: this is what cards were seen to do
// (test_block_placement_gpu.py), and only the time priced here rests on it,
// never a result.
struct FirstRound {
    int64_t blocks, near, far;  // in all; SMs that get neighbours; and the others

    FirstRound(int64_t total, int64_t sms)
        : blocks(std::min(total, 2 * sms)), near(neighbours(total, sms)), far(sms - near)
    {
    }
    static int64_t neighbours(int64_t total, int64_t sms)
    {
        const int64_t pairs = (total - 2 * sms) / 2;
        return pairs < 2 ? 0 : std::min(sms, pairs);
    }
    // The first and second block of an SM, or -1.
    int64_t block(int64_t sm, int64_t slot) const
    {
        const int64_t at = sm < near ? 2 * sm + slot : near + sm + slot * far;
        return at < blocks ? at : -1;
    }
};

struct Sms {  // `count` SMs of which a slot is free `at`, when a second group has `left` to do; 0: none
    double at, left;
    int64_t count;
};

// One launch, laid out as the card runs it: a first round, and from then on a
// slot takes the next group when it is free. `at` holds the SMs by when that
// is, equal ones together.
struct Layout {
    std::vector<Sms> at;
    std::vector<double> first;
    size_t next = 0;

    void put(const Price& p, double now, double a, double b, bool two, int64_t count)
    {
        const double lo = two ? std::min(a, b) : a, left = two ? std::max(a, b) - lo : 0;
        const double ends = now + (two ? p.shared : p.alone) * lo;
        // New ones end late, so their place is found from the back.
        size_t to = at.size();
        while (to > next && at[to - 1].at > ends) --to;
        if (to > next && at[to - 1].at == ends && at[to - 1].left == left)
            at[to - 1].count += count;
        else
            at.insert(at.begin() + (int64_t)to, {ends, left, count});
    }

    double us(const Price& p, int64_t sms, const std::vector<Groups>& groups)
    {
        const bool pairs = p.slots > 1;
        int64_t total = 0;
        for (const Groups& g : groups) total += g.count;
        const int64_t round = std::min(total, pairs ? 2 * sms : sms);
        first.clear();
        size_t g = 0;
        int64_t used = 0;  // of groups[g]
        while ((int64_t)first.size() < round) {
            const int64_t take = std::min(round - (int64_t)first.size(), groups[g].count - used);
            first.insert(first.end(), (size_t)take, work_of(p, groups[g]));
            if ((used += take) == groups[g].count) ++g, used = 0;
        }
        at.clear();
        next = 0;
        const FirstRound dealt(total, sms);
        for (int64_t sm = 0; sm < std::min(sms, round); ++sm) {
            const int64_t a = pairs ? dealt.block(sm, 0) : sm, b = pairs ? dealt.block(sm, 1) : -1;
            put(p, 0, first[a], b < 0 ? 0 : first[b], b >= 0, 1);
        }
        double last = 0;
        while (next < at.size()) {
            const Sms now = at[next++];
            last = std::max(last, now.at);
            for (int64_t left = now.count; left > 0;) {
                if (g == groups.size()) {
                    if (now.left > 0) put(p, now.at, now.left, 0, false, left);
                    break;
                }
                const double work = work_of(p, groups[g]);
                const int64_t have = groups[g].count - used;
                int64_t took, count;
                if (now.left > 0 || !pairs) {
                    took = count = std::min(left, have);
                    put(p, now.at, work, now.left, now.left > 0, count);
                } else if (have > 1) {
                    count = std::min(left, have / 2);
                    took = 2 * count;
                    put(p, now.at, work, work, true, count);
                } else {  // the last of its kind, beside the first of the next
                    took = count = 1;
                    const bool two = g + 1 < groups.size();
                    put(p, now.at, work, two ? work_of(p, groups[g + 1]) : 0, two, 1);
                    if (two) {
                        ++g, used = 0;
                    }
                }
                left -= count;
                if ((used += took) == groups[g].count) ++g, used = 0;
            }
        }
        return p.launch + last;
    }
};

// No layout of the same groups is faster than this: their work, spread evenly.
inline double least_us(const Price& p, int64_t sms, const std::vector<Groups>& groups)
{
    double work = 0;
    for (const Groups& g : groups) work += work_of(p, g) * (double)g.count;
    const double full = p.slots > 1 ? p.shared / (double)p.slots : p.alone;
    return p.launch + std::min(full, p.alone) * work / (double)sms;
}

struct Room {  // of the vectors a choice fills
    std::vector<Piece> pieces;
    std::vector<Groups> groups;
    Layout layout;
};

// What a form takes in `splits` parts, or less than 0 where it cannot run or takes `beat` or longer.
inline double time_us(const Ask& a, const Prices& p, const int64_t* rows, const int64_t* keys,
                      Form form, int64_t splits, Choice& out, Room& room, double beat = -1)
{
    const Price& price = form == kInLoop ? p.in_loop : p.plain;
    if (!price.known || (form == kOwn) != (a.all_own != 0 && form != kInLoop)) return -1;
    int64_t total = 0, step_rows = 0, longest = 0;
    for (int64_t b = 0; b < a.seqs; ++b) {
        total += keys[b], step_rows += rows[b];
        longest = std::max(longest, keys[b]);
    }
    if (splits > 1 && (a.whole || splits > up(longest, a.key_tile))) return -1;
    room.pieces.assign(1, {0, 0});
    if (form == kOnce && total > a.room_keys) {
        if (a.whole) return -1;
        pieces_of(keys, a.seqs, a.room_keys, room.pieces);
        if (room.pieces.empty()) return -1;
    }
    const int64_t pieces = (int64_t)room.pieces.size();
    // Between pieces one partial holds what the earlier ones made.
    const int64_t parts = pieces > 1 ? splits + 1 : splits > 1 ? splits : 0;
    if (a.room_rows >= 0 && parts * step_rows > a.room_rows) return -1;
    const bool usual = splits <= kMaxSplits && (splits & (splits - 1)) == 0;
    if (!usual && splits != a.pinned && parts * step_rows > kFewPartRows) return -1;
    double us = 0;
    for (const Piece& piece : room.pieces) {
        if (form == kOnce)
            us += p.decode_launch
                  + p.decode_key * (double)(up(piece.count ? piece.count : total, kKeyBlock) * kKeyBlock);
    }
    for (const Piece& piece : room.pieces) {
        groups_of(a, rows, keys, piece, splits, room.groups);
        const bool first = &piece == room.pieces.data();
        if ((first ? splits : parts) > 1)
            us += merge_us(p, (double)step_rows, live_rows(a, room.groups) + (first ? 0.0 : (double)step_rows));
        if (beat >= 0 && us + least_us(price, a.sms, room.groups) > beat) return -1;
        us += room.layout.us(price, a.sms, room.groups);
    }
    out = {form, splits, pieces, parts, us};
    return us;
}

inline Choice choose(const Ask& a, const Prices& p, const int64_t* rows, const int64_t* keys)
{
    Room room;
    Choice best{kInLoop, 1, 1, 0, -1}, at;
    const auto offer = [&](Form form, int64_t n) {
        const double us = time_us(a, p, rows, keys, form, n, at, room, best.us);
        if (us >= 0 && (best.us < 0 || us < best.us)) best = at;
    };
    if (a.pinned > 0 && !a.whole) {
        for (Form form : {kOwn, kOnce, kInLoop}) offer(form, a.pinned);
        if (best.us >= 0) return best;
    }
    for (Form form : {kOwn, kOnce, kInLoop})
        for (int64_t n = 1; n <= kFewRowsSplits; n *= 2) offer(form, n);
    const int64_t blocks = blocks_of(a, rows);
    for (Form form : {kOwn, kOnce, kInLoop})
        for (int64_t each = 1; each <= kMostEven; ++each) {
            const int64_t n = each * a.sms / blocks;
            if (n > 1 && n <= kFewRowsSplits) offer(form, n);
        }
    return best;
}

// The parts of a walk whose groups decode their own keys, for a launch a graph
// replays with these rows over any keys up to `max_keys` a sequence. A group
// finds its part on the card, and one past the keys holds nothing, so any count
// is right at any length. This one is the best over all of them: each doubling
// of the length weighs the same, and there the time over the best count's. The
// price of a launch is every count's, so it is left out.
inline int64_t replayed_splits(const Ask& ask, const Prices& prices, const int64_t* rows, int64_t max_keys)
{
    if (ask.whole || !prices.in_loop.known) return 1;
    const int64_t most = up(max_keys, ask.key_tile);
    int64_t step_rows = 0;
    for (int64_t b = 0; b < ask.seqs; ++b) step_rows += rows[b];
    const auto fits = [&](int64_t n) {
        const bool usual = n <= kMaxSplits && (n & (n - 1)) == 0;
        return n == 1
               || (n <= most && (ask.room_rows < 0 || n * step_rows <= ask.room_rows)
                   && (usual || n == ask.pinned || n * step_rows <= kFewPartRows));
    };
    if (ask.pinned > 0 && fits(ask.pinned)) return ask.pinned;
    std::vector<int64_t> counts;
    const auto offer = [&](int64_t n) {
        if (n >= 1 && n <= kFewRowsSplits && fits(n) && std::find(counts.begin(), counts.end(), n) == counts.end())
            counts.push_back(n);
    };
    for (int64_t n = 1; n <= kFewRowsSplits; n *= 2) offer(n);
    const int64_t blocks = blocks_of(ask, rows);
    for (int64_t each = 1; each <= kMostEven; ++each) offer(each * ask.sms / blocks);
    if (counts.size() == 1) return 1;
    Price price = prices.in_loop;
    price.launch = 0;
    Room room;
    std::vector<double> us(counts.size()), over(counts.size(), 0.0);
    std::vector<int64_t> keys((size_t)ask.seqs);
    for (int64_t tiles = 1;; tiles = std::min(2 * tiles, most)) {
        for (int64_t b = 0; b < ask.seqs; ++b)
            keys[(size_t)b] = std::min(max_keys, std::max(rows[b], tiles * ask.key_tile));
        double best = 0;
        for (size_t i = 0; i < counts.size(); ++i) {
            groups_of(ask, rows, keys.data(), {0, 0}, counts[i], room.groups);
            us[i] = room.layout.us(price, ask.sms, room.groups);
            if (counts[i] > 1) us[i] += merge_us(prices, (double)step_rows, live_rows(ask, room.groups));
            if (i == 0 || us[i] < best) best = us[i];
        }
        for (size_t i = 0; i < counts.size(); ++i) over[i] += best > 0 ? us[i] / best : 1;
        if (tiles >= most) break;
    }
    return counts[(size_t)(std::min_element(over.begin(), over.end()) - over.begin())];
}

struct Extent {  // the longest step of a layer, and the scratch its choices are made for
    int64_t rows, seqs, keys;  // `keys` of one sequence
    int64_t num_q_heads, num_kv_heads, head_dim, key_tile;
    int64_t room_keys, room_rows, pinned;
    int64_t align;  // of each buffer
};

// The most scratch any step within `e` takes, whatever the prices.
inline int64_t scratch_bytes(const Extent& e)
{
    const auto buffer = [&](int64_t bytes) { return up(bytes, e.align) * e.align; };
    const int64_t total = e.seqs * e.keys, held = std::min(e.room_keys, total);
    const int64_t tiles = up(e.keys, e.key_tile);
    // Between pieces one more holds what the earlier ones made.
    const int64_t more = total > e.room_keys && e.room_keys >= kKeyBlock ? 1 : 0;
    int64_t usual = 1;
    while (2 * usual <= std::min(kMaxSplits, tiles)) usual *= 2;
    const auto part_rows = [&](int64_t most) {
        const int64_t parts = std::max(most, e.pinned) + more;
        return parts > 1 ? parts * e.rows : 0;
    };
    int64_t rows = std::max(part_rows(usual), std::min(part_rows(std::min(kFewRowsSplits, tiles)), kFewPartRows));
    if (e.room_rows >= 0) rows = std::min(rows, e.room_rows);
    return 2 * buffer(held * e.num_kv_heads * e.head_dim * 2)
           + buffer(rows * e.num_q_heads * e.head_dim * 4) + buffer(rows * e.num_q_heads * 4);
}

}  // namespace tkv_stored
