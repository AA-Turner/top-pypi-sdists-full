# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""A draft block's attention bound at boot: its rows over their sequence's committed keys and over the
block's own, which the step reads from their bf16 rows and never stores.

The card's lengths say where a sequence's committed keys end, so launches bound for a longer length serve
every shorter one, and what lies in the cache past that end is never read.
"""

from __future__ import annotations

import dataclasses
import math
from typing import Any

import torch

from tkv.runtime import bound
from tkv.runtime.bound_layer import BoundLayer, Operands, StepBinder, _built, _reads_stored_keys
from tkv.runtime.bound_plan import SCRATCH_ALIGN, Bounds, LayerShape, aligned

#: The most parts one row's keys are cut into, and the fewest keys of a part: past either, summing the
#: parts costs more than the shorter walks save.
MAX_SPLITS, MIN_SPLIT_KEYS = 16, 128


#: As the keys a row reads to its right (``wsr`` of the int8 prefill): what the causal flag says, over a left
#: side counted from the sequence's first row.
WINDOW_FROM_FIRST_ROW = -2


@dataclasses.dataclass(frozen=True)
class Block:
    """Which keys a row of the block attends."""

    #: Hides from a row the block's rows after it.
    causal: bool
    #: Keys either side of a row's own position, or for a causal row itself and those before it. None: all.
    window: int | None = None
    #: The window is of the keys before the block's first row, the same for every row.
    from_block: bool = False

    @property
    def sides(self) -> tuple[int | None, int | None]:
        "Keys a row reads to its left and right."
        if self.window is None:
            return None, None
        if self.from_block:
            return self.window, WINDOW_FROM_FIRST_ROW
        return (self.window - 1, 0) if self.causal else (self.window, self.window)

    def reach(self, rows: int, keys: int) -> int:
        "The most keys a row walks, in a step whose sequences hold up to ``keys``."
        return keys if self.window is None else min(keys, self.window + rows)


def splits_of(seqs: int, kv_heads: int, sms: int, keys: int) -> int:
    """Parts each row's ``keys`` are walked in: the power of two that comes nearest to a launch per
    multiprocessor."""
    wanted = sms / max(1, seqs * kv_heads)
    if wanted <= 1:
        return 1
    most = min(1 << round(math.log2(wanted)), MAX_SPLITS)
    while most > 1 and keys // most < MIN_SPLIT_KEYS:
        most //= 2
    return most


def block_scratch_bytes(shape: LayerShape, bounds: Bounds, *, sms: int) -> int:
    """The most scratch a block's step takes: its turned rows, and the parts of its answers."""
    rows = bounds.seqs * max(bounds.widths)
    turned = aligned(2 * rows * shape.heads * shape.width) * 2
    turned += aligned(2 * rows * shape.kv_heads * shape.width) * 2
    parts = max(
        splits_of(n, shape.kv_heads, sms, bounds.keys) * n * max(bounds.widths) * shape.heads
        for n in bounds.batches
    )
    return turned + 4 * parts * (shape.width + 1) + 16 * SCRATCH_ALIGN


def bind_block(
    binder: StepBinder,
    core: Any,
    at: Operands,
    block: Block,
    *,
    sink: torch.Tensor | None = None,
    scratch: torch.Tensor | None = None,
) -> BoundLayer:
    """Bind ``block``'s attention over ``core``'s cache for the sequence counts, widths and lengths of the
    binder. ``at.k`` and ``at.v`` are the block's own. A step's host length may be above the true one."""
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags
    from tkv.runtime.attend.turbo_prefill_paged_loader import turbo_prefill_from_paged_cache_varlen

    _reads_stored_keys(core)
    if not launch_flags().prefill_int8:
        raise bound.BindRefused(
            "a block's own keys are read by the int8 prefill, which is switched off"
        )
    core._bind_cache_layout(at.cache)
    attend, device = core._prefill_attend, at.q.device
    attend._ensure_init(device)
    attend._ensure_codec_tables(device)
    if core._rotation_state is None:
        core._build_rotation_state(device)
    turn, views = core._rotation_state, core.cache_views(at.cache)
    scratch = binder.scratch if scratch is None else scratch
    sms = torch.cuda.get_device_properties(device).multi_processor_count
    left, right = block.sides
    padded = core._head_size != core._d_pad

    def step(seqs: int, width: int, length: int) -> None:
        n, view, meta = seqs * width, binder._view(seqs, width, length), binder.meta

        def rows(heads: int) -> torch.Tensor:
            return torch.empty(n, heads, core._d_pad, dtype=torch.bfloat16, device=device)

        q, k, v = rows(core._num_heads), rows(core._num_kv_heads), rows(core._num_kv_heads)
        turn.rotate_q_into(at.q[:n], q)
        turn.rotate_kv_fresh_into(at.k[:n], at.v[:n], k, v)
        out = rows(core._num_heads) if padded else at.out[:n]
        cached = meta.cached_len[:seqs]
        got = turbo_prefill_from_paged_cache_varlen(
            q,
            at.cache,
            view.seq_lens,
            view.block_table,
            view.query_start_loc,
            num_kv_heads=core._num_kv_heads,
            head_dim=core._d_pad,
            k_packed_dim=core.layout_offsets[4],
            v_packed_dim=core.layout_offsets[5],
            k_centroids=attend._k_cent,
            v_centroids=attend._v_cent,
            k_bit_width=core._k_bw,
            v_bit_width=core._v_bw,
            vq_mode_k=attend._vq_mode_k,
            vq_mode_v=attend._vq_mode_v,
            causal=block.causal,
            softmax_scale=1.0,  # the queries' rotation carries it
            window_size_left=left,
            window_size_right=right,
            prefill_offsets=core.prefill_offsets,
            k_packed_paged=views.prefill_k_packed_i32,
            v_packed_paged=views.prefill_v_packed_i32,
            k_norms_paged=views.prefill_k_norms_bf16,
            v_norms_paged=views.prefill_v_norms_bf16,
            cu_seqlens_k_i32=view._tq_cu_seqlens_k_i32,
            block_table_i32=view.block_table,
            s_kv_py=length,
            min_q_py=width,
            learnable_sink=sink,
            num_splits=splits_of(seqs, core._num_kv_heads, sms, block.reach(width, length)),
            fresh_key=k,
            fresh_value=v,
            fresh_cached_len=cached,
            fresh_off=meta.fresh_off[:seqs],
            out=out,
        )
        if got.data_ptr() != out.data_ptr():
            raise bound.BindRefused("the block's attention answers in a buffer of its own")
        if core._o_proj_folded:
            if padded:
                raise bound.BindRefused("a folded projection behind a padded head")
        elif padded:
            turn.rotate_output_from(out, at.out[:n])
        else:
            turn.rotate_output(at.out[:n])

    held = []
    for seqs in binder.bounds.batches:
        for width in binder.bounds.widths:
            for upto, _ in binder.buckets:
                # The prefill decodes no key past the host's length, so that is the longest one held.
                def one(seqs=seqs, width=width, upto=upto) -> None:
                    step(seqs, width, upto)

                with bound.stated_for(0):  # its scratch counts the parts it names itself
                    handle = _built(one, lambda one=one: bound.bind(one, scratch=scratch))
                held.append((seqs, width, upto, handle))
    layer = BoundLayer(core, device, at, held)
    layer._keep += [binder, scratch, sink]
    return layer


__all__ = ["Block", "bind_block", "block_scratch_bytes", "splits_of"]
