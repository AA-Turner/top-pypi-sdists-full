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
        from tkv.libtkv import get_qsa_mod, load_capi

        capi, qmod = load_capi(), get_qsa_mod()
        if capi is not None and qmod is not None:
            sc = scores.contiguous() if scores.stride(1) != 1 else scores
            vv = (
                valid.contiguous()
                if (valid is not None and valid.stride(1) != 1 and width > 1)
                else valid
            )
            lv = live.contiguous() if live is not None else None
            o = (
                out
                if out is not None
                else torch.empty((rows, k), dtype=torch.int64, device=scores.device)
            )
            capi.qsa_sparse_topk_ids(
                qmod,
                sc,
                vv,
                lv,
                o,
                rows,
                width,
                sc.stride(0),
                vv.stride(0) if vv is not None else 0,
                o.stride(0),
                int(k),
                int(base),
                1 if order == "index" else 0,
                1 if (lv is not None and lv.dtype == torch.int64) else 0,
                torch.cuda.current_stream(sc.device).cuda_stream,
            )
            return o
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


# Default query tokens per tile for block-sparse prefill (e.g. int8 prefill at GQA 8 -> 128 rows).
DEFAULT_TILE_TOKENS = 16
# Tile union ratio above which per-row split-K beats block-sparse prefill.
DEFAULT_UNION_LIMIT = 5.0
# Prefill calls per layer between union-ratio measurements.
DEFAULT_SAMPLE_EVERY = 8


def tile_union_ratio(ids: torch.Tensor, tile_tokens: int = DEFAULT_TILE_TOKENS) -> torch.Tensor:
    """Pages a tile's tokens select together over the pages one token selects, as a 0-d float32.

    ``ids`` has shape ``(tokens, k)`` with negative entries denoting padding.
    """
    if ids.ndim != 2:
        raise ValueError(f"ids must be rank 2, got shape {tuple(ids.shape)}")
    if tile_tokens <= 0:
        raise ValueError(f"tile_tokens must be positive, got {tile_tokens}")
    tokens, k = ids.shape
    if tokens == 0 or k == 0:
        return torch.zeros((), dtype=torch.float32, device=ids.device)
    pad = -tokens % tile_tokens
    if pad:
        ids = torch.cat([ids, ids.new_full((pad, k), -1)])
    flat = ids.view(-1, tile_tokens * k).sort(dim=1).values
    fresh = flat[:, 1:] != flat[:, :-1]
    union = ((flat[:, 1:] >= 0) & fresh).sum() + (flat[:, 0] >= 0).sum()
    own = (ids >= 0).sum().clamp(min=1)
    return (union.float() * tile_tokens / own.float()).reshape(())


class UnionValve:
    """Per-layer gate: whether block-sparse prefill may take a call, from its last tile union.

    Measures the layer's own selection on device every ``every`` calls, copies the scalar ratio to
    a pinned host buffer without synchronizing, and reads it on subsequent calls.
    """

    def __init__(
        self,
        limit: float = DEFAULT_UNION_LIMIT,
        every: int = DEFAULT_SAMPLE_EVERY,
        *,
        tile_tokens: int = DEFAULT_TILE_TOKENS,
    ) -> None:
        if every <= 0:
            raise ValueError(f"every must be positive, got {every}")
        if tile_tokens <= 0:
            raise ValueError(f"tile_tokens must be positive, got {tile_tokens}")
        self.limit = float(limit)
        self.every = int(every)
        self.tile_tokens = int(tile_tokens)
        self._calls: dict[int, int] = {}
        self._last: dict[int, torch.Tensor] = {}

    def due(self, layer: int) -> bool:
        """Whether this call measures its union (and advances the layer's call count)."""
        n = self._calls.get(layer, 0)
        self._calls[layer] = n + 1
        return n % self.every == 0

    def open(self, layer: int) -> bool:
        """Whether the block-sparse route is open for ``layer``."""
        last = self._last.get(layer)
        return last is None or float(last) <= self.limit

    def record(self, layer: int, ids: torch.Tensor) -> None:
        """Record the tile-union ratio for ``layer`` via an async device-to-host scalar copy."""
        host = self._last.get(layer)
        if host is None:
            host = torch.zeros((), dtype=torch.float32, pin_memory=ids.is_cuda)
            self._last[layer] = host
        host.copy_(tile_union_ratio(ids, tile_tokens=self.tile_tokens), non_blocking=True)


__all__ = [
    "DEFAULT_SAMPLE_EVERY",
    "DEFAULT_TILE_TOKENS",
    "DEFAULT_UNION_LIMIT",
    "UnionValve",
    "sparse_topk_ids",
    "tile_union_ratio",
]
