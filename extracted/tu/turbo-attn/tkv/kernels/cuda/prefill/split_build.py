# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Selects the split prefill build by measured crossover."

from __future__ import annotations

import logging
import statistics
import time

import torch

logger = logging.getLogger(__name__)

#: Key extents raced, ascending. A launch takes the largest rung at or below
#: its own walk (the smallest when it is shorter), so the ladder spans the walks
#: a split launch presents: past a pre-decode window the pre-decoded build
#: cannot run a split walk at all (``turbo_attn_int8.prefill_split_launch``).
KEY_LADDER = (2048, 4096, 8192, 16384, 32768)
#: m-blocks per KV head raced, ascending.
MBLOCK_LADDER = (1, 2, 3, 4, 6, 8, 12, 16, 24)
#: Cold launches per build per rung, interleaved; the median is compared.
REPS = 5

#: (costs key of the unsplit build, split tile) -> ((keys, crossover), ...)
_CROSSOVER: dict[tuple, tuple[tuple[int, int], ...]] = {}


def crossover_key(costs_key: tuple, split_tile: dict | None) -> tuple:
    return (costs_key, tuple(sorted((split_tile or {}).items())))


def in_loop_below(crossover: tuple[tuple[int, int], ...], m_blocks: int, keys: int) -> bool:
    "Whether the in-loop build is selected for a split launch."
    if not crossover:
        return False
    rung = crossover[0]
    for k, mb in crossover:
        if k <= keys:
            rung = (k, mb)
    return int(m_blocks) <= rung[1]


def split_build_crossover(
    *, costs_key: tuple, unsplit_tile: dict, split_tile: dict | None, count, geometry: dict
) -> tuple[tuple[int, int], ...]:
    "Measures the split-build crossover over the key ladder."
    key = crossover_key(costs_key, split_tile)
    hit = _CROSSOVER.get(key)
    if hit is not None:
        return hit
    t0 = time.perf_counter()
    out = []
    for keys in KEY_LADDER:
        best = 0
        for mb in MBLOCK_LADDER:
            n_pd, n_lp = count(unsplit_tile, mb, keys), count(split_tile, mb, keys)
            if n_lp <= 1:
                break
            pd, lp = _race(costs_key, geometry, mb, keys, (unsplit_tile, n_pd), (split_tile, n_lp))
            if lp >= pd:
                break
            best = mb
        out.append((keys, best))
    got = tuple(out)
    logger.info(
        "int8 prefill split build raced on %s in %.0f ms: in-loop up to (keys, m-blocks) %s",
        costs_key[0],
        (time.perf_counter() - t0) * 1e3,
        list(got),
    )
    _CROSSOVER[key] = got
    return got


def _race(costs_key, geometry, m_blocks, keys, a, b) -> tuple[float, float]:
    """Median cold device time of launches ``a`` and ``b`` (``(tile, splits)``)
    of the served hybrid single-sequence shape, interleaved."""
    from tkv.kernels.cuda.prefill.prefill_split_model import _cold_sampler

    fn = _hybrid_launch(costs_key, geometry, m_blocks, keys)
    cells = {"a": lambda: fn(*a), "b": lambda: fn(*b)}
    for f in cells.values():
        f()
    sample = _cold_sampler(cells, costs_key[0])
    got = {"a": [], "b": []}
    for r in range(REPS):
        for c in ("a", "b") if r % 2 == 0 else ("b", "a"):
            got[c].append(sample(c))
    return statistics.median(got["a"]), statistics.median(got["b"])


def _hybrid_launch(costs_key, geometry, m_blocks, keys):
    "Creates a launch function for the served single-sequence hybrid shape."
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import turbo_attn_int8_paged_varlen
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    dev_s, h_q, h_kv, d, kbw, vbw, tile_m, _tile_n, _ = costs_key
    device = torch.device(dev_s)
    g = max(1, h_q // max(1, h_kv))
    s_q = max(1, int(m_blocks) * tile_m // g)
    cached = max(0, int(keys) - s_q)
    layout = fused_cs_layout(h_kv, d * kbw // 8, d * vbw // 8, page_size=1)
    gen = torch.Generator(device=device).manual_seed(0)
    page = 16
    pages = max(1, -(-cached // page))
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
    q, fk, fv = (
        torch.randn(s_q, h, d, device=device, dtype=torch.bfloat16, generator=gen)
        for h in (h_q, h_kv, h_kv)
    )
    table = torch.arange(pages, device=device, dtype=torch.int32).view(1, -1)
    cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
    cu_k = torch.tensor([0, cached + s_q], device=device, dtype=torch.int32)
    cl = torch.tensor([cached], device=device, dtype=torch.int32)
    cent_k = torch.linspace(-1, 1, 1 << kbw, device=device)
    cent_v = torch.linspace(-1, 1, 1 << vbw, device=device)

    def launch(tile, splits):
        return turbo_attn_int8_paged_varlen(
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
            fresh_key=fk,
            fresh_value=fv,
            fresh_cached_len=cl,
            fresh_off=-cl,
            causal=True,
            num_splits=int(splits),
            tile=tile,
            max_seqlen_k_bound=cached + s_q,
            partials="eager",
        )

    return launch


def export_crossovers() -> list[dict]:
    """Every raced crossover, JSON-serialisable (its costs key, split tile and ladder)."""
    return [
        {
            "costs_key": [k[0], *k[1:8], [list(p) for p in k[8]]],
            "split_tile": [list(p) for p in tile],
            "crossover": [list(r) for r in got],
        }
        for (k, tile), got in _CROSSOVER.items()
    ]


def import_crossovers(records) -> int:
    "Seeds crossover measurements from exported records and returns the number seeded."
    seeded = 0
    for i, rec in enumerate(records or ()):
        try:
            ck = rec["costs_key"]
            key = (
                (str(ck[0]), *(int(x) for x in ck[1:8]), tuple(tuple(p) for p in ck[8])),
                tuple(tuple(p) for p in rec["split_tile"]),
            )
            got = tuple((int(k), int(mb)) for k, mb in rec["crossover"])
            if [k for k, _ in got] != list(KEY_LADDER):
                raise ValueError(f"raced over {[k for k, _ in got]}, not {list(KEY_LADDER)}")
        except Exception as exc:  # noqa: BLE001 -- a bad record is refused, never raised
            logger.warning("refusing split-build crossover record %d: %s", i, exc)
            continue
        if key not in _CROSSOVER:
            _CROSSOVER[key] = got
            seeded += 1
    return seeded
