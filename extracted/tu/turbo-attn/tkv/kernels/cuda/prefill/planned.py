# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""One layer's int8 prefill, bound at boot for the native planner.

:func:`bind_prefill` loads every build a step of the layer can pick, measures the prices the choice
reads, and hands them over with the layer's tensors as a ``Planned`` (``_prefill_bind.h``). From
then on ``_prefill_planner.h`` turns a step's host lengths into launches with no Python, no torch
and no card memory of its own.
"""

from __future__ import annotations

import ctypes
import dataclasses

import torch

from tkv.kernels.cuda.prefill import choice
from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8
from tkv.kernels.cuda.prefill.predec_scratch import (
    predec_scratch_capacity,
    predec_window_is_auto,
    predec_window_keys,
    reserved_window_keys,
)


@dataclasses.dataclass(frozen=True)
class Bounds:
    """The longest step a layer is bound for."""

    rows: int
    seqs: int
    keys: int  # of one sequence
    splits: int = 1  # the most a caller asks for (a verify's own count)


def _build_tiles(flags) -> dict[int, dict]:
    predec = ti8._build_tile(choice.PREDEC, flags)
    return {
        choice.IN_LOOP: ti8._build_tile(choice.IN_LOOP, flags) or {},
        choice.VERIFY: ti8._build_tile(choice.VERIFY, flags),
        choice.PREDEC: predec,
        choice.PREDEC_WIDE: {**predec, "wide": 1},
    }


def _prices(geometry: dict, device, tiles: dict[int, dict], head_dim: int, flags):
    """Every price the choice can ask for: a step cannot stop to measure one."""
    in_loop, predec = tiles[choice.IN_LOOP] or None, tiles[choice.PREDEC]
    prices = choice.Prices()
    prices.in_loop = choice.costs(ti8.prefill_split_costs(geometry, device, in_loop))
    prices.predec = choice.costs(ti8.prefill_split_costs(geometry, device, predec))
    prices.crossover = choice.crossover(
        ti8.split_build_crossover(geometry, device, predec, in_loop, flags)
    )
    wide = choice.Costs()
    if ti8.wide_layout_serves(head_dim, predec):
        wide = choice.costs(ti8.prefill_split_costs(geometry, device, tiles[choice.PREDEC_WIDE]))
    return prices, wide


_ROWS_OUT = {False: 0, True: 1, "verify": 2}


def side_tables(centroids: torch.Tensor, *, vq_mode: bool, bit_width: int):
    """One side's LUT, unit and register table, and the decode its served builds are compiled for.

    A table can exist at a width whose served decode is the LUT (4 bits), so its kind alone names a
    build that no bake holds and that the served one was chosen over.
    """
    lut, _, unit, tab, kind = ti8._luts(centroids, vq_mode=vq_mode, bit_width=bit_width)
    return lut, unit, tab, ti8._served_kind(bit_width, vq_mode, kind, "auto")


def bind_prefill(
    *,
    kv_cache: torch.Tensor,
    layout: dict,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    k_bit_width: int,
    v_bit_width: int,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    bounds: Bounds,
    partials: int,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    softmax_scale: float | None = None,
    causal: bool = True,
    window_size_left: int | None = None,
    window_size_right: int | None = None,
    softcap: float = 0.0,
    alibi_slopes: torch.Tensor | None = None,
    sink: torch.Tensor | str | None = None,
    rel_bias: str | None = None,
    rel_extent: int = 0,
    ring=None,
    fresh_chunks: bool = False,
    splits_rows_out: bool | str = True,
    key_bytes: int | None = None,
):
    """Bind the layer whose cache is ``kv_cache``; returns the native ``Planned``.

    ``sink`` is the per-head logits, or ``"per_token"`` when each step brings its own; ``rel_bias``
    is ``"factors"`` or ``"logits"``. ``partials`` is the fp32 values a split may accumulate into
    and ``key_bytes`` the decoded keys' scratch (by default what this process reserved): the
    choices are made for them, and :attr:`Planned.scratch_bytes` counts both. ``splits_rows_out``:
    kernels of the caller's take the decode and verify rows of a mixed step, or ``"verify"`` rows alone.
    """
    from tkv.kernels import _devmod
    from tkv.kernels.cuda_prefill_split_combine import THREAD_WIDTHS, _get_module

    device = kv_cache.device
    if device.type != "cuda" or torch.cuda.is_current_stream_capturing():
        raise RuntimeError("a prefill is bound on its card, outside a graph capture")
    flags = ti8.launch_flags()
    k_bits, v_bits = int(k_bit_width), int(v_bit_width)
    requant = ti8.requant_side(k_bits, vq_mode_k) or ti8.requant_side(v_bits, vq_mode_v)
    fresh_s8 = bool(flags.prefill_int8_fresh_s8)
    forms = {None: 0, "logits": 2, "factors": ti8.factors_form()}
    k_lut, k_unit, k_tab, k_dec = side_tables(k_centroids, vq_mode=vq_mode_k, bit_width=k_bits)
    v_lut, v_unit, v_tab, v_dec = side_tables(v_centroids, vq_mode=vq_mode_v, bit_width=v_bits)

    host = _devmod.launch_host().prefill
    tiles = _build_tiles(flags)
    variants = {}
    for ident, build, one_sequence, bf16_chunk in host.variants(
        int(head_dim), requant, bounds.seqs, bounds.splits, fresh_chunks, fresh_s8
    ):
        tile = ti8.launch_tile(
            tiles[build], batch=1 if one_sequence else 2, ring=ring is not None, head_dim=head_dim,
            softcap=bool(softcap), alibi=alibi_slopes is not None, relbias=forms[rel_bias],
        )  # fmt: skip
        if bf16_chunk:
            tile = {k: v for k, v in tile.items() if k != "codec_only"}
        variants[ident] = ti8._module(int(head_dim), k_bits, v_bits, tile, k_dec, v_dec)

    geometry = dict(
        num_q_heads=int(num_q_heads), num_kv_heads=int(num_kv_heads), head_dim=int(head_dim),
        k_bit_width=k_bits, v_bit_width=v_bits,
    )  # fmt: skip
    prices, wide = _prices(geometry, device, tiles, int(head_dim), flags)
    pinned = flags.prefill_int8_split
    per_head = sink if isinstance(sink, torch.Tensor) else None
    facts = dict(
        max_rows=bounds.rows, max_seqs=bounds.seqs, max_keys=bounds.keys, max_splits=bounds.splits,
        head_dim=int(head_dim), k_bits=k_bits, v_bits=v_bits, num_q_heads=int(num_q_heads),
        num_kv_heads=int(num_kv_heads), requant=int(requant),
        window_left=-1 if window_size_left is None else int(window_size_left),
        window_right=-1 if window_size_right is None else int(window_size_right),
        causal=int(causal), sink=0 if sink is None else 1 if per_head is not None else 2,
        relbias=forms[rel_bias], rel_extent=int(rel_extent), splits_rows_out=_ROWS_OUT[splits_rows_out],
        fresh_chunks=int(fresh_chunks), fresh_s8=int(fresh_s8),
        window_build=int(bool(flags.prefill_int8_window_build)),
        pinned_splits=0 if pinned == "auto" else int(pinned),
        batch_invariant=int(bool(flags.accept_invariant)), window_keys=predec_window_keys(flags),
        widened_window=reserved_window_keys(device) if predec_window_is_auto(flags) else 0,
        key_bytes=predec_scratch_capacity(device) if key_bytes is None else int(key_bytes),
        partials=int(partials), sms=ti8._sm_count(device),
        split_budget=float(flags.prefill_int8_split_fidelity),
        prices=ctypes.string_at(ctypes.byref(prices), ctypes.sizeof(prices)),
        wide=ctypes.string_at(ctypes.byref(wide), ctypes.sizeof(wide)),
        rules=ctypes.string_at(ctypes.byref(choice.rules()), ctypes.sizeof(choice.Rules)),
        kv_cache=kv_cache, **{f: int(layout[f]) for f in _LAYOUT},
        softmax_scale=float(head_dim**-0.5 if softmax_scale is None else softmax_scale),
        softcap=float(softcap or 0.0), k_unit=float(k_unit), v_unit=float(v_unit),
        k_lut=k_lut, v_lut=v_lut,
        # A width with no register table: every build of it reads the LUT, and checks which it was given.
        k_tab=k_lut if k_tab is None else k_tab, v_tab=v_lut if v_tab is None else v_tab,
        sink_per_head=_fp32(per_head),
        alibi_slopes=_fp32(alibi_slopes), ring_q=ring and ring.q, ring_s=ring and ring.s,
        ring_tag=ring and ring.ring.tag, ring_w=int(ring.ring.w) if ring else 0,
        ring_entries=int(ring.ring.entries) if ring else 0,
    )  # fmt: skip
    return host.bind_layer(facts, variants, [_get_module(threads=t) for t in THREAD_WIDTHS])


_LAYOUT = ("k_packed_off", "v_packed_off", "k_norm_off", "v_norm_off")


def _fp32(t: torch.Tensor | None) -> torch.Tensor | None:
    return None if t is None else t.contiguous().to(torch.float32)
