# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Select shared decode and verify autotune configurations."

from __future__ import annotations


def _worst_regret(
    cand: tuple[str, int, int],
    per_batch: dict[int, dict[tuple[str, int, int, int, int], float]],
    best: dict[int, float],
) -> float:
    "Compute the worst fractional slowdown against each batch's optimum."
    worst = 0.0
    for b, floor in best.items():
        got = min(t for (k, s, tt, _m, _h), t in per_batch[b].items() if (k, s, tt) == cand)
        worst = max(worst, (got / floor - 1.0) if floor > 0 else 0.0)
    return worst


def _cell_cost_at_tt(ladder: dict[tuple[str, int, int, int, int], float], tt: int) -> float | None:
    "Find the best cell timing at a given tile width, or None."
    xs = [t for (_k, _s, t2, _m, _h), t in ladder.items() if t2 == int(tt)]
    return min(xs) if xs else None


def collapse_tile_tokens(
    bucket_ladders: dict[int, dict[int, dict[tuple[str, int, int, int, int], float]]],
    mtp_timings: dict[int, float] | None = None,
) -> tuple[int, float, str] | None:
    "Select a common tile width minimizing worst measured regret across decode cells and optional MTP verify timing; return the width, regret, and report, or None if no width is shared."
    cells: list[tuple[str, dict[int, float]]] = []
    for bucket, per_batch in (bucket_ladders or {}).items():
        for b, lad in per_batch.items():
            if not lad:
                continue
            widths = {tt for (_k, _s, tt, _m, _h) in lad}
            at = {tt: _cell_cost_at_tt(lad, tt) for tt in widths}
            at = {tt: v for tt, v in at.items() if v and v > 0}
            if at:
                cells.append((f"decode b={b} bucket={bucket}", at))
    if mtp_timings:
        at = {int(tt): v for tt, v in mtp_timings.items() if v and v > 0}
        if at:
            cells.append(("mtp-verify", at))
    if not cells:
        return None
    shared: set[int] | None = None
    for _name, at in cells:
        shared = set(at) if shared is None else (shared & set(at))
    if not shared:
        return None

    def worst(tt: int) -> float:
        w = 0.0
        for _name, at in cells:
            floor = min(at.values())
            w = max(w, at[tt] / floor - 1.0)
        return w

    best = min(sorted(shared), key=worst)
    wr = worst(best)
    detail = []
    for name, at in cells:
        floor = min(at.values())
        detail.append(f"{name}:{100.0 * (at[best] / floor - 1.0):+.2f}%")
    report = (
        f"tile-width collapse -> tt={best} over {len(cells)} cell(s), "
        f"candidates {sorted(shared)}, worst regret {100.0 * wr:.2f}% "
        f"vs each cell's own optimum | " + " ".join(detail)
    )
    return best, wr, report


def _collapse_batch_axis(
    table: dict[tuple[int, int], tuple[str, int, int, int, int]],
    bucket_ladders: dict[int, dict[int, dict[tuple[str, int, int, int, int], float]]],
    pin_tile_tokens: int | None = None,
) -> dict[tuple[int, int], tuple[str, int, int, int, int]]:
    "Give each batch in a bucket the same measured kernel kind, split count, and tile width, choosing the common candidate with lowest worst regret. Preserve cell-specific occupancy settings."
    if not bucket_ladders:
        return table
    out = dict(table)
    for bucket, per_batch in bucket_ladders.items():
        if len(per_batch) < 2:
            continue
        best = {b: min(lad.values()) for b, lad in per_batch.items() if lad}
        if len(best) < 2:
            continue
        # (kind, splits, tt) candidates timed at EVERY batch of this bucket.
        shared: set[tuple[str, int, int]] | None = None
        for b in best:
            here = {(k, sp, tt) for (k, sp, tt, _mb, _h) in per_batch[b]}
            shared = here if shared is None else (shared & here)
        if pin_tile_tokens is not None and shared:
            # The tile width is already decided across ALL buckets AND the
            # verify kernel (:func:`collapse_tile_tokens`); this collapse
            # only chooses the split count beside it.
            narrowed = {c for c in shared if c[2] == int(pin_tile_tokens)}
            if narrowed:
                shared = narrowed
        if not shared:
            continue

        def score(cand, _pb=per_batch, _best=best):
            return _worst_regret(cand, _pb, _best), cand

        kind, splits, tile_tokens = min(shared, key=score)
        worst_pct = 100.0 * _worst_regret((kind, splits, tile_tokens), per_batch, best)
        for b in best:
            # Keep this batch's own occupancy pick: bitwise inert, and free.
            mb, h = _occupancy_at(per_batch[b], tile_tokens, out.get((b, bucket)))
            out[(b, bucket)] = (kind, splits, tile_tokens, mb, h)
        print(
            f"[TKV autotune] bucket={bucket:>6}: batch-invariant collapse -> "
            f"{kind} splits={splits} tt={tile_tokens} over batches "
            f"{sorted(best)} (worst regret {worst_pct:.2f}% vs each batch's "
            f"own optimum)",
            flush=True,
        )
    return out


def _occupancy_at(
    ladder: dict[tuple[str, int, int, int, int], float],
    tile_tokens: int,
    prev: tuple | None,
) -> tuple[int, int]:
    "Return the cell's occupancy settings for the specified tile width."
    mb = int(prev[3]) if prev is not None else 0
    h = int(prev[4]) if prev is not None and len(prev) > 4 else 1
    if h != 1 and not any(t2 == int(tile_tokens) and h2 == h for (_k, _s, t2, _m, h2) in ladder):
        h = 1
    return mb, h


def apply_tile_tokens_collapse(
    table: dict[tuple[int, int], tuple[str, int, int, int, int]],
    bucket_ladders: dict[int, dict[int, dict[tuple[str, int, int, int, int], float]]],
) -> tuple[dict[tuple[int, int], tuple[str, int, int, int, int]], int | None]:
    "Apply the shared tile width to every table cell. Return the updated table and width, or the original table and None if no width is shared."
    collapsed = collapse_tile_tokens(bucket_ladders)
    if collapsed is None:
        return table, None
    tt, _worst, report = collapsed
    print(f"[TKV autotune] {report}", flush=True)
    out = {}
    for (b, bucket), pick in table.items():
        kind, splits = pick[0], pick[1]
        lad = (bucket_ladders or {}).get(bucket, {}).get(b, {})
        mb, h = _occupancy_at(lad, tt, pick)
        out[(b, bucket)] = (kind, splits, tt, mb, h)
    return out, tt


def shared_ladder_cost(chosen: int, timings: dict[int, float]) -> str:
    "Report the measured cost to MTP verify of using decode's shared tile width."
    if not timings:
        return ""
    best = min(timings, key=lambda t: timings[t])
    got = timings.get(int(chosen))
    if not got or timings[best] <= 0:
        return ""
    if best == int(chosen):
        return " shared_ladder_cost=+0.00% (the shared ladder holds the optimum)"
    pct = 100.0 * (got / timings[best] - 1.0)
    return f" shared_ladder_cost={pct:+.2f}% (vs tt={best}, unreachable by decode)"
