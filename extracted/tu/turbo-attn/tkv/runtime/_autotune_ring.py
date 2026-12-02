# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Ring-aware decode autotuning helpers."

from __future__ import annotations

from typing import Any

#: Bumped when how the sweep stages the ring changes which config wins. It is
#: part of a ring fingerprint only, so a bump re-sweeps ring tables and no other.
RING_SWEEP_VERSION = 2


def ring_window(core: Any) -> int | None:
    "Return the decode ring window, or None if inactive."
    layer = getattr(core, "_ring", None)
    if layer is None:
        return None
    try:
        if int(core._head_size) != int(core._d_pad):
            return None
        return int(layer.ring.w)
    except (AttributeError, TypeError, ValueError):
        return None


def ring_fingerprint_fields(core: Any) -> tuple:
    """The fingerprint's ring part: ``()`` when off, else the window and how
    the ring build's occupancy hint is set."""
    from tkv.kernels._ring_occupancy import hint_source

    w = ring_window(core)
    if w is None:
        return ()
    return ("ring", f"w{w}", f"minb:{hint_source()}", f"rs{RING_SWEEP_VERSION}")


def ring_window_of(ring: Any) -> int | None:
    """``w`` from a :class:`~tkv.kernels.loaders.ring.RingLayer`, an
    :class:`~tkv.kernels.loaders.ring.S8Ring`, a bare window, or None."""
    if ring is None:
        return None
    if isinstance(ring, bool):
        raise TypeError("ring: pass a window, an S8Ring or a RingLayer, not a bool")
    if isinstance(ring, int):
        w = int(ring)
    else:
        w = int(getattr(ring, "ring", ring).w)
    if w < 1:
        raise ValueError(f"ring: w ({w}) must be >= 1")
    return w


def tuning_ring_layer(ring: Any, num_kv_heads: int, head_dim: int, device) -> Any | None:
    "Create a one-sequence ring for tuning."
    w = ring_window_of(ring)
    if w is None:
        return None
    from tkv.kernels.loaders.ring import S8Ring

    return S8Ring.allocate(w=w, max_seqs=1, device=device).layer(
        int(num_kv_heads), int(head_dim), device
    )


def staged_ring_layer(core: Any, block_table: Any, seq_len: int, page_size: int) -> Any | None:
    "Create a staged ring containing each sequence's newest positions."
    w = ring_window(core)
    if w is None:
        return None
    import torch

    from tkv.kernels.loaders.ring import S8Ring

    device = block_table.device
    batch = int(block_table.shape[0])
    ring = S8Ring.allocate(w=w, max_seqs=batch, device=device)
    layer = ring.layer(int(core._num_kv_heads), int(core._head_size), device)
    layer.q.random_(-127, 128)
    layer.s.fill_(1.0 / 127.0)
    lo = max(int(seq_len) - w, 0)
    pos = torch.arange(lo, int(seq_len), device=device, dtype=torch.int64)
    n = int(pos.numel())
    pos = pos.repeat(batch)
    seq = torch.arange(batch, device=device, dtype=torch.int64).repeat_interleave(n)
    slot = block_table.long()[seq, pos // page_size] * page_size + pos % page_size
    ring.stage(slot, pos, torch.full_like(pos, int(seq_len)), lanes=seq)
    return layer


__all__ = [
    "RING_SWEEP_VERSION",
    "ring_fingerprint_fields",
    "ring_window",
    "ring_window_of",
    "staged_ring_layer",
    "tuning_ring_layer",
]
