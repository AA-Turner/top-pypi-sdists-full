# SPDX-License-Identifier: Apache-2.0
"""Select a bounded verify kernel only after measuring the actual split winner."""

from __future__ import annotations

import logging

import torch

from tkv.runtime.attend.compact_race import choose_compact, race_lengths

logger = logging.getLogger(__name__)

# Scope winners to the device, geometry, physical page layout, retention build
# and incumbent. A new graph cannot inherit a pick for a narrower page table.
_winners: dict[tuple, int] = {}


def _key(device, dim, rows, page, width, stock):
    index = device.index if device.index is not None else torch.cuda.current_device()
    return (index, dim, rows, page, width, stock)


def split_count(capacity: int, page: int) -> int:
    """One 64-key tile per split, rounded up for the power-of-two reduction."""
    tokens = ((capacity + page - 1) // page) * page
    return 1 << ((tokens + 63) // 64 - 1).bit_length()


def race(timer, stock: int, capacity: int) -> bool:
    """Measure a single replay-safe split count over the entire table capacity."""
    from tkv.kernels.cuda.prefill.split_scratch import prefill_split_bound
    from tkv.runtime.attend.verify_split_table import parse_ring_key

    sh = timer.shape
    page = timer.page_size
    width = parse_ring_key(sh.ring) or 0
    capacity = ((capacity + page - 1) // page) * page
    splits = split_count(capacity, page)
    key = _key(timer.device, sh.head_dim, sh.block_m, page, width, stock)
    _winners.pop(key, None)
    bound = prefill_split_bound(
        num_tokens=sh.block_m,
        num_heads=4096 // sh.head_dim,
        head_dim=sh.head_dim,
        device=timer.device,
    )
    if bound and splits > bound:
        return False
    samples = {}
    for n in race_lengths(capacity, sh.block_m):
        run = timer._build(1, [n - sh.block_m], compact_capacity=capacity)
        reference = run(stock)
        actual = run(-splits)
        # Boot only. Reject nonfinite values and material row-wise drift.
        error = (reference.float() - actual.float()).norm(dim=-1)
        limit = reference.float().norm(dim=-1) * 0.02 + 1e-5
        if not bool((torch.isfinite(error) & torch.isfinite(limit) & (error <= limit)).all()):
            logger.warning("Compact verify failed numerical guard at %d keys", n)
            return False
        pair = timer.measure(run, (stock, -splits))
        samples[n] = {"stock": pair[stock], "compact": pair[-splits]}
        if not choose_compact({n: samples[n]}, splits):
            return False
    if not choose_compact(samples, splits):
        return False
    _winners[key] = capacity
    logger.info("Compact verify won for %s through %d keys, %d splits", key, capacity, splits)
    return True


def measured(q, cache, table, cu_k, *, stock, ring, out, kc, vc, scale):
    """Try the boot winner. The page table is a hard upper bound at every replay."""
    if not _winners or not q.is_cuda or torch.is_tensor(scale):
        return None
    rows, heads, dim = q.shape
    page = cache.shape[1]
    # A COMB layer has arbitrary retained rows and cannot use FIFO timings.
    if ring is not None and not hasattr(ring, "loader_fields"):
        return None
    width = 0 if ring is None else ring.loader_fields()["ring_w"]
    capacity = _winners.get(_key(q.device, dim, rows, page, width, stock))
    if not capacity or not (0 < table.shape[1] * page <= capacity):
        return None
    if (
        heads * dim != 4096
        or q.dtype != torch.bfloat16
        or not q.is_contiguous()
        or cache.dtype != torch.uint8
        or cache.stride(2) != 1
        or cache.stride(1) != cache.shape[2]
        or not page * cache.shape[2] <= cache.stride(0) <= 0x7FFFFFFF
        or cache.stride(0) % 2
        or cache.shape[2] != 2 * dim + (16 if page == 4 else 8)
        or cache.data_ptr() % 2
        or table.stride(1) != 1
        or cu_k.shape != (2,)
        or cu_k.dtype != torch.int32
        or not cu_k.is_contiguous()
        or (
            out is not None
            and (out.dtype != q.dtype or not out.is_contiguous() or out.shape != q.shape)
        )
    ):
        return None
    splits = split_count(capacity, page)
    from tkv.kernels.cuda.prefill.split_scratch import split_scratch_fits

    if not split_scratch_fits(
        num_splits=splits, num_tokens=rows, num_heads=heads, head_dim=dim, device=q.device
    ):
        return None
    from tkv.kernels.cuda.prefill.compact_verify import launch

    return launch(
        q, cache, table, cu_k, kc=kc, vc=vc, scale=scale, ring=ring, splits=splits, out=out
    )


def winning_capacity(device, rows: int, page_size: int) -> int:
    """Return the common measured token limit for a graph, or zero if none."""
    dev = torch.device(device)
    if dev.type != "cuda":
        return 0
    index = dev.index if dev.index is not None else torch.cuda.current_device()
    return min(
        (
            n
            for (gpu, _, t, p, _, _), n in _winners.items()
            if (gpu, t, p) == (index, rows, page_size)
        ),
        default=0,
    )
