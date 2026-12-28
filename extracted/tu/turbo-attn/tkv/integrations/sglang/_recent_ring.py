# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"SGLang integration support for the recent ring."

from __future__ import annotations

import logging
from typing import Any

from tkv.integrations.sglang._args import runner_args
from tkv.runtime.calibration import resolve_per_layer_tkv_bits

logger = logging.getLogger(__name__)


def ring_off_reason(runner: Any) -> str | None:
    """Why the ring cannot be hosted on this runner at all, or None."""
    sa = runner_args(runner)
    if bool(getattr(runner, "is_draft_worker", False)):
        return "draft worker"
    if bool(getattr(sa, "enable_hierarchical_cache", False)):
        return "the hierarchical cache loads KV without a forward"
    if str(getattr(sa, "disaggregation_mode", "null") or "null") != "null":
        return "disaggregated serving transfers KV without a forward"
    return None


def max_running(runner: Any) -> int:
    "Return the runner's maximum concurrent sequence count."
    cfg = getattr(runner, "memory_pool_config", None)
    for v in (
        getattr(runner, "max_running_requests", None),
        getattr(cfg, "max_running_requests", None),
        getattr(runner_args(runner), "max_running_requests", None),
    ):
        if v:
            return int(v)
    return 1


def ring_max_tokens(runner: Any) -> int:
    """The most tokens one step stages rows for: the widest prefill or verify
    batch, plus the verify rows each running sequence adds."""
    sa = runner_args(runner)
    seqs = max_running(runner)
    spec = getattr(sa, "speculative_algorithm", None) is not None
    d = int(getattr(sa, "speculative_num_draft_tokens", 0) or 0) if spec else 0
    widest = max(
        int(getattr(sa, "chunked_prefill_size", 0) or 0),
        int(getattr(sa, "max_prefill_tokens", 0) or 0),
        seqs * max(d, 1),
    )
    return widest + seqs * max(d, 1)


def book_bytes(runner: Any, nbytes: int, cell_size: int) -> tuple[int, int] | None:
    "Reserve device memory from the runner's token budget. Returns the tokens taken and previous budget, or None if the reservation would consume every slot."
    if nbytes <= 0:
        return 0, int(runner.max_total_num_tokens)
    page = int(runner.page_size)
    tokens = -(-int(nbytes) // max(1, int(cell_size)))
    tokens = -(-tokens // page) * page
    budget = int(runner.max_total_num_tokens)
    if tokens >= budget:
        return None
    runner.max_total_num_tokens = budget - tokens
    cfg = getattr(runner, "memory_pool_config", None)
    if cfg is not None and getattr(cfg, "max_total_num_tokens", None) == budget:
        # A draft worker builds its pool from this config; it must hold every
        # slot of the allocator, which reconcile_token_budget narrows to the
        # reduced budget.
        cfg.max_total_num_tokens = budget - tokens
    # A hybrid sliding-window model's scheduler budgets by the full pool's own
    # count, which the token budget is.
    for holder in (runner, cfg):
        if getattr(holder, "full_max_total_num_tokens", None) == budget:
            holder.full_max_total_num_tokens = budget - tokens
    return tokens, budget


def layer_bits(runner: Any) -> tuple[int, int]:
    """The widest K and V bit widths any tkv layer uses (split sizing is per launch)."""
    try:
        hf_cfg = getattr(runner.model_config, "hf_config", None)
        num_loops = max(1, int(getattr(hf_cfg, "num_loops", 1) or 1))
        ids = list(range(int(runner.model_config.num_hidden_layers) * num_loops))
        per = resolve_per_layer_tkv_bits(len(ids), layer_ids=ids)
        return max(k for k, _ in per), max(v for _, v in per)
    except Exception:
        return 8, 8


def rings_of(pool: Any) -> list[Any]:
    """The rings ``pool`` holds: one, or one per sub-pool of a two-pool layout."""
    if hasattr(pool, "recent_rings"):
        return list(pool.recent_rings)
    ring = getattr(pool, "recent_ring", None)
    return [] if ring is None else [ring]


def warm_stage(pool: Any, runner: Any) -> None:
    """Compile the ring's stage kernels for every batch width, at pool build."""
    # The token pool is built before the request table on some SGLang
    # versions; the table's width is the context plus the drafts either way.
    table = getattr(getattr(runner, "req_to_token_pool", None), "req_to_token", None)
    width = int(table.shape[1]) if table is not None else int(runner.model_config.context_len)
    cols = -(-width // int(pool.page_size))
    for ring in rings_of(pool):
        ring.warm(max_seqs=max_running(runner), block_cols=cols)
        logger.info("%s", ring.describe("SGLang"))


def attach(pool: Any, core: Any, layer_id: int) -> None:
    ring = getattr(pool, "recent_ring", None)
    if ring is not None:
        ring.attach(core, int(layer_id))


def rows_for_step(core: Any, meta: Any, out_cache_loc: Any, *, query: Any = None, key: Any = None):
    "Return the ring rows for this step, or None if absent."
    ring = getattr(core, "_recent_ring", None)
    if ring is None:
        return None
    return ring.rows_for_step(meta, out_cache_loc, query=query, key=key)


def invalidate(pool: Any, slots: Any) -> None:
    ring = getattr(pool, "recent_ring", None)
    if ring is not None:
        ring.invalidate(slots)


#: SGLang allocators whose slot range :func:`reconcile_token_budget` may narrow:
#: a flat free list of token slots (page size 1) or of pages, rebuilt by
#: ``clear()`` from ``size`` (and ``num_pages``).
_NARROWABLE = ("TokenToKVPoolAllocator", "PagedTokenToKVPoolAllocator")


def _narrow_full_side(alloc: Any, cap: int) -> None:
    "Limit the full-attention allocator to the specified slot capacity."
    full = alloc.full_attn_allocator
    have = int(full.size)
    if have <= cap:
        return
    kind = type(full).__name__
    if kind not in _NARROWABLE or int(full.available_size()) != have:
        raise RuntimeError(
            f"TKV: SGLang's full-attention allocator ({kind}) hands out {have} token slots but "
            f"the TKV pool holds {cap} (the recent ring booked the rest), and it cannot be "
            "narrowed (an allocator type this does not know, or slots already in use). Set "
            "TKV_RECENT_RING=0 to serve without the ring."
        )
    full.size = cap
    if hasattr(full, "num_pages"):
        full.num_pages = cap // int(full.page_size)
    full.clear()
    alloc._size_full = cap
    logger.warning(
        "TKV: SGLang built its full-attention %s for %d token slots, but the TKV pool holds %d "
        "(the recent ring booked the rest); narrowed the allocator to the pool.",
        kind,
        have,
        cap,
    )


def reconcile_token_budget(runner: Any, pool: Any) -> None:
    "Limit SGLang's slot allocator and scheduler token budget to the pool capacity. Raises if the allocator is wider and cannot be safely narrowed."
    cap = int(pool.size)
    alloc = getattr(runner, "token_to_kv_pool_allocator", None)
    if alloc is not None and hasattr(alloc, "full_attn_allocator"):
        _narrow_full_side(alloc, cap)
    elif alloc is not None and int(alloc.size) > cap:
        have = int(alloc.size)
        kind = type(alloc).__name__
        if kind not in _NARROWABLE:
            raise RuntimeError(
                f"TKV: SGLang's {kind} hands out {have} token slots but the TKV pool holds "
                f"{cap} (the recent ring booked the rest); slots past {cap} would be written "
                "out of bounds, and this allocator type cannot be narrowed. Set "
                "TKV_RECENT_RING=0 to serve without the ring."
            )
        if int(alloc.available_size()) != have:
            raise RuntimeError(
                f"TKV: SGLang's {kind} hands out {have} token slots but the TKV pool holds "
                f"{cap}, and {have - int(alloc.available_size())} slots are already in use, "
                "so it cannot be narrowed. Set TKV_RECENT_RING=0 to serve without the ring."
            )
        alloc.size = cap
        if hasattr(alloc, "num_pages"):
            alloc.num_pages = cap // int(alloc.page_size)
        alloc.clear()
        logger.warning(
            "TKV: SGLang built its %s for %d token slots, but the TKV pool holds %d (the "
            "recent ring booked the rest); narrowed the allocator to the pool.",
            kind,
            have,
            cap,
        )
    for holder in (runner, getattr(runner, "memory_pool_config", None)):
        for attr in ("max_total_num_tokens", "full_max_total_num_tokens"):
            if holder is not None and int(getattr(holder, attr, 0) or 0) > cap:
                setattr(holder, attr, cap)
