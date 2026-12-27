# SPDX-License-Identifier: Apache-2.0
"""Block-sparse KV selections for the int8 paged prefill.

A query token attends only the KV blocks it selected: logical blocks of
``block_size`` consecutive keys of its sequence, block ``w`` holding keys
``[w * block_size, (w + 1) * block_size)``, read through the sequence's page
table like any other key. Inside the selection the launch's causal flag (or
its absence) still bounds each token, so a block that holds the token's own
position contributes only the keys up to it. Any top-k-of-blocks attention
expresses its selection this way, whatever scored it: a token's always-kept
blocks (its own trailing block, a local window, sink blocks) are simply more
ids in its row.

The kernel walks, per query tile, the union of its tokens' blocks once and
masks each row to its own token's blocks (``NI8_SPARSE``); the union lists are
built on device from ``ids`` in the same call, so a caller hands over only the
per-token selection.
"""

from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class BlockSparseKV:
    """Per-query-token KV block selections.

    ``ids`` is ``(total_q, k)`` int32 logical block ids, one row per q row
    (the rows ``cu_seqlens_q`` addresses). An id below 0 or at or past the
    sequence's block count selects nothing, so rows are padded with -1; order
    and repeats do not matter. Every token must select at least one key it can
    see.
    """

    ids: torch.Tensor
    block_size: int

    def __post_init__(self) -> None:
        if self.ids.dim() != 2 or self.ids.dtype != torch.int32:
            raise ValueError(
                f"ids must be (total_q, k) int32, got {tuple(self.ids.shape)} {self.ids.dtype}"
            )
        if self.ids.stride(1) != 1:
            raise ValueError("ids must have a unit column stride")
        if int(self.block_size) < 1:
            raise ValueError(f"block_size must be >= 1, got {self.block_size}")


def block_sparse_unsupported_reason(
    *,
    fresh_key,
    window_size_left,
    window_size_right,
    ancestor_mask,
    ring,
    softcap,
    alibi_slopes,
    rel_bias,
    max_seqlen_k_bound,
) -> str | None:
    """Why a launch cannot take the block-sparse walk, or None."""
    if fresh_key is not None:
        return "the block-sparse walk reads every key from the cache (no fresh chunk)"
    if (window_size_left is not None and int(window_size_left) >= 0) or (
        window_size_right is not None and int(window_size_right) >= 0
    ):
        return "the block-sparse walk takes no sliding window (list the window's blocks instead)"
    if ancestor_mask is not None:
        return "the block-sparse walk takes no tree mask"
    if ring is not None:
        return "the block-sparse walk reads no recent ring"
    if softcap or alibi_slopes is not None or rel_bias is not None:
        return "the block-sparse walk applies no score modifier"
    if not max_seqlen_k_bound:
        return "the block-sparse walk sizes its lists from max_seqlen_k_bound"
    return None


# Two 4-warp CTAs per SM: 64 q rows, 32-key tiles and an 8-copy LUT fit two CTAs'
# registers and smem on a 100 KB SM, so each SM runs two independent barrier domains.
SPARSE_TWO_CTA_LAYOUT = {"tile_m": 64, "tile_n": 32, "lut_copies": 8}
# Pre-decoded 2-stage 2-CTA layout for longer walks (>= SPARSE_TWO_CTA_MIN_KEYS, e.g. 16k chunk 2,
# 32k, 128k): combines the smaller 8-token union and 2 CTAs/SM occupancy with coalesced bs=4
# cp.async and SMEM-staged visibility masks (33,568 B SMEM). Beats in-loop 2-CTA by -14.9% total
# (-18.1% kernel) at 128k on RTX 5090 and -18.5% total (-24.3% kernel) on RTX 4090, and beats
# 1-CTA predec at 16k chunk 2 by -6.5% on RTX 5090. Falls back to SPARSE_TWO_CTA_LAYOUT if
# pre-decode scratch is unavailable.
SPARSE_TWO_CTA_PREDEC_LAYOUT = {**SPARSE_TWO_CTA_LAYOUT, "stages": 2, "predec": 1}
# Pre-decoded 3-stage mbarrier ring for shorter walks (< SPARSE_TWO_CTA_MIN_KEYS, e.g. <= 8k
# chunk 1 prefill where 1-CTA's larger 64-key tiles beat 2-CTA).
SPARSE_PREDEC_LAYOUT = {"tile_m": 128, "tile_n": 64, "stages": 3, "predec": 1}
# A walk over at least this many keys takes SPARSE_TWO_CTA_PREDEC_LAYOUT when the caller names
# no tile; shorter walks (<= 8k) take SPARSE_PREDEC_LAYOUT.
SPARSE_TWO_CTA_MIN_KEYS = 12288


def choose_sparse_splits(
    *,
    total_q: int,
    num_q_heads: int,
    num_kv_heads: int,
    walk_keys: int,
    sms: int,
    tile_m: int,
    tile_n: int,
    ctas_per_sm: int,
    max_splits: int = 4,
    k_bound: int = 0,
) -> int:
    """Choose a wave-quantized split count for a block-sparse int8 prefill launch.

    On non-power-of-two SM counts (e.g. 170-SM RTX 5090), a power-of-two
    ``m_blocks * num_kv_heads`` grid lands in a half-empty tail wave (e.g. 512
    CTAs on 340 slots = 2 waves at 50.6% tail fill). Splitting by ``s = 3``
    packs 1536 CTAs into 5 waves (``5 / 3 = 1.667`` vs ``2.0`` wave-tile
    equivalents, -16.7% wave cost), outweighing the ~3.5% combine cost when
    the walk has enough key tiles. On power-of-two SM counts (e.g. 128-SM
    RTX 4090) where ``base_ctas`` already fills whole waves, ``s = 1`` stays
    optimal.

    When ``k_bound`` is provided and short (``<= 8192``), the fixed FP32
    ``o_accum`` write + ``tq_prefill_split_combine`` read HBM tax (~224 us
    at ``s = 3, T = 4096`` on RTX 5090) exceeds the wave-quantization gain
    (measured +154 us at 4k, +108 us at 8k), so ``s = 1`` stays faster.
    """
    if sms <= 0 or total_q <= 0 or num_kv_heads <= 0 or num_q_heads <= 0:
        return 1
    if int(k_bound) > 0 and int(k_bound) <= 8192:
        return 1
    gqa = max(1, int(num_q_heads) // int(num_kv_heads))
    m_blocks = -(-int(total_q) * gqa // int(tile_m))
    base_ctas = m_blocks * int(num_kv_heads)
    slots = max(1, int(sms) * max(1, int(ctas_per_sm)))
    if int(walk_keys) < 4 * int(tile_n):
        return 1
    best_s = 1
    base_w = -(-base_ctas // slots)
    best_cost = float(base_w)
    cap = min(max(1, int(max_splits)), max(1, int(walk_keys) // (2 * int(tile_n))))
    for s in range(2, cap + 1):
        w = -(-(base_ctas * s) // slots)
        cost = w / float(s) + 0.035 * base_w * (s - 1)
        if cost < best_cost:
            best_cost = cost
            best_s = s
    return best_s if best_cost < float(base_w) * 0.96 else 1


def sparse_tile(tile: dict | None, walk_keys: int = 0) -> dict:
    """The codec build that walks block-sparse selections.

    In-loop by default; pre-decoded only when ``tile`` is already a block-sparse tile
    (``sparse: 1``) that asks for ``predec: 1``, so a dense launch's tile never
    carries its pre-decode choice over. With no ``tile``, a walk of at least
    ``SPARSE_TWO_CTA_MIN_KEYS`` keys takes ``SPARSE_TWO_CTA_LAYOUT``.
    """
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import DEFAULT_TILE

    base = dict(tile or DEFAULT_TILE)
    for axis in ("fresh", "ring", "pair", "persist", "sched", "warp_mt"):
        base.pop(axis, None)
    asked = int(base.get("sparse", 0)) and int(base.get("predec", 0))
    base["predec"] = int(bool(asked))
    if not base["predec"] and base.get("stages", 2) != 2:
        base["stages"] = 2
    base["sparse"] = 1
    if tile is None and int(walk_keys) >= SPARSE_TWO_CTA_MIN_KEYS:
        base.update(SPARSE_TWO_CTA_PREDEC_LAYOUT)
    elif tile is None and int(walk_keys) > 0:
        base.update(SPARSE_PREDEC_LAYOUT)
    return base


def dense_mask(
    sel: BlockSparseKV,
    cu_seqlens_q: torch.Tensor,
    cu_seqlens_k: torch.Tensor,
    *,
    causal: bool = True,
) -> list[torch.Tensor]:
    """Per sequence, the ``(s_q, seq_len)`` bool mask the selections define.

    The semantic reference: query token ``t`` of a sequence of ``seq_len``
    keys sits at position ``seq_len - s_q + t`` and sees key ``j`` when
    ``j // block_size`` is one of its ids and, under ``causal``, ``j`` is at
    or before its position.
    """
    cu_q = cu_seqlens_q.tolist()
    cu_k = cu_seqlens_k.tolist()
    ids = sel.ids.long().cpu()
    bs = int(sel.block_size)
    out = []
    for b in range(len(cu_q) - 1):
        s_q = cu_q[b + 1] - cu_q[b]
        seq_len = cu_k[b + 1] - cu_k[b]
        nb = (seq_len + bs - 1) // bs
        rows = ids[cu_q[b] : cu_q[b + 1]]
        chosen = torch.zeros(s_q, nb + 1, dtype=torch.bool)
        safe = torch.where((rows >= 0) & (rows < nb), rows, nb)
        chosen.scatter_(1, safe, True)
        mask = chosen[:, :nb].repeat_interleave(bs, dim=1)[:, :seq_len]
        if causal:
            pos = torch.arange(seq_len - s_q, seq_len)[:, None]
            mask &= torch.arange(seq_len)[None, :] <= pos
        out.append(mask)
    return out
