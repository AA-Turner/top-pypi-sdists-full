# SPDX-License-Identifier: Apache-2.0
"Choose KV split count using measured launch costs."

from __future__ import annotations

import functools
import logging
import math
import statistics
import time
from dataclasses import dataclass, field

import torch

from tkv.version import get as tkv_version

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SplitCosts:
    """Measured costs, microseconds."""

    per_tile: float  # a: one KV tile inside one CTA
    per_cta: float  # b: a CTA's fixed cost, independent of its tile count
    per_partial_row: float  # c: combine cost per (split, token) row of H_q * D fp32
    per_launch: float = 0.0  # L: paid once per launch, whatever the grid
    # d: a per-launch cost that grows with the key walk, whatever the grid -- a
    # side kernel that visits every key once per call (the pre-decode build's)
    per_launch_tile: float = 0.0
    # Provenance, not cost: how :func:`split_costs` arrived at the numbers above.
    # Excluded from equality and hashing, so two costs that price every launch
    # alike are one memo key for the chooser whatever measured them.
    rounds: int = field(default=0, compare=False)  # rounds timed (0: not measured here)
    rejected: int = field(default=0, compare=False)  # rounds whose fit was implausible
    spread: float = field(default=0.0, compare=False)  # widest relative range across rounds
    converged: bool | None = field(default=None, compare=False)  # None: not measured here
    measure_ms: float = field(default=0.0, compare=False)  # wall time of the measurement

    def time(self, splits: int, base_ctas: int, key_tiles: int, rows: int, sms: int) -> float:
        waves = math.ceil(base_ctas * splits / sms)
        walk = self.per_cta + self.per_tile * math.ceil(key_tiles / splits)
        combine = self.per_partial_row * splits * rows if splits > 1 else 0.0
        return self.per_launch + self.per_launch_tile * key_tiles + waves * walk + combine


def choose_splits(
    costs: SplitCosts,
    base_ctas: int,
    key_tiles: int,
    rows: int,
    sms: int,
    unsplit: SplitCosts | None = None,
    max_splits: int = 0,
) -> tuple[int, dict]:
    "Choose the time-optimal split count and report predicted times."
    tiles = max(1, int(key_tiles))
    s, best_t, t1 = _argmin(
        costs,
        max(1, int(base_ctas)),
        min(tiles, int(max_splits)) if max_splits and int(max_splits) > 0 else tiles,
        tiles,
        int(rows),
        max(1, int(sms)),
        unsplit or costs,
    )
    return s, {"predicted_us": best_t, "predicted_unsplit_us": t1}


def _split_floor(costs: SplitCosts, base: int, tiles: int, sms: int) -> float:
    "Return the cost component independent of the split count."
    return costs.per_launch + costs.per_launch_tile * tiles + costs.per_tile * base * tiles / sms


def _split_grow(costs: SplitCosts, base: int, rows: int, sms: int) -> float:
    """The part of the lower bound that grows with each added split."""
    return costs.per_cta * base / sms + costs.per_partial_row * rows


@functools.lru_cache(maxsize=4096)
def _argmin(
    costs: SplitCosts, base: int, s_max: int, tiles: int, rows: int, sms: int, unsplit: SplitCosts
) -> tuple[int, float, float]:
    t1 = unsplit.time(1, base, tiles, rows, sms)
    best, best_t = 1, t1
    work = _split_floor(costs, base, tiles, sms)
    grow = _split_grow(costs, base, rows, sms)
    for s in range(2, s_max + 1):
        if work + s * grow >= best_t:
            break
        t = costs.time(s, base, tiles, rows, sms)
        if t < best_t:
            best, best_t = s, t
    return best, best_t, t1


def fidelity_splits(
    costs: SplitCosts,
    base_ctas: int,
    key_tiles: int,
    rows: int,
    sms: int,
    budget: float,
    unsplit: SplitCosts | None = None,
    max_splits: int = 0,
) -> int:
    "Choose the largest split count within the time budget of the optimum."
    tiles = max(1, int(key_tiles))
    base = max(1, int(base_ctas))
    sms = max(1, int(sms))
    s_speed, meta = choose_splits(costs, base, tiles, rows, sms, unsplit, max_splits)
    if budget <= 0:
        return s_speed
    cap = (1.0 + float(budget)) * meta["predicted_us"]
    best = s_speed
    # The launch plus the grid's total work over every SM, plus the terms
    # that only grow with S: once that passes the cap, no larger S fits.
    floor, grow = _split_floor(costs, base, tiles, sms), _split_grow(costs, base, rows, sms)
    s_max = min(tiles, int(max_splits)) if max_splits and int(max_splits) > 0 else tiles
    for s in range(s_speed + 1, s_max + 1):
        if floor + s * grow > cap:
            break
        if costs.time(s, base, tiles, rows, sms) <= cap:
            best = s
    return best


def split_rows_upper_bound(
    costs: SplitCosts,
    base_ctas: int,
    key_tiles: int,
    rows_max: int,
    sms: int,
    budget: float = 0.0,
    unsplit: SplitCosts | None = None,
) -> int:
    "Bound the product of split count and rows for chooser results."
    tiles, base, sms = max(1, int(key_tiles)), max(1, int(base_ctas)), max(1, int(sms))
    if tiles < 2:
        return 0
    t1 = (unsplit or costs).time(1, base, tiles, 1, sms)
    slack = (1.0 + max(0.0, float(budget))) * t1 - _split_floor(costs, base, tiles, sms)
    if slack <= 0:
        return 0
    cap = tiles * int(rows_max)
    if costs.per_partial_row <= 0:
        return cap
    return min(cap, math.ceil(slack / costs.per_partial_row))


def widest_split_rows(
    classes: dict,
    tiles_max: int,
    sms: int,
    budget: float = 0.0,
) -> tuple[int, tuple | None]:
    "Find the maximum split-row product over launch configurations and return its witness."
    ranked = []
    for label, (costs, cells) in classes.items():
        for base, launches in cells.items():
            rows_max = launches[-1][0]
            for tiles in range(2, int(tiles_max) + 1):
                u = split_rows_upper_bound(costs, base, tiles, rows_max, sms, budget)
                if u > 0:
                    ranked.append((u, label, base, tiles))
    ranked.sort(key=lambda r: r[0], reverse=True)
    best, witness = 0, None
    for u, label, base, tiles in ranked:
        if u <= best:
            break
        costs = classes[label][0]
        rows = [r for r, need in classes[label][1][base] if need <= tiles]
        found = _widest_in_cell(costs, base, tiles, rows, sms, budget, best)
        if found is not None and found[0] > best:
            best = found[0]
            witness = (label, base, tiles, found[1], found[2])
    return best, witness


def _widest_in_cell(costs, base, tiles, rows, sms, budget, best):
    """``(S * rows, rows, S)`` maximising ``S * rows`` over ``rows`` (ascending),
    or ``None`` when no row splits wider than ``best``."""

    def n_at(r: int) -> int:
        return fidelity_splits(costs, base, tiles, r, sms, budget)

    out = None
    if budget > 0:
        for r in rows:
            if r * tiles > best:
                n = n_at(r)
                if n > 1 and (out is None or n * r > out[0]):
                    out = (n * r, r, n)
        return out
    if not rows:
        return None
    # The narrowest row takes the most splits the cell can return (the order
    # the bisection below rests on), so ``S(rows[0]) * rows[-1]`` bounds every
    # ``S * rows`` in it. One pricing refuses a cell the ranking bound -- which
    # knows only the key walk and the combine's price -- could not, and that is
    # most of them: the ranking stays loose wherever the combine is cheap.
    n_max = n_at(rows[0])
    if n_max <= 1 or n_max * rows[-1] <= best:
        return None
    hi_i = len(rows) - 1
    while hi_i >= 0:
        r = rows[hi_i]
        if r * tiles <= max(best, out[0] if out else 0):
            break
        n = n_at(r)
        if n > 1 and (out is None or n * r > out[0]):
            out = (n * r, r, n)
        # Rows asking for MORE than n sit left of the first index at n or less.
        lo, hi = 0, hi_i
        while lo < hi:
            mid = (lo + hi) // 2
            if n_at(rows[mid]) > n:
                lo = mid + 1
            else:
                hi = mid
        hi_i = lo - 1
    return out


_COSTS: dict[tuple, SplitCosts] = {}

#: The four wave cells, the combine, and the one-wave short cell again timed
#: from the host's side of the launch (``_host``), in the order a round first
#: visits them. The first five are timed on the device alone, so what a host
#: thread's scheduling does to one launch cannot reach the differences that fix
#: ``a``, ``b``, ``d`` and ``c``; the launch's fixed cost ``L`` includes the
#: host's share of a launch, so it alone is read from the host-timed cell.
_CELLS = ("w1lo", "w1hi", "w2lo", "w2hi", "comb", "w1lo_host")
#: Device cycles the stream is first held before a device-timed launch, so the
#: host has enqueued the launch before its start event fires. A gate is a
#: delay, not a measurement: one that expires before the host is done is
#: detected, doubled (to at most ``_GATE_MAX_CYCLES``) and the sample retaken,
#: so the gate settles at what this host needs and stays short -- a short gate
#: is a short window for another stream's work to land in.
_GATE_CYCLES = 100_000
_GATE_MAX_CYCLES = 8_000_000
_GATE_TRIES = 4
#: Key extents of the cells, in tiles: far enough apart that the slope is the
#: walk and not noise.
_LO_TILES, _HI_TILES = 8, 64
#: The combine cell: ``_COMB_SPLITS`` partials of ``_COMB_ROWS`` rows each.
_COMB_ROWS, _COMB_SPLITS = 1024, 8
#: Two consecutive per-coefficient medians AGREE when every coefficient moved
#: by at most ``_AGREE_RTOL`` of its size plus an absolute floor: ``_AGREE_ATOL_US``
#: for the per-CTA and per-launch terms (a microsecond on a fixed cost moves no
#: split decision), and ``_AGREE_D_FRAC`` of the per-tile cost for the per-launch
#: per-tile term, which is legitimately near zero on a build without a side
#: kernel and has no size of its own to be relative to.
_AGREE_RTOL = 0.10
_AGREE_ATOL_US = 1.0
_AGREE_D_FRAC = 0.10
#: A round whose per-launch per-tile term reads below minus this fraction of its
#: own per-tile cost is a transient, not a side kernel that runs backwards.
_D_FLOOR_FRAC = 0.25
_COST_FIELDS = ("per_tile", "per_cta", "per_partial_row", "per_launch", "per_launch_tile")
_KEY_FIELDS = (
    "num_q_heads",
    "num_kv_heads",
    "head_dim",
    "k_bit_width",
    "v_bit_width",
    "tile_m",
    "tile_n",
)
EXPORT_FORMAT = 2


def _time_us(fn) -> float:
    """One launch, timed on the device: the event pair brackets exactly it."""
    a, b = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    a.record()
    fn()
    b.record()
    b.synchronize()
    return a.elapsed_time(b) * 1000.0


def _median_us(fn, reps: int) -> float:
    fn()
    torch.cuda.synchronize()
    return statistics.median(_time_us(fn) for _ in range(reps))


def _fit(cell: dict) -> dict:
    "Fit raw cost coefficients from measured cell timings."
    span = _HI_TILES - _LO_TILES
    wave_lo = cell["w2lo"] - cell["w1lo"]
    wave_hi = cell["w2hi"] - cell["w1hi"]
    per_tile = (wave_hi - wave_lo) / span
    per_cta = wave_lo - per_tile * _LO_TILES
    per_launch_tile = (cell["w1hi"] - cell["w1lo"]) / span - per_tile
    per_launch = cell["w1lo_host"] - wave_lo - per_launch_tile * _LO_TILES
    return {
        "per_tile": per_tile,
        "per_cta": per_cta,
        "per_partial_row": cell["comb"] / (_COMB_SPLITS * _COMB_ROWS),
        "per_launch": per_launch,
        "per_launch_tile": per_launch_tile,
    }


def _implausible(c: dict) -> str | None:
    "Return why a cost fit is implausible, or None."
    for f in _COST_FIELDS:
        if not math.isfinite(c[f]):
            return f"{f} is not finite"
    if c["per_tile"] <= 1e-6:
        return f"per_tile {c['per_tile']:.4g} us is not positive"
    for f in ("per_cta", "per_launch", "per_partial_row"):
        if c[f] <= 0.0:
            return f"{f} {c[f]:.4g} us is not positive"
    if c["per_launch_tile"] < -_D_FLOOR_FRAC * c["per_tile"]:
        return f"per_launch_tile {c['per_launch_tile']:.4g} us is below -{_D_FLOOR_FRAC} x per_tile"
    return None


def _medians(fits: list[dict]) -> dict:
    return {f: statistics.median(x[f] for x in fits) for f in _COST_FIELDS}


def _agree(prev: dict, cur: dict) -> bool:
    for f in _COST_FIELDS:
        p, c = prev[f], cur[f]
        atol = 0.0
        if f in ("per_cta", "per_launch"):
            atol = _AGREE_ATOL_US
        elif f == "per_launch_tile":
            atol = _AGREE_D_FRAC * abs(cur["per_tile"])
        if abs(p - c) > _AGREE_RTOL * max(abs(p), abs(c)) + atol:
            return False
    return True


def _spread(fits: list[dict]) -> float:
    "Return the widest relative range across fitted rounds."
    if len(fits) < 2:
        return 0.0
    out = 0.0
    for f in ("per_tile", "per_cta", "per_launch"):
        xs = [x[f] for x in fits]
        m = abs(statistics.median(xs))
        if m > 0:
            out = max(out, (max(xs) - min(xs)) / m)
    return out


def _measure(sample, *, reps: int, max_rounds: int) -> tuple[dict, dict]:
    "Measure cost coefficients over rounds and return their provenance."
    n = len(_CELLS)
    accepted: list[dict] = []
    every: list[dict] = []
    rejected = 0
    reasons: dict[str, int] = {}
    prev = None
    converged = False
    rounds = 0
    for r in range(max(1, int(max_rounds))):
        rounds = r + 1
        got: dict[str, list[float]] = {c: [] for c in _CELLS}
        for p in range(max(1, int(reps))):
            k = (r * reps + p) % n
            for c in _CELLS[k:] + _CELLS[:k]:
                got[c].append(float(sample(c)))
        fit = _fit({c: statistics.median(v) for c, v in got.items()})
        every.append(fit)
        why = _implausible(fit)
        if why is not None:
            rejected += 1
            # The coefficient the fit failed on, so a card whose rounds never settle says which term.
            term = why.split(" ", 1)[0]
            reasons[term] = reasons.get(term, 0) + 1
            continue
        accepted.append(fit)
        cur = _medians(accepted)
        if prev is not None and _agree(prev, cur):
            converged = True
            break
        prev = cur
    base = accepted or every
    return _medians(base), {
        "rounds": rounds,
        "rejected": rejected,
        "spread": _spread(base),
        "converged": converged,
        "reasons": reasons,
    }


def _clamped(c: dict, provenance: dict, measure_ms: float = 0.0) -> SplitCosts:
    return SplitCosts(
        per_tile=max(c["per_tile"], 1e-6),
        per_cta=max(c["per_cta"], 0.0),
        per_partial_row=max(c["per_partial_row"], 0.0),
        per_launch=max(c["per_launch"], 0.0),
        per_launch_tile=max(c["per_launch_tile"], 0.0),
        rounds=int(provenance["rounds"]),
        rejected=int(provenance["rejected"]),
        spread=float(provenance["spread"]),
        converged=provenance["converged"],
        measure_ms=float(measure_ms),
    )


def split_costs_key(
    *,
    device,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    tile_m: int,
    tile_n: int,
    tile: dict | None = None,
) -> tuple:
    "Build the memoization key for split-cost measurements."
    return (
        str(torch.device(device)),
        int(num_q_heads),
        int(num_kv_heads),
        int(head_dim),
        int(k_bit_width),
        int(v_bit_width),
        int(tile_m),
        int(tile_n),
        tuple(sorted((tile or {}).items())),
    )


def split_costs_seeded(key: tuple) -> bool:
    "Return whether split costs are seeded for the key."
    return key in _COSTS


def _cost_cells(key: tuple, tile: dict | None) -> dict:
    "Build and warm the launch cells used to measure split costs."
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import turbo_attn_int8_paged_varlen
    from tkv.kernels.cuda_compress_store import fused_cs_layout
    from tkv.kernels.cuda_prefill_split_combine import prefill_split_combine

    dev_s, h_q, h_kv, d, kbw, vbw, tile_m, tile_n, _ = key
    device = torch.device(dev_s)
    g = max(1, h_q // max(1, h_kv))
    sms = torch.cuda.get_device_properties(device).multi_processor_count
    # One wave is every resident CTA: sms times the build's own occupancy (one
    # for the one-m-tile builds, two for the wide pre-decoded layout).
    # The in-loop builds are register- and smem-bound to one; only a
    # pre-decoded build's occupancy is queried, on the build the cells launch.
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import build_ctas_per_sm, launch_tile

    per_sm = 1
    if tile and int(tile.get("predec", 0)):
        per_sm = build_ctas_per_sm(d, kbw, vbw, launch_tile(tile, batch=1, ring=False), device)
    slots = sms * per_sm
    # A cell times one build over its whole grid: the launch's wave planner
    # (turbo_attn_int8._wave_parts), which these costs price, is pinned out.
    if tile and int(tile.get("predec", 0)):
        tile = {**tile, "wave_plan": "wide" if int(tile.get("wide", 0)) else "narrow"}
    mb1 = max(1, slots // max(1, h_kv))
    layout = fused_cs_layout(h_kv, d * kbw // 8, d * vbw // 8, page_size=1)
    gen = torch.Generator(device=device).manual_seed(0)
    cent_k = torch.linspace(-1, 1, 1 << kbw, device=device)
    cent_v = torch.linspace(-1, 1, 1 << vbw, device=device)
    page = 16

    def wave_cell(m_blocks: int, n_tiles: int):
        # The kernel launches ceil(s_q * G / tile_m) m-blocks per KV head, so
        # s_q must be the LARGEST row count that still fits in m_blocks of
        # them. Rounding s_q up instead overshoots by one m-block whenever G
        # does not divide m_blocks * tile_m, and the "one wave" cell becomes a
        # full wave plus a tail wave that pays a second walk -- the slope then
        # reads twice the per-tile cost and the model prices every launch
        # against a grid that was never run.
        s_q = m_blocks * tile_m // g
        assert -(-s_q * g // tile_m) == m_blocks, (m_blocks, tile_m, g)
        q = torch.randn(s_q, h_q, d, device=device, dtype=torch.bfloat16, generator=gen)
        cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
        seq = n_tiles * tile_n
        pages = -(-seq // page)
        cache = torch.randint(
            0,
            256,
            (pages, page, layout["total_bytes"]),
            device=device,
            dtype=torch.uint8,
            generator=gen,
        )
        for off in (layout["k_norm_off"], layout["v_norm_off"]):
            n = torch.rand(pages, page, h_kv, device=device, generator=gen) + 0.5
            cache[:, :, off : off + h_kv * 2] = n.to(torch.bfloat16).view(torch.uint8)
        table = torch.arange(pages, device=device, dtype=torch.int32).view(1, -1)
        cu_k = torch.tensor([0, seq], device=device, dtype=torch.int32)
        return lambda: turbo_attn_int8_paged_varlen(
            q,
            cache,
            table,
            cu_q,
            cu_k,
            num_kv_heads=h_kv,
            layout=layout,
            k_centroids=cent_k,
            v_centroids=cent_v,
            vq_mode_k=False,
            vq_mode_v=False,
            softmax_scale=d**-0.5,
            k_bit_width=kbw,
            v_bit_width=vbw,
            causal=False,
            tile=tile,
        )

    o_acc = torch.randn(_COMB_SPLITS, _COMB_ROWS, h_q, d, device=device, generator=gen)
    lse = torch.randn(_COMB_SPLITS, _COMB_ROWS, h_q, device=device, generator=gen)
    out = torch.empty(_COMB_ROWS, h_q, d, device=device, dtype=torch.bfloat16)
    cells = {
        "w1lo": wave_cell(mb1, _LO_TILES),
        "w1hi": wave_cell(mb1, _HI_TILES),
        "w2lo": wave_cell(2 * mb1, _LO_TILES),
        "w2hi": wave_cell(2 * mb1, _HI_TILES),
        "comb": lambda: prefill_split_combine(o_acc, lse, out),
    }
    for fn in cells.values():
        fn()
    torch.cuda.synchronize(device)
    return cells


def _cold_sampler(cells: dict, device):
    "Create a sampler that times launches with cold device cache."
    dev = torch.device(device)
    l2 = int(getattr(torch.cuda.get_device_properties(dev), "L2_cache_size", 0) or 0)
    scrub = torch.empty(2 * max(l2, 64 << 20), dtype=torch.uint8, device=dev)
    gate = getattr(torch.cuda, "_sleep", None)
    cycles = [_GATE_CYCLES]

    def sample(cell: str) -> float:
        host = cell.endswith("_host")
        gated = not host and gate is not None
        fn = cells[cell.removesuffix("_host")]
        for _ in range(_GATE_TRIES):
            scrub.zero_()
            torch.cuda.synchronize(dev)
            if gated:
                gate(cycles[0])
            a, b = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
            a.record()
            fn()
            b.record()
            early = gated and a.query()
            b.synchronize()
            if not early:
                break
            cycles[0] = min(2 * cycles[0], _GATE_MAX_CYCLES)
        return a.elapsed_time(b) * 1000.0

    return sample


def split_costs(
    *,
    device,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    tile_m: int,
    tile_n: int,
    reps: int = 3,
    max_rounds: int = 6,
    tile: dict | None = None,
) -> SplitCosts:
    "Measure and cache split costs for a device geometry."
    key = split_costs_key(
        device=device,
        num_q_heads=num_q_heads,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        tile_m=tile_m,
        tile_n=tile_n,
        tile=tile,
    )
    hit = _COSTS.get(key)
    if hit is not None:
        return hit
    t0 = time.perf_counter()
    cells = _cost_cells(key, tile)
    coeffs, prov = _measure(_cold_sampler(cells, key[0]), reps=reps, max_rounds=max_rounds)
    costs = _clamped(coeffs, prov, (time.perf_counter() - t0) * 1e3)
    if not costs.converged:
        logger.warning(
            "prefill split costs for %s did not converge in %d rounds (%d rejected %s, "
            "spread %.2f; medians %s); the chooser prices with the median of what was measured",
            key,
            costs.rounds,
            costs.rejected,
            prov.get("reasons") or {},
            costs.spread,
            {f: round(v, 4) for f, v in coeffs.items()},
        )
    _COSTS[key] = costs
    return costs


def _device_identity(dev: str) -> tuple[str, int] | None:
    d = torch.device(dev)
    if d.type != "cuda" or not torch.cuda.is_available():
        return None
    p = torch.cuda.get_device_properties(d)
    return str(p.name), int(p.multi_processor_count)


def export_split_costs() -> dict:
    "Export memoized split-cost measurements as JSON-serializable records."
    records = []
    for key, c in _COSTS.items():
        rec = {"device": key[0], **dict(zip(_KEY_FIELDS, key[1:8], strict=True))}
        rec["tile"] = dict(key[8]) if key[8] else None
        try:
            ident = _device_identity(key[0])
        except Exception:  # noqa: BLE001 -- identity is provenance, never a failure
            ident = None
        rec["device_name"], rec["sm_count"] = ident if ident else (None, None)
        rec["costs"] = {f: float(getattr(c, f)) for f in _COST_FIELDS}
        rec["provenance"] = {
            "rounds": c.rounds,
            "rejected": c.rejected,
            "spread": c.spread,
            "converged": c.converged,
            "measure_ms": c.measure_ms,
        }
        records.append(rec)
    from tkv.kernels.cuda.prefill.split_build import export_crossovers

    return {
        "format": EXPORT_FORMAT,
        "tkv_version": tkv_version(),
        "records": records,
        "split_build": export_crossovers(),
    }


def _record_to_entry(rec) -> tuple[tuple, SplitCosts]:
    """``(key, costs)`` for one exported record; raises ``ValueError`` naming
    the first thing that disqualifies it."""
    if not isinstance(rec, dict):
        raise ValueError(f"not a mapping ({type(rec).__name__})")
    geo = {}
    for f in _KEY_FIELDS:
        v = rec.get(f)
        if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
            raise ValueError(f"{f}={v!r} is not a positive integer")
        geo[f] = v
    dev = rec.get("device")
    if not isinstance(dev, str) or not dev:
        raise ValueError(f"device={dev!r} is not a device string")
    tile = rec.get("tile")
    if tile is not None:
        if not isinstance(tile, dict) or not all(
            isinstance(k, str) and isinstance(v, int | float | str) for k, v in tile.items()
        ):
            raise ValueError(f"tile={tile!r} is not a flat mapping of scalars")
    key = split_costs_key(device=dev, tile=tile, **geo)
    costs = rec.get("costs")
    if not isinstance(costs, dict):
        raise ValueError("no costs mapping")
    vals = {}
    for f in _COST_FIELDS:
        v = costs.get(f)
        if isinstance(v, bool) or not isinstance(v, int | float):
            raise ValueError(f"costs.{f}={v!r} is not a number")
        vals[f] = float(v)
    why = _implausible(vals)
    if why is not None:
        raise ValueError(f"implausible costs: {why}")
    prov = rec.get("provenance")
    if not isinstance(prov, dict) or prov.get("converged") is not True:
        raise ValueError("its measurement did not converge (provenance.converged is not true)")
    ident = _device_identity(dev)
    if ident is not None and (rec.get("device_name"), rec.get("sm_count")) != ident:
        raise ValueError(
            f"measured on {rec.get('device_name')!r} ({rec.get('sm_count')} SMs), "
            f"but {dev} is {ident[0]!r} ({ident[1]} SMs)"
        )
    provenance = {
        "rounds": prov.get("rounds", 0),
        "rejected": prov.get("rejected", 0),
        "spread": prov.get("spread", 0.0),
        "converged": True,
    }
    return key, _clamped(vals, provenance, prov.get("measure_ms", 0.0))


def import_split_costs(records) -> int:
    "Seed split-cost measurements from exported records."
    try:
        if isinstance(records, dict):
            fmt, ver = records.get("format"), records.get("tkv_version")
            if fmt != EXPORT_FORMAT:
                logger.warning(
                    "refusing split-cost records: format %r is not %r", fmt, EXPORT_FORMAT
                )
                return 0
            if ver != tkv_version():
                logger.warning(
                    "refusing split-cost records: exported by turbo-attn %r, this is %r "
                    "(a kernel change moves its costs)",
                    ver,
                    tkv_version(),
                )
                return 0
            from tkv.kernels.cuda.prefill.split_build import import_crossovers

            import_crossovers(records.get("split_build"))
            records = records.get("records")
        if not isinstance(records, list | tuple):
            logger.warning(
                "refusing split-cost records: %r is not a list of records", type(records).__name__
            )
            return 0
    except Exception as exc:  # noqa: BLE001 -- the contract is never to raise
        logger.warning("refusing split-cost records: %s", exc)
        return 0
    seeded = 0
    for i, rec in enumerate(records):
        try:
            key, costs = _record_to_entry(rec)
        except Exception as exc:  # noqa: BLE001
            logger.warning("refusing split-cost record %d: %s", i, exc)
            continue
        if key in _COSTS:
            continue
        _COSTS[key] = costs
        seeded += 1
    return seeded
