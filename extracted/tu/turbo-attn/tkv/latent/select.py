# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Reference id selection for sparse latent attention."

from __future__ import annotations

import torch


def compressed_span(position: int, ratio: int) -> int:
    "Returns the number of compressed entries completed at a position."
    if ratio <= 0:
        raise ValueError(f"compressed_span: ratio must be positive; got {ratio}.")
    return (position + 1) // ratio


def compressed_ids(
    positions: torch.Tensor, *, ratio: int, base: int, width: int | None = None
) -> torch.Tensor:
    "Builds padded ids for compressed entries visible to each query."
    if width is None:
        raise ValueError(
            "compressed_ids: width must be given. Sizing it from the batch's "
            "own positions would read a tensor on the host — a sync that is "
            "illegal inside a captured graph — and would hand the id list a "
            "data-dependent extent."
        )
    counts = (positions + 1).div(ratio, rounding_mode="floor")
    entries = torch.arange(width, device=positions.device)
    ids = base + entries.unsqueeze(0).expand(positions.shape[0], -1)
    visible = entries.unsqueeze(0) < counts.unsqueeze(-1)
    return torch.where(visible, ids, torch.full_like(ids, -1))


def top_k_ids(
    scores: torch.Tensor,
    *,
    k: int,
    base: int,
    valid: torch.Tensor,
    order: str = "score",
) -> torch.Tensor:
    "Returns the top-k valid entry ids per row, in score or index order, padded with -1."
    masked = scores.masked_fill(~valid, float("-inf"))
    width = min(k, masked.shape[-1])
    top = masked.topk(width, dim=-1)
    ids = torch.where(
        torch.isfinite(top.values), top.indices + base, torch.full_like(top.indices, -1)
    )
    if order == "index":
        big = torch.iinfo(ids.dtype).max
        ids = torch.where(ids < 0, big, ids).sort(-1).values
        ids = torch.where(ids == big, -1, ids)
    elif order != "score":
        raise ValueError(f"top_k_ids: order must be 'score' or 'index'; got {order!r}")
    if width < k:
        pad = torch.full((ids.shape[0], k - width), -1, device=ids.device, dtype=ids.dtype)
        ids = torch.cat([ids, pad], dim=-1)
    return ids


def candidate_block_mask(
    logits: torch.Tensor, compress_lens: torch.Tensor | int, topk_blocks: int, block_size: int
) -> torch.Tensor:
    "Returns a position mask for top-scoring blocks, always including the last reachable block."
    width = logits.size(-1)
    scores = torch.nn.functional.pad(logits, (0, -width % block_size), value=-torch.inf)
    scores = scores.unflatten(-1, (-1, block_size)).amax(dim=-1)
    num_blocks = scores.size(-1)
    last = (compress_lens - 1) // block_size
    scores = scores.masked_fill(torch.arange(num_blocks, device=logits.device) == last, torch.inf)
    top = scores.topk(min(topk_blocks, num_blocks), dim=-1)
    keep = torch.zeros_like(scores, dtype=torch.bool).scatter_(
        -1, top.indices, top.values > -torch.inf
    )
    return keep.repeat_interleave(block_size, dim=-1)[..., :width]


__all__ = ["candidate_block_mask", "compressed_ids", "compressed_span", "top_k_ids"]
