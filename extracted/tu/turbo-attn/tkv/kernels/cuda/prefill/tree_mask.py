# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The tree-verify ancestor mask, in the one layout the prefill kernels read."""

from __future__ import annotations

import torch


def tree_mask_3d(mask: torch.Tensor, num_seqs: int) -> torch.Tensor:
    "Validate and return a contiguous int32 ancestor mask with a shared or per-sequence tree."
    if mask.dtype != torch.int32:
        raise ValueError(f"ancestor_mask must be int32, got {mask.dtype}")
    if mask.dim() == 2:
        mask = mask.unsqueeze(0)
    if mask.dim() != 3 or mask.shape[1] != mask.shape[2]:
        raise ValueError(
            f"ancestor_mask must be (M, M) or (B, M, M) with a square block, got "
            f"{tuple(mask.shape)}"
        )
    if mask.shape[0] not in (1, int(num_seqs)):
        raise ValueError(
            f"ancestor_mask carries {mask.shape[0]} trees for a batch of {num_seqs} "
            f"sequences; it must carry one (shared) or one per sequence."
        )
    return mask.contiguous()
