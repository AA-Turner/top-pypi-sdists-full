# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""What a bound attention layer takes of a step's scratch, from its shape and the longest step alone.

:mod:`tkv.runtime.bound_layer` reserves what a live layer needs, with the split counts it was tuned to.
A plan made with no card asks :func:`scratch_ceiling`: the same sum at the most splits any tuning may pick.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterable

from tkv.runtime._autotune_dispatch import mtp_verify_most_splits
from tkv.runtime.memory_plan_transients import (
    decode_oscar_scratch_bytes,
    decode_partials_bytes,
    decode_partials_worst_cell,
)

#: Alignment of each buffer carved from a step's scratch.
SCRATCH_ALIGN = 256
#: Buffers one layer's step may ask for; each is rounded up to the alignment.
MAX_BUFFERS = 16


def aligned(size: int) -> int:
    return -(-size // SCRATCH_ALIGN) * SCRATCH_ALIGN


@dataclasses.dataclass(frozen=True)
class Bounds:
    """The steps a layer is bound for."""

    rows: int  # of a step
    keys: int  # of a sequence
    #: Sequence counts of a decode or verify step, and rows of each: 1, and the verify width.
    batches: tuple[int, ...]
    widths: tuple[int, ...] = (1,)
    #: Whether prefill and mixed steps are served, of up to ``max(batches)`` sequences.
    prefill: bool = True

    @property
    def seqs(self) -> int:
        return max(self.batches)


@dataclasses.dataclass(frozen=True)
class LayerShape:
    """A layer's heads, and their width in the cache."""

    heads: int
    kv_heads: int
    width: int
    #: The model's heads are narrower than ``width``, so outputs are turned back into a buffer.
    padded: bool = False


def rows_scratch_bytes(
    shape: LayerShape,
    seqs: int,
    width: int,
    *,
    decode: Iterable[tuple[int, int]],
    verify: Iterable[tuple[int, int]],
) -> int:
    """Scratch of any step of up to ``seqs`` sequences of up to ``width`` rows, which split their keys
    as the ``(sequences, splits)`` say."""
    partials = max(decode_partials_bytes(b, ns, shape.heads, shape.width) for b, ns in decode)
    if width > 1:
        most = max(
            decode_partials_bytes(b, ns, shape.heads, shape.width, width) for b, ns in verify
        )
        partials = max(partials, most)
    staged = decode_oscar_scratch_bytes(seqs, shape.heads + 2 * shape.kv_heads, shape.width, width)
    return partials + staged + MAX_BUFFERS * SCRATCH_ALIGN


def work_list_bytes(seqs: int) -> int:
    "Bytes that hold the decode work lists of any step of up to ``seqs`` sequences."
    from tkv.runtime._autotune_ladder import _AUTOTUNE_SPLITS, _AUTOTUNE_WIDE_SPLITS
    from tkv.runtime.decode_plan import plan_rows

    return 16 * plan_rows(int(seqs), max(*_AUTOTUNE_SPLITS, *_AUTOTUNE_WIDE_SPLITS))


def tables_bytes(bounds: Bounds, pages: int) -> int:
    """What the steps of ``bounds`` share over a page table of ``pages`` a sequence: their page lists,
    their work lists and the row offsets of a uniform step."""
    ints = (
        bounds.seqs + 1,
        bounds.seqs * pages,
        bounds.seqs,
        *(bounds.seqs + 1 for _ in bounds.widths),
    )
    return sum(aligned(4 * n) for n in ints) + aligned(work_list_bytes(bounds.seqs))


def turned_bytes(shape: LayerShape, rows: int, *, fresh: bool) -> int:
    """The rotated rows of a prefill: queries, a padded layer's outputs and, where a chunk is attended
    before it is stored (``fresh``), its keys and values."""
    row = 2 * shape.width
    held = aligned(rows * shape.heads * row) * (2 if shape.padded else 1)
    return held + (2 * aligned(rows * shape.kv_heads * row) if fresh else 0)


def _by_int8(width: int) -> bool:
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import HEAD_DIMS

    return int(width) in HEAD_DIMS


def prefill_reads_stored_keys(width: int) -> bool:
    """Whether a native prefill reads the keys of a cache of this head width: a bound layer then serves every
    step its bounds allow."""
    from tkv.kernels.cuda.prefill.bf16_stored import HEAD_DIMS

    return _by_int8(width) or int(width) in HEAD_DIMS


def stored_extent(
    shape: LayerShape, rows: int, seqs: int, keys: int, *, partials: int, key_bytes: int
):
    """The longest step of the bf16 prefill over stored keys, and what of the reserved ``partials`` (fp32
    values) and ``key_bytes`` its choices are made for."""
    from tkv.config import tkv_flags
    from tkv.kernels.cuda.prefill import choice
    from tkv.kernels.cuda.prefill.stored_scratch import decoded_key_bytes
    from tkv.kernels.cuda.prefill.turbo_attn_bf16_paged import default_tile

    pinned = tkv_flags().prefill_cute_split
    return choice.StoredExtent(
        rows=int(rows),
        seqs=int(seqs),
        keys=int(keys),
        num_q_heads=shape.heads,
        num_kv_heads=shape.kv_heads,
        head_dim=shape.width,
        key_tile=default_tile(shape.width)[1],
        room_keys=int(key_bytes) // decoded_key_bytes(shape.kv_heads, shape.width),
        room_rows=int(partials) // (shape.heads * shape.width),
        pinned=0 if pinned == "auto" else int(pinned),
        align=SCRATCH_ALIGN,
    )


def prefill_bytes(
    shape: LayerShape,
    rows: int,
    seqs: int,
    keys: int,
    *,
    sms: int,
    partials: int,
    key_bytes: int,
    ring_rows: int,
) -> int:
    "The most scratch the prefill kernel's launches take over ``rows`` rows, however they are cut."
    from tkv.config import tkv_flags
    from tkv.kernels.cuda.prefill import choice

    if not _by_int8(shape.width):
        extent = stored_extent(shape, rows, seqs, keys, partials=partials, key_bytes=key_bytes)
        return int(choice.library().stored_scratch(extent))
    pinned = tkv_flags().prefill_int8_split
    ask = choice.ScratchAsk(
        rows=int(rows),
        seqs=int(seqs),
        keys=int(keys),
        splits=1,
        num_q_heads=shape.heads,
        num_kv_heads=shape.kv_heads,
        head_dim=shape.width,
        partials=int(partials),
        key_bytes=int(key_bytes),
        pinned_splits=0 if pinned == "auto" else int(pinned),
        ring_w=int(ring_rows),
        sms=int(sms),
        align=SCRATCH_ALIGN,
    )
    return int(choice.library().scratch_bytes(ask))


def verify_on_prefill_bytes(
    shape: LayerShape,
    cells: Iterable[tuple[int, int]],
    keys: int,
    *,
    sms: int,
    partials: int,
    key_bytes: int = 0,
    ring_rows: int = 0,
) -> int:
    """Scratch of the verify steps in ``cells``, ``(sequences, rows of each)``, that the prefill kernel runs.

    Such a step stores and turns its rows as any verify does, and then sums the parts of its walks where
    a prompt would. The int8 kernel decodes its keys into the process's own arena, the bf16 kernel up to
    ``key_bytes`` of them into the step's scratch.
    """
    cells = list(cells)
    if not cells:
        return 0
    rows, seqs = max(n * width for n, width in cells), max(n for n, _ in cells)
    staged = decode_oscar_scratch_bytes(rows, shape.heads + 2 * shape.kv_heads, shape.width)
    attend = prefill_bytes(
        shape,
        rows,
        seqs,
        keys,
        sms=sms,
        partials=partials,
        key_bytes=0 if _by_int8(shape.width) else key_bytes,
        ring_rows=ring_rows,
    )
    turned = turned_bytes(shape, rows, fresh=True)
    return staged + turned + attend + MAX_BUFFERS * SCRATCH_ALIGN


def store_scratch_bytes(shape: LayerShape, rows: int) -> int:
    """The most scratch a store of ``rows`` rows alone takes: its keys and values turned into the codec's
    basis, and a copy of each in the dtype the quantiser reads."""
    return 4 * aligned(2 * rows * shape.kv_heads * shape.width) + MAX_BUFFERS * SCRATCH_ALIGN


def scratch_ceiling(
    shape: LayerShape,
    bounds: Bounds,
    *,
    sms: int,
    partials: int,
    key_bytes: int,
    ring_rows: int = 0,
) -> int:
    """The most scratch the layer may need on a card of ``sms`` multiprocessors. No card is touched.

    ``partials`` (fp32 values) and ``key_bytes`` are the split and pre-decode reservations of the
    deployment, which a prefill's choices are made for. ``ring_rows``: slots of a recent ring's window.
    """
    seqs, widest = bounds.seqs, max(bounds.widths)
    splits = [(b, mtp_verify_most_splits(b, shape.kv_heads, sms)) for b in range(1, seqs + 1)]
    # The closed form also picks a decode step's splits until a table is measured.
    whole = rows_scratch_bytes(
        shape, seqs, widest, decode=[decode_partials_worst_cell(seqs), *splits], verify=splits
    )
    # Which kernel verifies a width is measured on the card, so every width above one may be a prefill.
    cells = [(seqs, width) for width in bounds.widths if width > 1]
    whole = max(
        whole,
        verify_on_prefill_bytes(
            shape,
            cells,
            bounds.keys,
            sms=sms,
            partials=partials,
            key_bytes=key_bytes,
            ring_rows=ring_rows,
        ),
    )
    if not bounds.prefill:
        return whole
    native = prefill_bytes(
        shape,
        bounds.rows,
        seqs,
        bounds.keys,
        sms=sms,
        partials=partials,
        key_bytes=key_bytes,
        ring_rows=ring_rows,
    )
    return turned_bytes(shape, bounds.rows, fresh=True) + max(whole, native)


__all__ = [
    "MAX_BUFFERS",
    "SCRATCH_ALIGN",
    "Bounds",
    "LayerShape",
    "aligned",
    "prefill_bytes",
    "prefill_reads_stored_keys",
    "rows_scratch_bytes",
    "scratch_ceiling",
    "store_scratch_bytes",
    "stored_extent",
    "tables_bytes",
    "turned_bytes",
    "verify_on_prefill_bytes",
    "work_list_bytes",
]
