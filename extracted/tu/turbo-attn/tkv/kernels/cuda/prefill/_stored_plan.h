// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// The launches of a step whose keys the bf16 prefill reads from the codec cache,
// as data (_tkv_plan.h): the form and parts _stored_choice.h picks for its host
// lengths, the decode of keys that are decoded once, and the merges of a walk in
// parts or pieces. No torch, no Python and no CUDA.
#pragma once

#include <array>
#include <atomic>
#include <cstdint>
#include <map>
#include <string>
#include <utility>
#include <vector>

#include "_stored_choice.h"
#include "_tkv_combine_emit.h"
#include "_tkv_plan.h"
#include "_turbo_attn_bf16_plan.h"

namespace tkv_stored {

// Launches whose reserved scratch was too small: for the step's keys at once,
// and for the partials of what would otherwise have been chosen
// (stored_events.py).
inline std::atomic<uint64_t> keys_beyond_scratch{0}, partials_beyond_scratch{0};

struct Planned {
    Choice choice;
    std::vector<Piece> pieces;  // more than one, or empty
    bool keys_beyond = false, partials_beyond = false;
};

// The choices of the last steps: the layers of one step ask for the same.
struct Chooser {
    Ask shape{};  // of the layer; a step adds its lengths
    Prices prices{};
    int64_t most_rows = 0;  // part rows a choice may take of a scratch without bounds

    const Planned& of(const int64_t* rows, const int64_t* keys, int64_t seqs, bool own)
    {
        for (const Entry& e : held_)
            if (e.used && e.own == own && (int64_t)e.lens.size() == 2 * seqs
                && std::equal(rows, rows + seqs, e.lens.begin())
                && std::equal(keys, keys + seqs, e.lens.begin() + seqs))
                return e.planned;
        Entry& e = held_[next_++ % held_.size()];
        e.used = false;
        e.own = own;
        e.lens.assign(rows, rows + seqs);
        e.lens.insert(e.lens.end(), keys, keys + seqs);
        Ask a = shape;
        a.seqs = seqs, a.all_own = own;
        Planned& p = e.planned;
        p = Planned{};
        p.choice = choose(a, prices, rows, keys);
        if (p.choice.pieces > 1) pieces_of(keys, seqs, a.room_keys, p.pieces);
        int64_t total = 0;
        for (int64_t b = 0; b < seqs; ++b) total += keys[b];
        p.keys_beyond = p.choice.form != kOwn && total > a.room_keys;
        if (a.room_rows >= 0 && a.room_rows < most_rows) {
            a.room_rows = most_rows;
            const Choice best = choose(a, prices, rows, keys);
            p.partials_beyond = best.form != p.choice.form || best.splits != p.choice.splits
                                || best.pieces != p.choice.pieces;
        }
        e.used = true;
        return p;
    }

    // The parts of a step that a graph replays with these rows over up to `max_keys` keys a sequence.
    int64_t replayed(const int64_t* rows, int64_t seqs, int64_t max_keys)
    {
        std::vector<int64_t> key(rows, rows + seqs);
        key.push_back(max_keys);
        const auto held = replayed_.find(key);
        if (held != replayed_.end()) return held->second;
        Ask a = shape;
        a.seqs = seqs;
        const int64_t splits = replayed_splits(a, prices, rows, max_keys);
        if (replayed_.size() >= kReplayed) replayed_.clear();
        replayed_.emplace(std::move(key), splits);
        return splits;
    }

  private:
    static constexpr size_t kReplayed = 256;
    std::map<std::vector<int64_t>, int64_t> replayed_;
    struct Entry {
        std::vector<int64_t> lens;
        bool own = false, used = false;
        Planned planned;
    };
    std::array<Entry, 8> held_;
    size_t next_ = 0;
};

struct Kernel {
    int32_t at = -1;  // index into the layer's kernels
    int threads = 0;
    uint32_t smem = 0;
};

// What stays fixed for a bound layer.
struct Layer {
    int head_dim;
    int tile_m;
    tkv_bf16::Build build;  // of `plain` and `coded` alike
    Kernel plain, coded, decode;  // over bf16 rows; over codes; codes to bf16 rows
    int32_t combine, combine_wide;
    // Everything but the step's sizes. `plain_facts` address no keys.
    Bf16Params plain_facts, coded_facts;
    tkv_plan::Address own_k = 0, own_v = 0;  // the step's rows in the codec's basis; 0: not kept
    int64_t max_rows, max_seqs, max_keys;
    int64_t sms;
};

struct Step {
    const int64_t* rows;
    const int64_t* keys;
    int64_t seqs;
    // The step's offsets of its own rows (cached_len, fresh_off) are written.
    bool own_rows;
    bool capturing;  // the launches are recorded for lengths other than these
};

// Appends the step's launches to `plan`. Returns what was chosen; null under a capture.
inline const Planned* attend(tkv_plan::Plan& plan, tkv_plan::Scratch& scratch, const Layer& l,
                             Chooser& chooser, const Step& s)
{
    using tkv_plan::Address;
    using tkv_plan::How;
    int64_t rows = 0, keys = 0, longest = 0;
    bool own = s.own_rows && l.own_k != 0;
    for (int64_t b = 0; b < s.seqs; ++b) {
        rows += s.rows[b], keys += s.keys[b];
        longest = std::max(longest, s.keys[b]);
        own &= s.rows[b] == s.keys[b];
        if (s.rows[b] > s.keys[b])
            throw tkv_plan::Refused("a sequence brings " + std::to_string(s.rows[b])
                                    + " rows and attends " + std::to_string(s.keys[b]) + " keys");
    }
    if (rows > l.max_rows || s.seqs > l.max_seqs || longest > l.max_keys)
        throw tkv_plan::Refused(std::to_string(s.seqs) + " sequences, " + std::to_string(rows)
                                + " rows, KV up to " + std::to_string(longest)
                                + " pass the layer's limit of " + std::to_string(l.max_seqs) + ", "
                                + std::to_string(l.max_rows) + " and " + std::to_string(l.max_keys));
    if (rows == 0) return nullptr;
    const auto sized = [&](Bf16Params p) {
        p.num_seqs = (int)s.seqs;
        p.q_rows_total = (int)(rows * p.num_q_heads);
        p.num_m_blocks = (int)tkv_bf16::m_blocks(rows, 0, p.gqa, (int)s.seqs, l.tile_m);
        if (!s.own_rows) {  // the stored lengths go with the rows: a kernel told them reads the rows
            p.codec.fresh_k = p.codec.fresh_v = nullptr;
            p.codec.cached_len = p.codec.fresh_off = nullptr;
        }
        return p;
    };
    const Bf16Params coded = sized(l.coded_facts);
    Bf16Params plain = sized(l.plain_facts);
    const long long hq = coded.num_q_heads, hkv = coded.num_kv_heads, d = l.head_dim;
    // Parts from `o` and `lse` on, or the step's output where those are 0.
    const auto walk = [&](const Kernel& k, Bf16Params p, int64_t splits, Address o, Address lse) {
        p.num_splits = (int)splits;
        p.o_accum = reinterpret_cast<float*>(o);
        p.lse_accum = reinterpret_cast<float*>(lse);
        const auto reads = k.at == l.coded.at ? tkv_bf16::Reads::kCodes : tkv_bf16::Reads::kRows;
        tkv_bf16::check_inputs(p, reads, l.build);
        plan.launch(k.at, How::kPlain,
                    {(uint32_t)((int64_t)p.num_m_blocks * hkv), (uint32_t)splits, 1},
                    {(uint32_t)k.threads, 1, 1}, k.smem, p);
    };
    const auto merge = [&](Address o, Address lse, int64_t parts, bool last) {
        tkv_combine::Call c{};
        c.o_accum = reinterpret_cast<const float*>(o);
        c.lse_accum = reinterpret_cast<const float*>(lse);
        c.splits = (int)parts, c.tokens = (int)rows, c.heads = (int)hq, c.head_dim = (int)d;
        c.o_split = rows * hq * d, c.o_tok = hq * d, c.o_head = d;
        c.lse_split = rows * hq, c.lse_tok = hq, c.lse_head = 1;
        if (last) {
            c.out = coded.out;
            c.out_tok = coded.out_tok_bytes / 2, c.out_head = coded.out_head_bytes / 2;
            c.consume = true;
        } else {
            c.out = reinterpret_cast<void*>(o);
            c.out_tok = hq * d, c.out_head = d;
            c.lse_out = reinterpret_cast<float*>(lse);
            c.lse_out_tok = hq, c.lse_out_head = 1;
            c.fold = true;
        }
        tkv_bf16::check_merge(c);
        const int64_t threads = tkv_combine::threads(rows * hq, l.sms);
        const int32_t at = threads == tkv_combine::kWideThreads ? l.combine_wide : l.combine;
        tkv_combine::emit(c, threads, [&](unsigned grid, unsigned block, size_t smem, auto... args) {
            plan.launch(at, How::kPlain, {grid, 1, 1}, {block, 1, 1}, (uint32_t)smem, args...);
        });
    };
    const uint64_t mark = scratch.mark();
    Address o = 0, lse = 0;
    const uint64_t part_lse = (uint64_t)(rows * hq) * sizeof(float), part_o = part_lse * d;
    const auto take_parts = [&](int64_t parts) {
        if (parts == 0) return;
        o = scratch.take(part_o * parts, "split outputs");
        lse = scratch.take(part_lse * parts, "split log-sums");
    };
    if (s.capturing) {  // the form whose launches depend on no key length, in parts that do not either
        const int64_t splits = chooser.replayed(s.rows, s.seqs, l.max_keys);
        take_parts(splits > 1 ? splits : 0);
        walk(l.coded, coded, splits, o, lse);
        if (splits > 1) merge(o, lse, splits, true);
        scratch.release(mark);
        return nullptr;
    }
    const Planned& chosen = chooser.of(s.rows, s.keys, s.seqs, own);
    const Choice& c = chosen.choice;
    if (c.form != kOnce) {
        take_parts(c.parts);
        if (c.form == kOwn) {
            // A key's row is its query's.
            plain.k = reinterpret_cast<const uint8_t*>(l.own_k);
            plain.v = reinterpret_cast<const uint8_t*>(l.own_v);
            plain.cu_k = plain.cu_q;
            walk(l.plain, plain, c.splits, o, lse);
        } else {
            walk(l.coded, coded, c.splits, o, lse);
        }
        if (c.splits > 1) merge(o, lse, c.splits, true);
        scratch.release(mark);
        return &chosen;
    }
    const uint64_t key_bytes = (uint64_t)(hkv * d) * 2;
    int64_t most = chosen.pieces.empty() ? keys : 0;
    for (const Piece& p : chosen.pieces) most = std::max(most, p.count);
    const Address k = scratch.take(key_bytes * most, "decoded keys");
    const Address v = scratch.take(key_bytes * most, "decoded values");
    take_parts(c.parts);
    const auto piece = [&](const Piece& at, int64_t count, Address into_o, Address into_lse) {
        Bf16Params p = coded;
        p.key_first = at.first, p.key_count = at.count;
        p.num_splits = 1;
        tkv_bf16::check_inputs(p, tkv_bf16::Reads::kCodesToDecode, l.build);
        plan.launch(l.decode.at, How::kPlain, {(uint32_t)((count + 63) / 64), (uint32_t)hkv, 1},
                    {(uint32_t)l.decode.threads, 1, 1}, l.decode.smem,
                    Bf16Shared{p, reinterpret_cast<uint8_t*>(k), reinterpret_cast<uint8_t*>(v)});
        p = plain;
        p.key_first = at.first, p.key_count = at.count;
        // Counted over the step's keys; the scratch holds the piece's.
        p.k = reinterpret_cast<const uint8_t*>(k - (Address)at.first * key_bytes);
        p.v = reinterpret_cast<const uint8_t*>(v - (Address)at.first * key_bytes);
        walk(l.plain, p, c.splits, into_o, into_lse);
    };
    if (chosen.pieces.empty()) {
        piece({0, 0}, keys, o, lse);
        if (c.splits > 1) merge(o, lse, c.splits, true);
        scratch.release(mark);
        return &chosen;
    }
    // Each piece leaves partials, which join the one that holds the pieces before.
    for (size_t i = 0; i < chosen.pieces.size(); ++i) {
        const int64_t first = i == 0 ? 0 : 1, parts = first + c.splits;
        piece(chosen.pieces[i], chosen.pieces[i].count, o + first * part_o, lse + first * part_lse);
        if (i + 1 == chosen.pieces.size())
            merge(o, lse, parts, true);
        else if (parts > 1)
            merge(o, lse, parts, false);
    }
    scratch.release(mark);
    return &chosen;
}

}  // namespace tkv_stored
