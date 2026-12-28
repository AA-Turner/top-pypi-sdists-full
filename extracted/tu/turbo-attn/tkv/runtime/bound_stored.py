# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The bf16 prefill over stored keys, bound for a layer whose head size the int8 prefill does not serve.

It attends every step :mod:`tkv.runtime.bound_layer` holds no launches for: later chunks, all rows of a
mixed step, and verifies of more rows than the decode kernel takes. What it launches is chosen in C++ from
the step's host lengths (``_stored_plan.h``)."""

from __future__ import annotations

import ctypes
from typing import Any

import torch

from tkv.runtime import bound
from tkv.runtime.bound_plan import LayerShape, stored_extent
from tkv.runtime.core_features import score_mod_kwargs


def add_to(
    layer: Any, core: Any, *, cache: torch.Tensor, step: Any, relbias: int, sink, bounds, rows: int, reserved,
    choosers: dict, before, after, scratch: torch.Tensor,
) -> None:  # fmt: skip
    """Let ``layer`` plan its steps of up to ``rows`` rows over ``step``'s tensors.

    ``reserved``: the fp32 partials and the bytes of decoded keys the launches are chosen for. ``choosers``
    holds what the layers of one step share. ``relbias`` is the form of the bias, 0 for none."""
    from tkv.kernels import devmod as _devmod
    from tkv.kernels.cuda.prefill import bf16_stored, choice, stored_events, stored_prices
    from tkv.kernels.cuda.prefill import turbo_attn_bf16_paged as bf16
    from tkv.kernels.cuda.prefill.stored_scratch import limit_rows
    from tkv.kernels.cuda_compress_store import layout_of_cache, slot_section
    from tkv.kernels.cuda_prefill_split_combine import THREAD_WIDTHS
    from tkv.kernels.cuda_prefill_split_combine import get_module as _get_module
    from tkv.runtime.attend.bf16_stored_route import _pin
    from tkv.runtime.layout import NORM_BYTES

    attend, impl = core._prefill_attend, core._prefill_attend._impl
    attend._ensure_init(cache.device)
    attend._ensure_codec_tables(cache.device)
    wide, heads, kv_heads = core._d_pad, core._num_heads, core._num_kv_heads
    k_bits, v_bits = int(core._k_bw), int(core._v_bw)
    pairs = bool(attend._vq_mode_k), bool(attend._vq_mode_v)
    why = bf16_stored.unsupported_reason(
        head_dim=wide, k_bits=k_bits, v_bits=v_bits, vq_mode_k=pairs[0], vq_mode_v=pairs[1],
        q_dtype=torch.bfloat16,
    )  # fmt: skip
    if core._ring is not None:
        why = "a ring of recent rows"
    if why is not None:
        raise bound.BindRefused(f"the native prefill over stored keys does not read {why}")

    _, _, _, _, k_packed, v_packed = core.layout_offsets
    at = layout_of_cache(cache, kv_heads, k_packed, v_packed)
    slots, tail = cache.shape[:2], at["norm_stride"]

    def codes(off: int, width: int) -> torch.Tensor:
        held = slot_section(cache, off, kv_heads * width, tail, False)
        return held.reshape(*slots, kv_heads, width).view(torch.int32)

    def norms(off: int) -> torch.Tensor:
        held = slot_section(cache, off, kv_heads * NORM_BYTES, tail, True)
        return held.view(torch.bfloat16).reshape(*slots, kv_heads)

    held = bf16_stored.StoredRows(
        norms(at["k_norm_off"]), norms(at["v_norm_off"]), attend._k_cent, attend._v_cent, k_bits, v_bits, *pairs
    )  # fmt: skip

    mods = score_mod_kwargs(core, impl, cache.device)
    mods.pop("rel_bias", None)
    form = dict(
        head_dim=wide, softcap="softcap" in mods, alibi="alibi_slopes" in mods, relbias_mode=relbias
    )
    plain = bf16._get_module(**form)
    coded = bf16._get_module(
        **form, kv_fmt=bf16.KV_FMT_STORED, k_bits=k_bits, v_bits=v_bits, k_pairs=pairs[0], v_pairs=pairs[1]
    )  # fmt: skip

    pin, invariant = _pin(1)
    window = core._sliding_window
    left = -1 if window is None else int(window) - 1
    shape = LayerShape(heads, kv_heads, wide)
    extent = stored_extent(
        shape, rows, bounds.seqs, bounds.keys, partials=reserved[0], key_bytes=reserved[1]
    )
    geometry = {"num_q_heads": heads, "num_kv_heads": kv_heads, "head_dim": wide}
    prices = stored_prices.prices(
        device=cache.device, **geometry, k_bits=k_bits, v_bits=v_bits, k_pairs=pairs[0], v_pairs=pairs[1]
    )  # fmt: skip
    if prices is None:
        stored_events.note(
            stored_events.NO_PRICES, f"a bound layer of {geometry}, {k_bits=}, {v_bits=}"
        )
    most = limit_rows(device=cache.device, **geometry)
    ask = choice.StoredAsk(
        0, heads, kv_heads, extent.key_tile, left, 1,
        torch.cuda.get_device_properties(cache.device).multi_processor_count, 0,
        int(invariant or window is not None or sink is not None), extent.room_keys, min(extent.room_rows, most), pin,
    )  # fmt: skip
    key = tuple(
        None if x is None else ctypes.string_at(ctypes.byref(x), ctypes.sizeof(x))
        for x in (ask, prices)
    )
    host = _devmod.launch_host().layer
    if key not in choosers:
        choosers[key] = host.StoredChooser(*key, most)
    layer._native.stored_with(
        plain, coded, [_get_module(threads=t) for t in THREAD_WIDTHS], step,
        k=codes(0, k_packed), v=codes(at["v_packed_off"], v_packed), codes=list(held.launch_args()[:6]),
        chooser=choosers[key],
        sink=sink,
        # The query's rotation carries the model's softmax scale.
        scale=1.0, causal=True, window_left=left, window_right=-1 if window is None else 0,
        max_rows=rows, max_seqs=bounds.seqs, max_keys=bounds.keys, verifies_only=not bounds.prefill,
        need=int(choice.library().stored_scratch(extent)), before=before._handle,
        after=None if after is None else after._handle, scratch=scratch, **mods,
    )  # fmt: skip


__all__ = ["add_to"]
