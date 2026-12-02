# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City
"Decode entry point using the Turbo CuTeDSL prefill kernel."

from __future__ import annotations

import torch


def decode_attn_cute(
    q: torch.Tensor,
    kv_scratch: torch.Tensor,
    paged_kv_indptr: torch.Tensor,
    paged_kv_indices: torch.Tensor,
    paged_kv_last_page_len: torch.Tensor,
    *,
    softmax_scale: float | None = None,
    sliding_window: int | None = None,
    softcap: float = 0.0,
    alibi_slopes: torch.Tensor | None = None,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    "Run paged decode attention using the Turbo CuTeDSL prefill kernel."
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
    from tkv.kernels.loaders import BypassLoader

    assert q.dtype == torch.bfloat16, f"q must be bf16, got {q.dtype}"
    assert kv_scratch.dtype == torch.bfloat16, f"kv_scratch must be bf16, got {kv_scratch.dtype}"
    assert kv_scratch.dim() == 5, (
        f"kv_scratch must be 5-D NHD combined "
        f"(num_pages, page_size, 2, H_kv, D), got {kv_scratch.shape}"
    )
    assert kv_scratch.shape[2] == 2

    B, H_q, D = q.shape
    _num_pages, page_size, _two, H_kv, D_kv = kv_scratch.shape
    assert D_kv == D
    assert H_q % H_kv == 0

    if softmax_scale is None:
        softmax_scale = 1.0 / (D**0.5)

    # Slice combined NHD into separate K, V (strided views).
    # Both K and V slices are NOT C-contiguous (stride between rows
    # includes the V slab between them), but the inner (H_kv, D) axes
    # are contiguous within each (num_pages, page_size) slot. The
    # BypassLoader hot path indexes element-by-element, so strided OK.
    # The kernel-cache key includes the tensor's strides implicitly
    # via the cute layout, so we materialise contiguous K and V here for
    # a stable cache key. Pre-allocating K/V slabs separately would skip
    # the copy.
    k_paged = kv_scratch[:, :, 0].contiguous()  # (NB, BS, H_kv, D)
    v_paged = kv_scratch[:, :, 1].contiguous()

    # CSR → dense page table (B, max_pages_per_seq) int32 + per-request
    # K seqlen. The BypassLoader paged mode consumes this format directly.
    from tkv.integrations.standard_attn import csr_to_dense_page_table

    page_table, seq_lens_k = csr_to_dense_page_table(
        paged_kv_indptr,
        paged_kv_indices,
        paged_kv_last_page_len,
        page_size,
        B,
        q.device,
    )

    # Build cu_seqlens_q = [0, 1, 2, ..., B] (decode: q_len=1 per req)
    cu_seqlens_q = torch.arange(0, B + 1, dtype=torch.int32, device=q.device)
    # Build cu_seqlens_k from seq_lens_k via cumulative sum.
    # Paged mode reads the per-seq slice of K via the page table;
    # cu_seqlens_k still feeds the kernel for the seqlen mask.
    cu_seqlens_k = torch.zeros(B + 1, dtype=torch.int32, device=q.device)
    cu_seqlens_k[1:] = torch.cumsum(seq_lens_k, dim=0).to(torch.int32)

    max_seqlen_k = int(seq_lens_k.max().item()) if B > 0 else 0

    # Q to varlen shape (1, total_q=B, H_q, D).
    q_varlen = q.unsqueeze(0).contiguous()

    loader = BypassLoader.from_bf16(
        k_paged,
        v_paged,
        is_paged=True,
        paged_block_size=page_size,
        page_table=page_table,
    )

    window_size_left = sliding_window if (sliding_window and sliding_window > 0) else None
    window_size_right = 0 if window_size_left is not None else None

    out_varlen = turbo_prefill(
        q_varlen,
        loader=loader,
        causal=True,
        softmax_scale=softmax_scale,
        cu_seqlens_q=cu_seqlens_q,
        cu_seqlens_k=cu_seqlens_k,
        max_seqlen_q=1,
        max_seqlen_k=max_seqlen_k,
        window_size_left=window_size_left,
        window_size_right=window_size_right,
        softcap=softcap,
        alibi_slopes=alibi_slopes,
    )
    # out_varlen is (1, B, H_q, D) → squeeze + return (B, H_q, D)
    result = out_varlen.squeeze(0)
    if out is not None:
        out.copy_(result)
        return out
    return result
