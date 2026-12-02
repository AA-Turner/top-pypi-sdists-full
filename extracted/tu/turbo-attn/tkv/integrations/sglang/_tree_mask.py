# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Converts an SGLang speculative tree mask to ancestor masks."

from __future__ import annotations

import torch


def tree_ancestor_mask(
    custom_mask: torch.Tensor,
    seq_lens: torch.Tensor,
    num_seqs: int,
    block_m: int,
    *,
    full_layout: bool,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    "Returns the tree mask as an int32 tensor of shape (num_seqs, block_m, block_m), optionally writing into out."
    m = int(block_m)
    b = int(num_seqs)
    device = custom_mask.device
    node = torch.arange(m, device=device)
    if full_layout:
        row_len = seq_lens[:b].to(torch.int64) + m
        starts = m * (torch.cumsum(row_len, dim=0) - row_len)
        idx = (
            starts[:, None, None]
            + node[None, :, None] * row_len[:, None, None]
            + (row_len - m)[:, None, None]
            + node[None, None, :]
        )
    else:
        idx = (
            torch.arange(b, device=device)[:, None, None] * (m * m)
            + node[None, :, None] * m
            + node[None, None, :]
        )
    flat = custom_mask.reshape(-1)
    n = int(flat.shape[0])
    inside = idx < n
    # A cell past the end reads the last one and is replaced below.
    tree = flat[idx.clamp(max=max(n - 1, 0))].to(torch.bool) if n else torch.ones_like(inside)
    causal = node[None, :, None] >= node[None, None, :]
    tree = torch.where(inside, tree, causal)
    tree = tree | torch.eye(m, dtype=torch.bool, device=device)[None]
    if out is None:
        return tree.to(torch.int32)
    out[:b].copy_(tree)
    return out[:b]


def causal_tree_mask(num_seqs: int, block_m: int, device: torch.device) -> torch.Tensor:
    """The chain as a tree: every node's parent is the row above."""
    tri = torch.tril(torch.ones(block_m, block_m, dtype=torch.int32, device=device))
    return tri.expand(int(num_seqs), block_m, block_m).contiguous()
