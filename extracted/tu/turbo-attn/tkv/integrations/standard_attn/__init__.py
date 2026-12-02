# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City
"Decode wrappers for the decompression-and-attention path."

from __future__ import annotations

import torch


def csr_to_dense_page_table(
    paged_kv_indptr: torch.Tensor,
    paged_kv_indices: torch.Tensor,
    paged_kv_last_page_len: torch.Tensor,
    page_size: int,
    B: int,
    device: torch.device,
) -> tuple[torch.Tensor, torch.Tensor]:
    "Convert CSR-style paged KV metadata into a dense page table and sequence lengths."
    indptr_cpu = paged_kv_indptr.cpu()
    pages_per_seq = (indptr_cpu[1:] - indptr_cpu[:-1]).tolist()
    max_pages = int(max(pages_per_seq)) if pages_per_seq else 0
    dense_table = torch.zeros((B, max_pages), dtype=torch.int32, device=device)
    for b in range(B):
        s = int(indptr_cpu[b].item())
        e = int(indptr_cpu[b + 1].item())
        dense_table[b, : (e - s)] = paged_kv_indices[s:e].to(torch.int32)

    pages_t = torch.tensor(pages_per_seq, dtype=torch.int32, device=device)
    cache_seqlens = (pages_t - 1) * page_size + paged_kv_last_page_len.to(torch.int32)
    return dense_table, cache_seqlens
