# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Reference implementation of attention over shared key-value latents."

from __future__ import annotations

from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class AttendNumerics:
    #: ``None``: one softmax over the whole id list. ``n``: online softmax in
    #: tiles of ``n`` ids (running max/denominator rescaled per tile).
    tile: int | None = None
    #: dtype the probabilities are rounded to before the PV product.
    p_dtype: torch.dtype = torch.float32
    #: Whether the sink logit takes part in the running max (``True``) or is
    #: added to the denominator after the last tile against the keys' max.
    sink_in_max: bool = True


#: DeepSeek V4 (HF transformers semantics).
DSV4_ATTEND = AttendNumerics()
#: DeepSeek V4.1 (``inference/kernel.py``): 64-id tiles, bf16 PV operands.
DSV41_ATTEND = AttendNumerics(tile=64, p_dtype=torch.bfloat16, sink_in_max=False)


def gather(kv: torch.Tensor, ids: torch.Tensor) -> torch.Tensor:
    "Gather key-value rows by their per-query latent ids."
    return kv[ids.clamp_min(0)]


def sparse_latent_attend(
    q: torch.Tensor,
    kv: torch.Tensor,
    ids: torch.Tensor,
    sink: torch.Tensor | None,
    scale: float,
    numerics: AttendNumerics = DSV4_ATTEND,
    lengths: torch.Tensor | None = None,
) -> torch.Tensor:
    "Compute attention from queries to indexed shared or pre-gathered latents."
    if q.dim() != 3:
        raise ValueError(f"sparse_latent_attend: q must be (N, H, D); got {tuple(q.shape)}.")
    if kv.shape[-1] != q.shape[-1]:
        raise ValueError(
            f"sparse_latent_attend: kv width {kv.shape[-1]} != query width {q.shape[-1]}."
        )
    n, h, d = q.shape
    if ids.shape[0] != n:
        raise ValueError(f"sparse_latent_attend: ids has {ids.shape[0]} rows for {n} query tokens.")
    if sink is not None and sink.shape != (h,):
        raise ValueError(
            f"sparse_latent_attend: sink shape {tuple(sink.shape)} != ({h},) query heads."
        )
    if lengths is not None and q.is_cuda:
        # Device path: no host sync, one fixed shape (graph-capturable). Pads
        # past each row's length are masked; on CUDA, where reductions are not
        # bit-reproducible across shapes anyway, this is the same value.
        width = ids.shape[-1]
        beyond = torch.arange(width, device=ids.device).unsqueeze(0) >= lengths.unsqueeze(-1)
        return sparse_latent_attend(q, kv, ids.masked_fill(beyond, -1), sink, scale, numerics)
    if lengths is not None:
        out = torch.empty_like(q)
        for length in torch.unique(lengths).tolist():
            rows = (lengths == length).nonzero().squeeze(-1)
            sub_kv = kv[rows][:, :length] if kv.dim() == 3 else kv
            out[rows] = sparse_latent_attend(
                q[rows], sub_kv, ids[rows][:, :length], sink, scale, numerics
            )
        return out
    if kv.dim() == 2:
        gathered = gather(kv, ids)
    elif kv.dim() == 3:
        if kv.shape[:2] != ids.shape:
            raise ValueError(
                f"sparse_latent_attend: pre-gathered kv {tuple(kv.shape[:2])} does "
                f"not match the id list {tuple(ids.shape)}."
            )
        gathered = kv
    else:
        raise ValueError(f"sparse_latent_attend: kv must be 2-D or 3-D; got {tuple(kv.shape)}.")
    valid = ids >= 0
    sink_f = None if sink is None else sink.float().reshape(1, h)
    k = ids.shape[-1]
    tile = numerics.tile or max(k, 1)

    num = torch.zeros((n, h, d), device=q.device, dtype=torch.float32)
    run_max = torch.full((n, h), -1e30 if not numerics.sink_in_max else -torch.inf, device=q.device)
    if numerics.sink_in_max and sink_f is not None:
        run_max = sink_f.expand(n, h).clone()
    den = torch.zeros((n, h), device=q.device, dtype=torch.float32)
    qf = q.float()
    for begin in range(0, k, tile):
        g = gathered[:, begin : begin + tile].float()
        v = valid[:, begin : begin + tile]
        logits = torch.einsum("nhd,nkd->nhk", qf, g) * scale
        logits = logits.masked_fill(~v.unsqueeze(1), float("-inf"))
        new_max = torch.maximum(run_max, logits.amax(-1))
        # A row with no finite logit yet keeps max -inf; exp(-inf - -inf) is
        # nan, and its numerator/denominator are zero anyway.
        safe = torch.where(torch.isfinite(new_max), new_max, torch.zeros_like(new_max))
        rescale = torch.exp(run_max - safe)
        p = torch.exp(logits - safe.unsqueeze(-1))
        den = den * rescale + p.sum(-1)
        pv = p.to(numerics.p_dtype).float()
        num = num * rescale.unsqueeze(-1) + torch.einsum("nhk,nkd->nhd", pv, g)
        run_max = new_max
    if sink_f is not None:
        safe = torch.where(torch.isfinite(run_max), run_max, torch.zeros_like(run_max))
        den = den + torch.exp(sink_f - safe)
    out = num / den.clamp_min(torch.finfo(torch.float32).tiny).unsqueeze(-1)
    return out.to(q.dtype)


def attend_streams(
    q: torch.Tensor,
    streams: list[tuple[torch.Tensor, torch.Tensor]],
    sink: torch.Tensor | None,
    scale: float,
    numerics: AttendNumerics = DSV4_ATTEND,
    lengths: torch.Tensor | None = None,
) -> torch.Tensor:
    "Compute attention over several gathered latent streams using one softmax."
    gathered = torch.cat([g for g, _ in streams], dim=1)
    ids = torch.cat([i for _, i in streams], dim=1)
    return sparse_latent_attend(q, gathered, ids, sink, scale, numerics, lengths)


__all__ = [
    "DSV41_ATTEND",
    "DSV4_ATTEND",
    "AttendNumerics",
    "attend_streams",
    "gather",
    "sparse_latent_attend",
]
