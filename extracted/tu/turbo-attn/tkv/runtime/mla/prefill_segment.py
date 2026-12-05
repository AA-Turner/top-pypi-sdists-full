# SPDX-License-Identifier: Apache-2.0
"""Single-sequence chunked prefill directly from paged 4-bit MLA slots."""

from __future__ import annotations

import torch

from tkv.kernels.mla_geometry import supports_k4_latent


def select_segmented_prefill(
    *,
    k_bit_width: int,
    kv_lora_rank: int,
    qk_nope_head_dim: int,
    qk_rope_head_dim: int,
    v_head_dim: int,
    projection_dtype: torch.dtype,
):
    """Return the native single-sequence implementation for a qualified MLA layout."""
    if (
        supports_k4_latent(k_bit_width, kv_lora_rank, qk_rope_head_dim)
        and (qk_nope_head_dim, v_head_dim) == (128, 128)
        and projection_dtype == torch.bfloat16
    ):
        return prefill_k4_segmented
    return None


def prefill_k4_segmented(
    *,
    query,
    cache,
    block_table,
    codec,
    kv_b_weight,
    scale,
    total_kv,
    key_chunk,
    output,
    nope_dim,
    value_dim,
):
    """Attend first to new causal keys, then merge earlier, noncausal prefix tiles."""
    from tkv.kernels.cuda.prefill.online_softmax_merge import merge_partial_
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
    from tkv.kernels.loaders import BypassLoader
    from tkv.kernels.mla_prefill_kv import prepare_mla_prefill_kv
    from tkv.kernels.mla_prefill_segment import gather_k4_segment

    rows, heads, _ = query.shape
    prefix = total_kv - rows
    if rows <= 0 or prefix < 0 or key_chunk < 1:
        raise ValueError("invalid single-sequence MLA prefill lengths")
    if kv_b_weight.dtype != torch.bfloat16:
        raise ValueError("the gathered MLA projection requires prebound BF16 weights")
    q = query.unsqueeze(0).contiguous()
    acc = torch.empty((rows, heads, value_dim), dtype=torch.float32, device=q.device)
    acc_lse = torch.empty((rows, heads), dtype=torch.float32, device=q.device)
    lse = torch.empty((heads, rows), dtype=torch.float32, device=q.device).T
    out = torch.empty_like(q)

    def attend(start, length, first, last):
        latent, rope = gather_k4_segment(cache, block_table, codec, start, length)
        projected = torch.nn.functional.linear(latent, kv_b_weight).view(
            length, heads, nope_dim + value_dim
        )
        keys, values = prepare_mla_prefill_kv(projected, rope, nope_dim, dtype=q.dtype)
        turbo_prefill(
            q,
            loader=BypassLoader.from_bf16(keys, values, is_paged=False),
            causal=first,
            softmax_scale=scale,
            lse_out=lse.unsqueeze(0),
            out=out,
        )
        merge_partial_(
            acc,
            acc_lse,
            None,
            out[0, ..., :value_dim],
            lse,
            initialize=first,
            output=output if last else None,
        )

    attend(prefix, rows, True, prefix == 0)
    for start in range(0, prefix, key_chunk):
        length = min(key_chunk, prefix - start)
        attend(start, length, False, start + length == prefix)


def warm_k4_segmented(
    *, codec, kv_b_weight, heads, dtype, page_size, query_length, key_chunk, scale
):
    """Exercise causal, intermediate, final and single-tile paths before serving."""
    device = kv_b_weight.device
    # The table can alias one read-only page. Warm cost then depends on the tile size
    # rather than the physical cache capacity of the deployment.
    rows = max(1, min(query_length, 512))
    tile = max(1, min(key_chunk, 4096))
    total = rows + 2 * tile
    size = codec.shared_kv_slot_layout().slot_bytes
    page = torch.zeros((1, page_size, size), dtype=torch.uint8, device=device)
    table = torch.zeros((1, (total + page_size - 1) // page_size), dtype=torch.int32, device=device)
    query = torch.zeros((rows, heads, 192), dtype=dtype, device=device)
    output = torch.empty((rows, heads, 128), dtype=dtype, device=device)
    for length in (rows, total):
        prefill_k4_segmented(
            query=query,
            cache=page,
            block_table=table,
            codec=codec,
            kv_b_weight=kv_b_weight,
            scale=scale,
            total_kv=length,
            key_chunk=tile,
            output=output,
            nope_dim=128,
            value_dim=128,
        )
