# SPDX-License-Identifier: Apache-2.0
"Sparse top-k selection utilities."

from __future__ import annotations

import torch

from tkv.kernels.cuda_sparse_topk import max_supported_k


def sparse_topk_ids(
    scores: torch.Tensor,
    valid: torch.Tensor | None = None,
    *,
    k: int,
    base: int = 0,
    live: torch.Tensor | None = None,
    order: str = "score",
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    "Select up to ``k`` valid entry IDs per row, ordered by score or index, padding unused slots with ``-1``."
    if scores.ndim != 2:
        raise ValueError(f"scores must be rank 2, got shape {tuple(scores.shape)}")
    if valid is not None and valid.shape != scores.shape:
        raise ValueError(
            f"scores and valid must have the same rank-2 shape, got "
            f"{tuple(scores.shape)} and {tuple(valid.shape)}"
        )
    if scores.dtype != torch.float32:
        raise TypeError(f"scores must be float32, got {scores.dtype}")
    if valid is not None and valid.dtype != torch.bool:
        raise TypeError(f"valid must be bool, got {valid.dtype}")
    if order not in ("score", "index"):
        raise ValueError(f"order must be 'score' or 'index', got {order!r}")
    if k < 0:
        raise ValueError(f"k must be non-negative, got {k}")
    if order == "score" and k > max_supported_k():
        raise ValueError(
            f"k must be at most the compiled selector's ceiling {max_supported_k()}, got {k}"
        )
    # A negative offset can carry a real entry's id onto -1, the value that
    # means "nothing selected" — the two would be indistinguishable.
    if base < 0:
        raise ValueError(f"base must be non-negative, got {base}")
    rows, width = scores.shape
    if live is not None and (
        live.shape != (rows,)
        or live.dtype not in (torch.int32, torch.int64)
        or live.device != scores.device
    ):
        raise ValueError("live must be one int32/int64 width per row, on the scores' device")
    if out is not None and (
        out.shape != (rows, k) or out.dtype != torch.int64 or out.device != scores.device
    ):
        raise ValueError(f"out must be an int64 ({rows}, {k}) tensor on the scores' device")

    # Before the dispatch, not after it: the compiled selector requires k > 0,
    # so an empty selection has to be answered here for CUDA as well as CPU.
    if k == 0 or width == 0 or rows == 0:
        if out is None:
            return torch.full((rows, k), -1, dtype=torch.int64, device=scores.device)
        return out.fill_(-1)
    if scores.is_cuda:
        from tkv.kernels.cuda_sparse_topk import tq_sparse_topk_ids

        return tq_sparse_topk_ids(
            scores.contiguous() if scores.stride(1) != 1 else scores,
            valid,
            k=k,
            base=base,
            live=live,
            index_order=order == "index",
            out=out,
        )
    result = _reference(scores, valid, k=k, base=base, live=live, order=order)
    if out is None:
        return result
    return out.copy_(result)


def _reference(
    scores: torch.Tensor,
    valid: torch.Tensor | None,
    *,
    k: int,
    base: int,
    live: torch.Tensor | None,
    order: str,
) -> torch.Tensor:
    rows, width = scores.shape
    columns = torch.arange(width, device=scores.device)
    usable = torch.ones_like(scores, dtype=torch.bool) if valid is None else valid.clone()
    if live is not None:
        usable &= columns.unsqueeze(0) < live.to(torch.int64).unsqueeze(1)
    out = torch.full((rows, k), -1, dtype=torch.int64, device=scores.device)
    if order == "score":
        masked = scores.masked_fill(~usable, -torch.inf)
        ranked = torch.argsort(masked, dim=-1, descending=True, stable=True)
        take = min(k, width)
        ids = ranked[:, :take]
        keep = torch.isfinite(masked.gather(1, ids))
        out[:, :take] = torch.where(keep, ids + int(base), -1)
        return out
    ranked = torch.argsort(scores, dim=-1, descending=True, stable=True)
    # Usable entries first, each group still in rank order.
    ranked = ranked.gather(1, torch.argsort(~usable.gather(1, ranked), dim=-1, stable=True))
    counts = usable.sum(1).clamp(max=k)
    for row in range(rows):
        chosen = ranked[row, : int(counts[row])].sort().values
        out[row, : chosen.numel()] = chosen + int(base)
    return out


__all__ = ["sparse_topk_ids"]
