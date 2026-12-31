# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Decode cells of the shared-latent (MLA) single-token kernel.

The MLA entry (:func:`tkv.kernels.turbo_attn_decode_mla.tq_mla_batch_decode`)
picks its ``(num_splits, tile_tokens)`` the way the per-head decode does: a
boot sweep (:func:`warm_mla_decode`) times every cell of the layer shape's
ladder through the shared sweep (``_run_autotune``: prune, confirm, held picks)
on an L2-cold scratch slab, keyed on ``(batch, bucket)``, and persists the
table beside the per-head ones. Dispatch (:func:`mla_decode_pick`) reads it;
with no table it falls back to the body's no-table pick.

A cell is ``(kind, splits, tile_tokens, min_blocks, hpw)``. The wide body
(an fp16-exact table at a 512-wide latent) sweeps its tile axis
(``MLA_WIDE_TILE_TOKENS``: token groups and ring depth) and the split ceiling
it sizes its live splits under; the latent body sweeps its split count at its
own tile. The stream-K body is one cell: its grid is the device's resident
CTAs and its work split follows the live lengths.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import torch

from tkv.kernels.turbo_attn_decode import DECODE_HPW_MMA

#: Fingerprint -> table, the process's view of each shape's decode cells.
_TABLES: dict[tuple, dict] = {}


@dataclass(frozen=True)
class MlaDecodeShape:
    """What a shared-latent decode cell is measured for."""

    num_heads: int
    gqa_ratio: int
    nope_head_dim: int
    rope_head_dim: int
    k_bit_width: int
    page_size: int
    wide: bool
    #: ``table_grid_fingerprint_fields`` of the layer's table: a table whose
    #: one-term arm the wide body runs is measured and served apart.
    grid: tuple = ()
    #: Whether the stream-K body serves the layer (one more cell).
    streamk: bool = False

    @property
    def head_groups(self) -> int:
        return self.num_heads // self.gqa_ratio


def mla_decode_shape(
    *,
    num_heads: int,
    nope_head_dim: int,
    rope_head_dim: int,
    k_bit_width: int,
    page_size: int,
    k_centroids: torch.Tensor,
    kv_cache: torch.Tensor | None = None,
) -> MlaDecodeShape:
    """The shape a layer's single-token decode launches: its CTA head count and
    whether it runs the wide body (with ``kv_cache``, exactly the launch's
    test; without, its geometry and table)."""
    from tkv.kernels.turbo_attn_decode_mla import (
        default_mla_gqa_ratio,
        mla_streamk_geometry,
        mla_streamk_ready,
        mla_wide_geometry,
        mla_wide_ready,
    )

    g = default_mla_gqa_ratio(int(num_heads))
    geom = dict(gqa_ratio=g, nope_head_dim=int(nope_head_dim), rope_head_dim=int(rope_head_dim))
    if kv_cache is not None:
        wide = mla_wide_ready(**geom, kv_cache=kv_cache)
    else:
        wide = mla_wide_geometry(**geom)
    grid = (table_grid_fields(k_centroids) or ()) if wide else ()
    sk = dict(
        gqa_ratio=g,
        nope_head_dim=int(nope_head_dim),
        rope_head_dim=int(rope_head_dim),
        k_bit_width=int(k_bit_width),
        page_size=int(page_size),
    )
    streamk = (
        mla_streamk_ready(**sk, kv_cache=kv_cache)
        if kv_cache is not None
        else mla_streamk_geometry(**sk)
    )
    return MlaDecodeShape(
        num_heads=int(num_heads),
        gqa_ratio=g,
        nope_head_dim=int(nope_head_dim),
        rope_head_dim=int(rope_head_dim),
        k_bit_width=int(k_bit_width),
        page_size=int(page_size),
        wide=bool(wide) and bool(grid),
        grid=grid,
        streamk=bool(streamk),
    )


#: codec_table_identity -> (weakref to the table, its revision, its grid
#: fields). The read syncs, so a launch takes it once per table state; the
#: entry dies with its table, so no later table at that address inherits it.
_GRID: dict = {}


def table_grid_fields(table: torch.Tensor) -> tuple | None:
    """``table_grid_fingerprint_fields`` of a shared latent's (scalar K) table,
    read once per table state; None for a table first seen under capture."""
    import weakref

    from tkv.core import codec_table_identity, codec_table_revision
    from tkv.runtime._autotune_table_grid import table_grid_fingerprint_fields

    ident = codec_table_identity(table)
    rev = codec_table_revision(table, "shared-latent table")
    hit = _GRID.get(ident)
    if hit is not None and hit[0]() is table and hit[1] == rev:
        return hit[2]
    if table.is_cuda and torch.cuda.is_current_stream_capturing():
        return None
    ops = SimpleNamespace(k_centroids=table, vq_mode_k=False, vq_mode_v=True)
    fields = table_grid_fingerprint_fields(SimpleNamespace(_ops=ops))
    _GRID[ident] = (weakref.ref(table, lambda _r, k=ident: _GRID.pop(k, None)), rev, fields)
    return fields


#: The cell kind of the latent body on a shape the wide body can also serve.
MLA_LATENT_CELL = "mla_latent"
#: The cell kind of the stream-K body (its splits field is unused: 0).
MLA_STREAMK_CELL = "mla_streamk"


def mla_decode_cells(shape: MlaDecodeShape) -> list[tuple[str, int, int, int, int]]:
    """Return the cells a sweep times for ``shape``: on a shape the wide body
    can serve, its tiles and the latent body's, so the pick is the faster."""
    from tkv.kernels.turbo_attn_decode_mla import MLA_WIDE_TILE_TOKENS
    from tkv.runtime._autotune_cache import _VARIANT_SPLITK
    from tkv.runtime._autotune_ladder import _AUTOTUNE_SPLITS, _AUTOTUNE_WIDE_SPLITS

    splits = (*_AUTOTUNE_SPLITS, *_AUTOTUNE_WIDE_SPLITS)
    bodies = [(_VARIANT_SPLITK, MLA_WIDE_TILE_TOKENS)] if shape.wide else []
    bodies.append((MLA_LATENT_CELL if shape.wide else _VARIANT_SPLITK, (shape.gqa_ratio,)))
    cells = [
        (kind, int(s), int(tt), 0, DECODE_HPW_MMA)
        for kind, tiles in bodies
        for tt in tiles
        for s in splits
    ]
    if shape.streamk:
        cells.append((MLA_STREAMK_CELL, 0, 16, 0, DECODE_HPW_MMA))
    return cells


def _source_digest() -> str:
    "Digest of the decode kernel sources and this module: the codegen's inputs."
    here = Path(__file__).resolve()
    kernels = here.parents[2] / "kernels"
    h = hashlib.sha256()
    names = sorted(
        p
        for p in kernels.iterdir()
        if p.name.startswith("_turbo_attn") and p.suffix in (".cu", ".cuh", ".h")
    )
    for p in (*names, kernels / "turbo_attn_decode_mla.py", here):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


_SOURCE_DIGEST: str | None = None


def mla_fingerprint(shape: MlaDecodeShape, device: torch.device) -> tuple:
    "Return the table identity of ``shape`` on ``device``."
    global _SOURCE_DIGEST
    from tkv.runtime._autotune_cache import _SWEEP_DOMAIN_ID, _UNIDENTIFIED_ID

    if _SOURCE_DIGEST is None:
        try:
            _SOURCE_DIGEST = _source_digest()
        except OSError:
            _SOURCE_DIGEST = _UNIDENTIFIED_ID
    props = torch.cuda.get_device_properties(device)
    build = (
        f"mla{_SOURCE_DIGEST}+swp{_SWEEP_DOMAIN_ID}"
        if _SWEEP_DOMAIN_ID is not None and not _SOURCE_DIGEST.startswith("unidentified")
        else _UNIDENTIFIED_ID
    )
    return (
        "mla-decode",
        props.name,
        int(props.multi_processor_count),
        f"sm{props.major}{props.minor}",
        int(shape.num_heads),
        int(shape.gqa_ratio),
        int(shape.nope_head_dim),
        int(shape.rope_head_dim),
        int(shape.k_bit_width),
        int(shape.page_size),
        "wide" if shape.wide else "latent",
        *(("streamk",) if shape.streamk else ()),
        *shape.grid,
        build,
    )


def _table_for(fp: tuple) -> dict:
    hit = _TABLES.get(fp)
    if hit is None:
        from tkv.runtime._autotune_cache import _load_cached_table, _stream_capturing
        from tkv.runtime._autotune_first_use import first_use_refused

        if _stream_capturing() or first_use_refused("mla " + " ".join(map(str, fp[1:-1]))):
            return {}
        hit = _load_cached_table(fp) or {}
        _TABLES[fp] = hit
    return hit


def _lookup(table: dict, batch: int, max_seq_len: int) -> tuple[str, int, int, int, int]:
    "The row a (batch, length) resolves to, as the per-head decode's lookup."
    from tkv.runtime._autotune_dispatch import _seq_len_bucket
    from tkv.runtime.autotune import _bucket_holding_batch

    target = _seq_len_bucket(max_seq_len)
    buckets = sorted({blen for (_, blen) in table})
    bucket = next((b for b in buckets if b >= target), buckets[-1])
    bucket = _bucket_holding_batch(table, buckets, bucket, batch)
    keys = sorted(b for (b, blen) in table if blen == bucket)
    nearest = min(keys, key=lambda k: (abs(k - batch), k))
    return table[(nearest, bucket)]


def static_tile_tokens(*, wide: bool, gqa_ratio: int) -> int:
    "The tile a launch with a fixed split count and no tile runs."
    if wide:
        from tkv.runtime.autotune import _STATIC_MMA_TILE_TOKENS

        return int(_STATIC_MMA_TILE_TOKENS)
    return int(gqa_ratio)


def _static_pick(
    shape: MlaDecodeShape, device: torch.device, batch: int, max_seq_len: int
) -> tuple[int, int, str]:
    """The no-table pick: the stream-K body where it serves; else the wide body
    takes the per-head tensor-core body's (one wave of two CTAs per SM, its
    split ceiling; it sizes live splits itself), the latent body its split
    heuristic."""
    from tkv.kernels.turbo_attn_decode_mla import (
        device_sm_count,
        latent_mma_defines,
        mla_auto_num_splits,
    )
    from tkv.libtkv import load_capi

    capi = load_capi()
    if capi is not None:
        sms = 1 if shape.streamk else device_sm_count(device)
        body_id, splits, tt = capi.plan_mla_decode(
            int(batch),
            int(max_seq_len),
            int(shape.num_heads),
            int(shape.gqa_ratio),
            int(sms),
            1 if shape.wide else 0,
            1 if shape.streamk else 0,
            1 if latent_mma_defines() else 0,
        )
        body_name = ("latent", "wide", "streamk")[body_id]
        return int(splits), int(tt), body_name

    if shape.streamk:
        return 0, 16, "streamk"
    sms = device_sm_count(device)
    if shape.wide:
        from tkv.runtime.autotune import _STATIC_MMA_CTAS_PER_SM

        grid = max(1, batch * shape.head_groups)
        target = -(-_STATIC_MMA_CTAS_PER_SM * sms // grid)
        splits = 1 << max(0, math.ceil(math.log2(max(1, target))))
        return (
            min(splits, 256),
            static_tile_tokens(wide=True, gqa_ratio=shape.gqa_ratio),
            "wide",
        )
    return (
        mla_auto_num_splits(max_seq_len, batch, shape.num_heads, sms, groups=shape.head_groups),
        static_tile_tokens(wide=False, gqa_ratio=shape.gqa_ratio),
        "latent",
    )


def mla_decode_pick(
    shape: MlaDecodeShape, device: torch.device, *, batch: int, max_seq_len: int
) -> tuple[int, int, str]:
    """Return ``(num_splits, tile_tokens, body)`` for one launch of ``shape``;
    body is "streamk", "wide" or "latent"."""
    from tkv.runtime.autotune import decode_pick_batch

    batch = decode_pick_batch(batch)
    table = _table_for(mla_fingerprint(shape, device))
    if not table:
        return _static_pick(shape, device, batch, max_seq_len)
    kind, splits, tt, _mb, _hpw = _lookup(table, batch, max_seq_len)
    if kind == MLA_STREAMK_CELL:
        return 0, int(tt), "streamk"
    wide = bool(shape.wide) and kind != MLA_LATENT_CELL
    return int(splits), int(tt), "wide" if wide else "latent"


def _scratch_slab(
    shape: MlaDecodeShape, device: torch.device, pages: int, slot_bytes: int
) -> torch.Tensor:
    """A slab of well-formed slots: random codes, a positive bf16 norm and a
    small bf16 tail, so every timed walk runs finite arithmetic."""
    from tkv.kernels.turbo_attn_decode_mla import mla_slot_layout

    kv = torch.randint(
        0, 256, (pages, shape.page_size, slot_bytes), dtype=torch.uint8, device=device
    )
    _po, norm_off, rope_off, _pd = mla_slot_layout(
        shape.nope_head_dim, shape.rope_head_dim, shape.k_bit_width
    )
    flat = kv.view(-1, slot_bytes)
    n = flat.shape[0]
    norms = (torch.rand(n, 1, device=device) * 0.8 + 0.2).bfloat16().view(torch.uint8)
    flat[:, norm_off : norm_off + 2] = norms
    tail = (torch.randn(n, shape.rope_head_dim, device=device) * 0.1).bfloat16().view(torch.uint8)
    flat[:, rope_off : rope_off + 2 * shape.rope_head_dim] = tail
    return kv


def _time_mla_call(
    shape: MlaDecodeShape,
    k_centroids: torch.Tensor,
    wrapper,
    kv_cache,
    batch: int,
    splits: int,
    seq_len: int,
    n_iter: int,
    kind: str = "",
    tile_tokens: int = 0,
    min_blocks_per_sm: int | None = None,
    hpw: int | None = None,
    repeats: int | None = None,
    prune_ms: float | None = None,
    window_ms: float | None = None,
    spread_out: list[float] | None = None,
) -> float:
    "Times one MLA decode cell (the sweep's ``TimeDecodeCall``), L2-cold as the per-head sweep."
    from tkv.kernels.page_metadata import prepare_mla_decode_pages
    from tkv.kernels.turbo_attn_decode_mla import tq_mla_batch_decode
    from tkv.runtime._autotune_timing import (
        _AUTOTUNE_SHORTLIST_WINDOW_MS,
        _AUTOTUNE_TIMING_REPEATS,
        _l2_bytes,
        _rotation_count,
        _time_rotated,
    )

    BS = int(kv_cache.shape[1])
    pps = (seq_len + BS - 1) // BS
    call_pages = batch * pps
    if call_pages > kv_cache.shape[0]:
        raise RuntimeError(
            f"mla autotune: batch={batch} x pages_per_seq={pps} exceeds {kv_cache.shape[0]} pages"
        )
    device = kv_cache.device
    H = shape.num_heads
    q_nope = torch.randn(batch, H, shape.nope_head_dim, device=device).mul_(0.1).bfloat16()
    q_rope = torch.randn(batch, H, shape.rope_head_dim, device=device).mul_(0.1).bfloat16()
    seq_lens = torch.full((batch,), seq_len, dtype=torch.int32, device=device)
    rotation = _rotation_count(
        call_pages * BS * int(kv_cache.shape[2]),
        int(kv_cache.shape[0]) // call_pages,
        _l2_bytes(device),
    )
    items = []
    for r in range(rotation):
        table = torch.arange(
            r * call_pages, (r + 1) * call_pages, dtype=torch.int32, device=device
        ).view(batch, pps)
        items.append((table, prepare_mla_decode_pages(table, seq_lens, BS)))
    out = torch.empty(batch, H, shape.nope_head_dim, dtype=torch.float32, device=device)

    sk = kind == MLA_STREAMK_CELL

    def _call_one(item):
        table, pages = item
        tq_mla_batch_decode(
            q_nope,
            q_rope,
            kv_cache,
            k_centroids,
            table,
            seq_lens,
            scale=0.05,
            page_size=BS,
            k_bit_width=shape.k_bit_width,
            out=out,
            num_splits=None if sk else int(splits),
            gqa_ratio=shape.gqa_ratio,
            tile_tokens=None if sk else int(tile_tokens),
            max_seq_len=int(seq_len),
            page_metadata=pages,
            body="streamk"
            if sk
            else "latent"
            if kind == MLA_LATENT_CELL
            else "wide"
            if shape.wide
            else None,
        )

    return _time_rotated(
        _call_one,
        items,
        n_iter,
        repeats=_AUTOTUNE_TIMING_REPEATS if repeats is None else repeats,
        prune_ms=prune_ms,
        window_ms=_AUTOTUNE_SHORTLIST_WINDOW_MS if window_ms is None else window_ms,
        spread_out=spread_out,
    )


#: Scratch ceiling of the sweep's slab; a cell past it is reported, not timed.
_SCRATCH_MAX_BYTES = 1 << 30


def warm_mla_decode(
    shape: MlaDecodeShape,
    k_centroids: torch.Tensor,
    device: torch.device,
    *,
    max_context_len: int = 0,
) -> dict:
    """Measure (or load) the decode cells of ``shape`` on ``device`` and serve them.

    Buckets stop at the deployment's context (``max_context_len``, else
    ``TKV_AUTOTUNE_MAX_CONTEXT``); batches at ``TKV_AUTOTUNE_MAX_BATCH``. A
    table on disk that already holds every wanted cell is served as is; one
    that holds some is topped up. Returns the served table.
    """
    from tkv.config import tkv_flags
    from tkv.kernels.turbo_attn_decode_mla import device_sm_count, mla_slot_bytes
    from tkv.runtime._autotune_cache import _load_cached_table, _save_cached_table
    from tkv.runtime._autotune_sweep import _batch_grid, _run_autotune, batch_in_bucket
    from tkv.runtime._autotune_warm import _resolve_warm_seq_len_buckets

    device = torch.device(device)
    fp = mla_fingerprint(shape, device)
    existing = _load_cached_table(fp) or {}
    buckets = _resolve_warm_seq_len_buckets(max_context_len)
    cap = int(tkv_flags().autotune_max_batch or 0)
    batches = _batch_grid(cap if cap > 0 else None)
    wanted = {(b, k) for k in buckets for b in batches if batch_in_bucket(b, k)}
    if wanted <= set(existing):
        _TABLES[fp] = existing
        return existing
    slot = mla_slot_bytes(shape.nope_head_dim, shape.rope_head_dim, shape.k_bit_width)
    page_bytes = shape.page_size * slot
    need = max(b * ((k + shape.page_size - 1) // shape.page_size) for b, k in wanted)
    # Twice the largest cell where it fits, so consecutive calls can read
    # disjoint (L2-cold) ranges.
    pages = max(need, min(2 * need, _SCRATCH_MAX_BYTES // page_bytes))
    slab = _scratch_slab(shape, device, pages, slot)
    target = SimpleNamespace(
        _core=SimpleNamespace(
            _num_kv_heads=shape.head_groups,
            _num_heads=shape.num_heads,
            _sliding_window=0,
            _device=device,
        ),
        _num_sms=device_sm_count(device),
        _splitk_fn=True,
    )
    table = _run_autotune(
        target,
        slab,
        tuple(buckets),
        existing_table=existing,
        time_call=partial(_time_mla_call, shape, k_centroids),
        ladder=mla_decode_cells(shape),
    )
    del slab
    if table:
        _save_cached_table(fp, table)
    _TABLES[fp] = table
    return table


def _install() -> None:
    import sys

    from tkv.kernels import turbo_attn_decode_mla

    turbo_attn_decode_mla.install_decode_cells(sys.modules[__name__])


_install()
