# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Selects KV split counts for CuTeDSL codec prefill launches."

from __future__ import annotations

import logging

import torch

from tkv.config import tkv_flags

logger = logging.getLogger(__name__)

#: Target resident CTAs as a multiple of the SM count. Two waves, not one:
#: at D=64 chunk 256 the one-wave count (S=2) measured 529 µs against 304
#: at S=4, and at D=512 the two-wave count is within 1% of the best.
_WAVES = 2
#: Fewest keys a split may own. A split shorter than this spends its CTA on
#: the prologue and the combine, which is what made D=64 at ctx 0 slower
#: split; 1024 keys keeps every measured win (ctx >= 32k).
MIN_KEYS_PER_SPLIT = 1024
#: Ceiling, as the verify's: partial traffic is linear in the count.
SPLITS_MAX = 16
#: The counts ``auto`` returns (a count rounds down to one): four compiles per
#: codec geometry at boot rather than fifteen.
SPLIT_LADDER = (2, 4, 8, 16)
#: tile_m the dispatcher resolves for every codec head-dim class
#: (``_TILE_DEFAULTS_BY_CLASS``); a wrong value costs grid sizing, never
#: correctness.
TILE_M = 64

_SM_COUNT: dict[int, int] = {}
_PIN_WARNED = False


def _warn_pin_ignored(why: str) -> None:
    "Warn once when a pinned split setting does not apply."
    global _PIN_WARNED
    if _PIN_WARNED:
        return
    pin = tkv_flags().prefill_cute_split
    if pin in ("auto", "1"):
        return
    _PIN_WARNED = True
    logger.warning(
        "TKV_PREFILL_CUTE_SPLIT=%s is ignored for a launch that %s; it runs unsplit. "
        "Logged once: other launches of the run may honour the pin.",
        pin,
        why,
    )


def _sm_count(device) -> int:
    idx = device.index if getattr(device, "index", None) is not None else 0
    n = _SM_COUNT.get(idx)
    if n is None:
        n = _SM_COUNT[idx] = int(torch.cuda.get_device_properties(idx).multi_processor_count)
    return n


def cute_grid_ctas(*, total_q: int, num_seqs: int, gqa: int, num_kv_heads: int) -> int:
    "Returns the estimated CTA count for an unsplit varlen launch."
    b = max(1, int(num_seqs))
    blocks = (int(total_q) * max(1, int(gqa)) + b * (TILE_M - 1)) // TILE_M
    return max(1, blocks) * max(1, int(num_kv_heads))


def closed_form_splits(*, base_ctas: int, max_seqlen_k: int, sm_count: int) -> int:
    """The count for a grid of ``base_ctas`` walking at most ``max_seqlen_k`` keys."""
    if int(base_ctas) >= int(sm_count):
        return 1
    n = -(-_WAVES * int(sm_count) // max(1, int(base_ctas)))
    return _ladder(min(n, int(max_seqlen_k) // MIN_KEYS_PER_SPLIT, SPLITS_MAX))


def _ladder(n: int) -> int:
    "Rounds a split count down to the supported ladder."
    return max([1, *(s for s in SPLIT_LADDER if s <= int(n))])


def cute_prefill_splits(
    *,
    total_q: int,
    num_seqs: int,
    num_q_heads: int,
    num_kv_heads: int,
    max_seqlen_k: int,
    eligible: bool,
    device,
    max_splits: int = 0,
    flags=None,
) -> int:
    "Chooses the KV split count for a CuTeDSL codec prefill launch."
    if not eligible:
        _warn_pin_ignored("cannot be split (sink, LSE, tree mask, hybrid loader or sliding window)")
        return 1
    if torch.device(device).type == "cuda" and torch.cuda.is_current_stream_capturing():
        return 1
    if flags is None:
        # The int8 launch path's snapshot: the launch never scans the
        # environment (refresh_env_cache re-reads it).
        from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags

        flags = launch_flags()
    pin = flags.prefill_cute_split
    if pin != "auto":
        return int(pin)
    if flags.accept_invariant:
        return 1
    n = closed_form_splits(
        base_ctas=cute_grid_ctas(
            total_q=total_q,
            num_seqs=num_seqs,
            gqa=max(1, int(num_q_heads) // max(1, int(num_kv_heads))),
            num_kv_heads=num_kv_heads,
        ),
        max_seqlen_k=max_seqlen_k,
        sm_count=_sm_count(torch.device(device)),
    )
    if int(max_splits) > 0:
        n = _ladder(min(n, int(max_splits)))
    return n


def widest_cute_split_rows(
    *,
    max_num_batched_tokens: int,
    max_model_len: int,
    max_num_seqs: int,
    num_q_heads: int,
    num_kv_heads: int,
    sm_count: int,
) -> tuple[int, dict]:
    "Finds the maximum partial rows requested by automatic splitting."
    g = max(1, int(num_q_heads) // max(1, int(num_kv_heads)))
    rows, witness = 0, {}
    for b in range(1, max(1, int(max_num_seqs)) + 1):
        for tq in range(b, max(1, int(max_num_batched_tokens)) + 1):
            base = cute_grid_ctas(total_q=tq, num_seqs=b, gqa=g, num_kv_heads=num_kv_heads)
            if base >= int(sm_count):
                break
            n = closed_form_splits(base_ctas=base, max_seqlen_k=max_model_len, sm_count=sm_count)
            if n > 1 and n * tq > rows:
                rows, witness = n * tq, {"num_seqs": b, "total_q": tq, "num_splits": n}
    return rows, witness


def cute_paged_splits(
    q, block_table, page_size, s_kv, num_kv_heads, sink, lse_out, ancestor_mask, decline
) -> int:
    "Chooses the KV split count for a paged varlen codec launch."
    if sink is not None or lse_out is not None or ancestor_mask is not None or decline:
        _warn_pin_ignored("cannot be split (sink, LSE, tree mask, hybrid loader or sliding window)")
        return 1
    if q.device.type == "cuda" and torch.cuda.is_current_stream_capturing():
        return 1
    global _bound, _flags
    if _bound is None:
        from tkv.kernels.cuda.prefill.split_scratch import prefill_split_bound as _bound
        from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags as _flags
    total_q, num_q_heads, head_dim = q.shape
    kv = block_table.shape[1] * page_size
    if s_kv:
        kv = min(kv, s_kv)
    flags = _flags()
    bound = _bound(num_tokens=total_q, num_heads=num_q_heads, head_dim=head_dim, device=q.device)
    sms = _sm_count(q.device)
    key = (total_q, block_table.shape[0], num_q_heads, num_kv_heads, kv, bound, sms, id(flags))
    hit = _MEMO.get(key)
    if hit is None:
        if len(_MEMO) >= _MEMO_MAX:
            _MEMO.clear()
        hit = _MEMO[key] = cute_prefill_splits(
            total_q=int(total_q),
            num_seqs=int(block_table.shape[0]),
            num_q_heads=int(num_q_heads),
            num_kv_heads=num_kv_heads,
            max_seqlen_k=int(kv),
            eligible=True,
            device=q.device,
            max_splits=bound,
            flags=flags,
        )
    return hit


#: Counts by launch shape (see :func:`cute_paged_splits`); the flag snapshot's
#: identity is in the key, so a refreshed snapshot prices afresh.
_MEMO: dict[tuple, int] = {}
_MEMO_MAX = 4096
_bound = None
_flags = None
