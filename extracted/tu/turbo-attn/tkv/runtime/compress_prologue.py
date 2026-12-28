# SPDX-License-Identifier: Apache-2.0
"Runs a TKVCore step with raw projection rows using a compress-store prologue."

from __future__ import annotations

from typing import Any

import torch

from tkv.kernels.cuda_compress_store import CompressPrologue


def compress_store_with_prologue(
    core: Any,
    query: torch.Tensor,
    key: torch.Tensor,
    value: torch.Tensor,
    kv_cache: torch.Tensor,
    attn_metadata: Any,
    num_actual_tokens: int,
    *,
    q_norm_w: torch.Tensor | None,
    k_norm_w: torch.Tensor | None,
    norm_mode: int,
    eps: float,
    positions: torch.Tensor | None,
    cos: torch.Tensor | None,
    sin: torch.Tensor | None,
    rot_dim: int,
    q_out: torch.Tensor | None = None,
    k_out: torch.Tensor | None = None,
    v_out: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, tuple[torch.Tensor, torch.Tensor] | None]:
    "Runs only the compress-store + Q/K/V prologue (usable on a side stream to overlap with QSA indexing)."
    if core.is_kv_sharing:
        raise ValueError(
            "compress_store_with_prologue: a KV-sharing layer runs no compress-store "
            "launch to carry the prologue"
        )
    rows = int(key.shape[0])
    dev = key.device
    if k_out is None:
        k_out = torch.empty((rows, *key.shape[1:]), dtype=torch.bfloat16, device=dev)
    if v_out is None:
        v_out = (
            value
            if value.dtype == torch.bfloat16 and value.is_contiguous()
            else torch.empty((rows, *value.shape[1:]), dtype=torch.bfloat16, device=dev)
        )
    if q_out is None:
        q_out = torch.empty(tuple(query.shape), dtype=torch.bfloat16, device=dev)
    pre = CompressPrologue(
        k_raw=key,
        v_raw=value,
        q_raw=query,
        q_out=q_out,
        q_norm_w=q_norm_w,
        k_norm_w=k_norm_w,
        norm_mode=int(norm_mode),
        eps=float(eps),
        positions=positions,
        cos=cos,
        sin=sin,
        rot_dim=int(rot_dim),
    )
    emit_rotated = core.emit_rotated_for(attn_metadata, num_actual_tokens)
    q_oscar = (
        None
        if emit_rotated or rows != num_actual_tokens
        else core._decode_q_oscar(q_out, attn_metadata, num_actual_tokens)
    )
    q_pre = core.compress_store(
        k_out,
        v_out,
        kv_cache,
        attn_metadata.slot_mapping[:num_actual_tokens],
        emit_rotated=emit_rotated,
        ring_dst=getattr(attn_metadata, "_tq_ring_dst", None),
        pre=pre,
        q_oscar=q_oscar,
    )
    q_oscar_pre = None if q_pre is None else (q_oscar[0], q_pre)
    return q_out, k_out, v_out, q_oscar_pre


def attend_after_prologue(
    core: Any,
    q_out: torch.Tensor,
    k_out: torch.Tensor,
    v_out: torch.Tensor,
    kv_cache: torch.Tensor,
    attn_metadata: Any,
    output: torch.Tensor,
    num_actual_tokens: int,
    *,
    q_oscar_pre: tuple[torch.Tensor, torch.Tensor] | None = None,
    ancestor_mask: torch.Tensor | None = None,
) -> torch.Tensor:
    "Runs TKVCore.attend_step after compress_store_with_prologue has completed."
    core._q_oscar_pre = q_oscar_pre
    try:
        return core.attend_step(
            q_out,
            k_out,
            v_out,
            kv_cache,
            attn_metadata,
            output,
            num_actual_tokens,
            ancestor_mask=ancestor_mask,
        )
    finally:
        core._q_oscar_pre = None


def forward_with_prologue(
    core: Any,
    query: torch.Tensor,
    key: torch.Tensor,
    value: torch.Tensor,
    kv_cache: torch.Tensor,
    attn_metadata: Any,
    output: torch.Tensor,
    num_actual_tokens: int,
    *,
    q_norm_w: torch.Tensor | None,
    k_norm_w: torch.Tensor | None,
    norm_mode: int,
    eps: float,
    positions: torch.Tensor | None,
    cos: torch.Tensor | None,
    sin: torch.Tensor | None,
    rot_dim: int,
    ancestor_mask: torch.Tensor | None = None,
) -> torch.Tensor:
    "Runs TKVCore on raw projection rows; KV-sharing layers are unsupported."
    q_out, k_out, v_out, q_oscar_pre = compress_store_with_prologue(
        core,
        query,
        key,
        value,
        kv_cache,
        attn_metadata,
        num_actual_tokens,
        q_norm_w=q_norm_w,
        k_norm_w=k_norm_w,
        norm_mode=norm_mode,
        eps=eps,
        positions=positions,
        cos=cos,
        sin=sin,
        rot_dim=rot_dim,
    )
    return attend_after_prologue(
        core,
        q_out,
        k_out,
        v_out,
        kv_cache,
        attn_metadata,
        output,
        num_actual_tokens,
        q_oscar_pre=q_oscar_pre,
        ancestor_mask=ancestor_mask,
    )
