// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// C entry points of _prefill_choice.h and _stored_choice.h for the Python launcher
// (tkv/kernels/cuda/prefill/choice.py), which mirrors its structs: every field
// is an int64 or a double, and tkv_choice_sizes states the size of each.
#ifndef TKV_PREFILL_CHOICE_C_H
#define TKV_PREFILL_CHOICE_C_H

#include "_prefill_choice.h"
#include "_stored_choice.h"

#define TKV_CHOICE_API extern "C" __attribute__((visibility("default"), used))

namespace tkv_prefill {
inline int64_t copy_runs(const std::vector<Run>& runs, Run* out)
{
    std::copy(runs.begin(), runs.end(), out);
    return (int64_t)runs.size();
}
}  // namespace tkv_prefill

// In the order of choice.py's _STRUCTS; returns their count.
TKV_CHOICE_API int64_t tkv_choice_sizes(int64_t* out, int64_t n)
{
    using namespace tkv_prefill;
    const size_t sizes[] = {sizeof(Costs),    sizeof(Grid),     sizeof(Crossover), sizeof(Prices),
                            sizeof(Batch),    sizeof(SplitAsk), sizeof(SplitChoice), sizeof(Run),
                            sizeof(WalkAsk),  sizeof(WalkPlan), sizeof(WaveCosts), sizeof(WavePlan),
                            sizeof(Walk),     sizeof(SparseAsk), sizeof(Rules),
                            sizeof(ScratchAsk), sizeof(tkv_stored::Prices),
                            sizeof(tkv_stored::Ask), sizeof(tkv_stored::Choice),
                            sizeof(tkv_stored::Piece), sizeof(tkv_stored::Extent)};
    const int64_t count = sizeof(sizes) / sizeof(sizes[0]);
    for (int64_t i = 0; i < std::min(n, count); ++i) out[i] = (int64_t)sizes[i];
    return count;
}

// The constants Python states too, for its tiles and its arena, in choice.py's
// order; returns their count.
TKV_CHOICE_API int64_t tkv_choice_constants(int64_t* out, int64_t n)
{
    using namespace tkv_prefill;
    const int64_t values[] = {kTileM, kTileN, kVerifyMaxKeys, kMaxVerifySplits, kWindowKeys};
    const int64_t count = sizeof(values) / sizeof(values[0]);
    std::copy_n(values, std::min(n, count), out);
    return count;
}

TKV_CHOICE_API void tkv_choice_rules(tkv_prefill::Rules* out) { *out = tkv_prefill::Rules{}; }

TKV_CHOICE_API double tkv_choice_floor(const tkv_prefill::Costs* c, const tkv_prefill::Grid* g)
{
    return c->floor(g->base_ctas, g->key_tiles, g->sms);
}

TKV_CHOICE_API int64_t tkv_choice_crossover(const tkv_prefill::Crossover* c, int64_t m_blocks,
                                            int64_t keys)
{
    return c->in_loop(m_blocks, keys);
}

TKV_CHOICE_API int64_t tkv_choice_walk_keys(int64_t max_keys, int64_t total_q, int64_t window_left)
{
    return tkv_prefill::walk_keys(max_keys, total_q, window_left);
}

TKV_CHOICE_API int64_t tkv_choice_min_prefix(const int64_t* q_lens, const int64_t* kv_lens,
                                             int64_t s0, int64_t s1)
{
    return tkv_prefill::min_prefix(q_lens, kv_lens, s0, s1);
}

TKV_CHOICE_API int64_t tkv_choice_tile_keys(int64_t keys) { return tkv_prefill::tile_keys(keys); }

TKV_CHOICE_API int64_t tkv_choice_key_bytes(int64_t num_kv_heads, int64_t head_dim)
{
    return tkv_prefill::predec_key_bytes(num_kv_heads, head_dim);
}

TKV_CHOICE_API int64_t tkv_choice_pieces(int64_t keys, int64_t window)
{
    return tkv_prefill::walk_pieces(keys, window);
}

TKV_CHOICE_API void tkv_choice_piece(int64_t i, int64_t pieces, int64_t window, int64_t* out)
{
    const tkv_prefill::Piece p = tkv_prefill::walk_piece(i, pieces, window);
    out[0] = p.lo;
    out[1] = p.hi;
}

TKV_CHOICE_API double tkv_choice_makespan(const int64_t* tiles, int64_t m_blocks, int64_t per_block,
                                          int64_t sms, const tkv_prefill::WaveCosts* c)
{
    std::vector<double> heap;
    return tkv_prefill::makespan({tiles, tiles + m_blocks}, 0, (size_t)m_blocks, per_block, sms, *c,
                                 heap);
}

TKV_CHOICE_API double tkv_choice_time(const tkv_prefill::Costs* c, int64_t splits,
                                      const tkv_prefill::Grid* g)
{
    return c->time(splits, g->base_ctas, g->key_tiles, g->rows, g->sms);
}

TKV_CHOICE_API int64_t tkv_choice_fastest_splits(const tkv_prefill::Costs* c,
                                                 const tkv_prefill::Grid* g,
                                                 const tkv_prefill::Costs* unsplit,
                                                 int64_t max_splits, double* us)
{
    const tkv_prefill::Fastest f =
        tkv_prefill::fastest_splits(*c, *g, unsplit ? *unsplit : *c, max_splits);
    us[0] = f.us;
    us[1] = f.unsplit_us;
    return f.splits;
}

TKV_CHOICE_API int64_t tkv_choice_fidelity_splits(const tkv_prefill::Costs* c,
                                                  const tkv_prefill::Grid* g, double budget,
                                                  const tkv_prefill::Costs* unsplit,
                                                  int64_t max_splits)
{
    return tkv_prefill::fidelity_splits(*c, *g, budget, unsplit ? *unsplit : *c, max_splits);
}

TKV_CHOICE_API int64_t tkv_choice_batch_predecodes(const tkv_prefill::Batch* b,
                                                   const tkv_prefill::Rules* r)
{
    return tkv_prefill::batch_predecodes(*b, *r);
}

TKV_CHOICE_API int64_t tkv_choice_build(int64_t num_splits, int64_t max_keys,
                                        const tkv_prefill::Batch* b, const tkv_prefill::Rules* r)
{
    return tkv_prefill::served_build(num_splits, max_keys, *b, *r);
}

TKV_CHOICE_API int64_t tkv_choice_grid_m_blocks(int64_t total_q, int64_t num_seqs, int64_t gqa)
{
    return tkv_prefill::grid_m_blocks(total_q, num_seqs, gqa);
}

TKV_CHOICE_API int64_t tkv_choice_priced_m_blocks(int64_t total_q, int64_t num_seqs, int64_t gqa)
{
    return tkv_prefill::priced_m_blocks(total_q, num_seqs, gqa);
}

TKV_CHOICE_API int64_t tkv_choice_split_floor(int64_t keys, int64_t num_seqs, int64_t window_keys)
{
    return tkv_prefill::split_floor(keys, num_seqs, window_keys);
}

// Returns the Missing price, or 0 with the count and the build in `out`.
TKV_CHOICE_API int64_t tkv_choice_plan_splits(const tkv_prefill::Grid* g, int64_t num_kv_heads,
                                              int64_t unsplit, int64_t predec_fits,
                                              const tkv_prefill::Prices* p, double budget,
                                              int64_t max_splits, int64_t* out)
{
    const tkv_prefill::SplitPlan plan =
        tkv_prefill::plan_splits(*g, num_kv_heads, (tkv_prefill::Build)unsplit, predec_fits != 0,
                                 *p, budget, max_splits);
    out[0] = plan.splits;
    out[1] = plan.build;
    return plan.missing;
}

TKV_CHOICE_API void tkv_choice_splits(const tkv_prefill::SplitAsk* a, const tkv_prefill::Prices* p,
                                      const tkv_prefill::Rules* r, tkv_prefill::SplitChoice* out)
{
    *out = tkv_prefill::choose_splits(*a, *p, *r);
}

TKV_CHOICE_API int64_t tkv_choice_scratch_bytes(const tkv_prefill::ScratchAsk* a)
{
    return tkv_prefill::scratch_bytes(*a);
}

TKV_CHOICE_API int64_t tkv_choice_pooled_partials(int64_t splits, int64_t num_seqs,
                                                  int64_t num_kv_heads, int64_t sms)
{
    return tkv_prefill::pooled_partials(splits, num_seqs, num_kv_heads, sms);
}

// `out` holds n runs; returns how many were written, 0: one launch.
TKV_CHOICE_API int64_t tkv_choice_mixed_runs(const int64_t* q_lens, const int64_t* kv_lens,
                                             int64_t n, int64_t min_rows, int64_t fresh_head_dim,
                                             const tkv_prefill::Rules* r, tkv_prefill::Run* out)
{
    std::vector<tkv_prefill::Run> runs;
    tkv_prefill::mixed_runs(q_lens, kv_lens, n, min_rows, fresh_head_dim, *r, runs);
    return tkv_prefill::copy_runs(runs, out);
}

TKV_CHOICE_API int64_t tkv_choice_decode_runs(const int64_t* q_lens, const int64_t* kv_lens,
                                              int64_t n, int64_t key_width,
                                              const tkv_prefill::Rules* r, tkv_prefill::Run* out)
{
    std::vector<tkv_prefill::Run> runs;
    tkv_prefill::decode_runs(q_lens, kv_lens, n, key_width, *r, runs);
    return tkv_prefill::copy_runs(runs, out);
}

TKV_CHOICE_API void tkv_choice_walk(const tkv_prefill::WalkAsk* a, tkv_prefill::WalkPlan* out)
{
    *out = tkv_prefill::plan_walk(*a);
}

// `out` holds `cap` counts; returns the grid's m-blocks.
TKV_CHOICE_API int64_t tkv_choice_m_block_tiles(const tkv_prefill::Walk* a, int64_t* out,
                                                int64_t cap)
{
    std::vector<int64_t> tiles;
    tkv_prefill::m_block_tiles(*a, tiles);
    std::copy_n(tiles.begin(), std::min<int64_t>(cap, (int64_t)tiles.size()), out);
    return (int64_t)tiles.size();
}

TKV_CHOICE_API int64_t tkv_choice_composed_wide_m_blocks(int64_t m_blocks, int64_t per_block,
                                                         int64_t wide_slots)
{
    return tkv_prefill::composed_wide_m_blocks(m_blocks, per_block, wide_slots);
}

TKV_CHOICE_API void tkv_choice_waves(const int64_t* tiles, int64_t m_blocks, int64_t per_block,
                                     int64_t sms, const tkv_prefill::WaveCosts* narrow,
                                     const tkv_prefill::WaveCosts* wide, tkv_prefill::WavePlan* out)
{
    const std::vector<int64_t> t(tiles, tiles + m_blocks);
    std::vector<double> heap;
    *out = tkv_prefill::choose_waves(t, per_block, sms, *narrow, *wide, heap);
}

TKV_CHOICE_API int64_t tkv_choice_sparse_splits(const tkv_prefill::SparseAsk* a)
{
    return tkv_prefill::choose_sparse_splits(*a);
}

TKV_CHOICE_API void tkv_choice_stored(const tkv_stored::Ask* a, const tkv_stored::Prices* p,
                                      const int64_t* rows, const int64_t* keys,
                                      tkv_stored::Choice* out)
{
    *out = tkv_stored::choose(*a, *p, rows, keys);
}

// One form at one count; less than 0 where it cannot run.
TKV_CHOICE_API double tkv_choice_stored_time(const tkv_stored::Ask* a, const tkv_stored::Prices* p,
                                             const int64_t* rows, const int64_t* keys, int64_t form,
                                             int64_t splits, tkv_stored::Choice* out)
{
    tkv_stored::Room room;
    return tkv_stored::time_us(*a, *p, rows, keys, (tkv_stored::Form)form, splits, *out, room);
}

// The blocks every SM starts with, two places to an SM; -1: none.
TKV_CHOICE_API void tkv_choice_first_round(int64_t blocks, int64_t sms, int64_t* out)
{
    const tkv_stored::FirstRound dealt(blocks, sms);
    for (int64_t i = 0; i < 2 * sms; ++i) out[i] = dealt.block(i / 2, i % 2);
}

// `out` holds `cap` pieces; returns how many there are.
TKV_CHOICE_API int64_t tkv_choice_stored_pieces(const int64_t* keys, int64_t seqs, int64_t room_keys,
                                                tkv_stored::Piece* out, int64_t cap)
{
    std::vector<tkv_stored::Piece> pieces;
    tkv_stored::pieces_of(keys, seqs, room_keys, pieces);
    std::copy_n(pieces.begin(), std::min<int64_t>(cap, (int64_t)pieces.size()), out);
    return (int64_t)pieces.size();
}

TKV_CHOICE_API int64_t tkv_choice_stored_scratch(const tkv_stored::Extent* e)
{
    return tkv_stored::scratch_bytes(*e);
}

#endif  // TKV_PREFILL_CHOICE_C_H
