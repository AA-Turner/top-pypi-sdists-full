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
# A walk over at least this many keys takes the two-CTA layout when the caller names
# no tile; shorter walks keep the default, whose fewer, larger tiles cost less to set up.
# The shortest length at which every captured QSA selection ran faster two-CTA
# (benchmarks/bench_block_sparse_prefill.py --ids-file, sm_89).
SPARSE_TWO_CTA_MIN_KEYS = 1 << 17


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
    if base.get("stages", 2) != 2:
        base["stages"] = 2
    base["sparse"] = 1
    if tile is None and int(walk_keys) >= SPARSE_TWO_CTA_MIN_KEYS:
        base.update(SPARSE_TWO_CTA_LAYOUT)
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
