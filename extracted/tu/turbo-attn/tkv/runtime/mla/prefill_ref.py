# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Engine-agnostic reference implementation for MLA prefill gather-dequant."

from __future__ import annotations

import torch

from tkv.codec import TkvCodec


def mla_prefill_reference(
    *,
    src_cache: torch.Tensor,
    dst: torch.Tensor,
    block_table: torch.Tensor,
    cu_seq_lens: torch.Tensor,
    token_to_seq: torch.Tensor,
    num_tokens: int,
    codec: TkvCodec,
    seq_starts: torch.Tensor | None = None,
) -> None:
    "Gather and decompress selected cache tokens into the destination workspace in place."
    # ── Contract checks ───────────────────────────────────────────────
    assert src_cache.dim() == 3 and src_cache.dtype == torch.uint8, (
        f"src_cache must be [num_blocks, block_size, slot_bytes] uint8, "
        f"got shape={tuple(src_cache.shape)} dtype={src_cache.dtype}"
    )
    assert dst.dtype == torch.bfloat16, f"dst must be bfloat16, got {dst.dtype}"
    assert dst.dim() == 2, f"dst must be [tot_tokens, head_dim], got {tuple(dst.shape)}"

    head_dim = codec._nope_dim + codec.rope_head_dim
    assert dst.shape[-1] == head_dim, f"dst last dim {dst.shape[-1]} != expected {head_dim}"
    assert dst.shape[0] >= num_tokens, f"dst rows {dst.shape[0]} < num_tokens {num_tokens}"
    if num_tokens == 0:
        return

    n_blocks, block_size, slot_bytes = src_cache.shape
    layout = codec.shared_kv_slot_layout()
    k_pd, norm_end, rope_end = layout.k_packed_dim, layout.norm_end, layout.rope_end
    assert slot_bytes == rope_end, (
        f"slot_bytes {slot_bytes} != expected {rope_end}; "
        f"cache layout drift (k_pd={k_pd} rope={codec.rope_head_dim})"
    )

    device = src_cache.device
    # Make sure the indexing tensors are on the same device.
    bt = block_table.to(device=device, dtype=torch.int32)
    cu = cu_seq_lens.to(device=device, dtype=torch.int32)
    t2s = token_to_seq.to(device=device, dtype=torch.int32)[:num_tokens]

    # ── Compute (block_id, slot_id) for every token ───────────────────
    # Per-token address math, matching the engine-side cache kernel:
    #   batch_id    = token_to_seq[token_id]
    #   batch_start = cu_seq_lens[batch_id]
    #   batch_offset = token_id - batch_start + (seq_starts[batch_id] or 0)
    #   block_table_id = batch_offset // block_size
    #   slot_id         = batch_offset % block_size
    #   block_id        = block_table[batch_id, block_table_id]
    token_ids = torch.arange(num_tokens, device=device, dtype=torch.int32)
    batch_ids = t2s.to(torch.int64)  # for safe gather below
    batch_starts = cu[batch_ids]  # [num_tokens] int32
    batch_offsets = token_ids - batch_starts  # int32

    if seq_starts is not None:
        ss = seq_starts.to(device=device, dtype=torch.int32)
        batch_offsets = batch_offsets + ss[batch_ids]

    block_table_ids = (batch_offsets // block_size).to(torch.int64)
    slot_ids = (batch_offsets % block_size).to(torch.int64)
    # Gather per-token block ids from the block_table.
    block_ids = bt[batch_ids, block_table_ids].to(torch.int64)  # [num_tokens]

    # ── Gather the packed slots ───────────────────────────────────────
    # Flatten cache [num_blocks, block_size, slot_bytes] -> [nb*bs, sb].
    flat_cache = src_cache.view(n_blocks * block_size, slot_bytes)
    flat_ids = block_ids * block_size + slot_ids  # [num_tokens] int64
    gathered = flat_cache[flat_ids]  # [num_tokens, slot_bytes] uint8

    # Split into (packed, norms, rope_tail) views.
    packed = gathered[:, :k_pd]  # [N, k_pd] uint8
    norms_view = gathered[:, k_pd:norm_end].view(dtype=torch.bfloat16)
    norms = norms_view[:, 0]  # [N] bf16
    rope_view = gathered[:, norm_end:rope_end].view(dtype=torch.bfloat16)
    rope_tail = rope_view.reshape(num_tokens, codec.rope_head_dim)  # [N, rope] bf16

    # ── Dequant via the codec ─────────────────────────────────────────
    # codec.decompress_shared_kv takes (packed, norms, rope_tail) and
    # returns [N, head_dim] bf16 with nope-in-original-space + rope-
    # passthrough. Mirror of decompress_into_bf16's math minus the
    # full-cache materialisation.
    decompressed = codec.decompress_shared_kv(packed, norms, rope_tail)
    # [N, head_dim] bf16
    assert decompressed.shape == (num_tokens, head_dim), (
        f"decompress_shared_kv returned {tuple(decompressed.shape)}, "
        f"expected ({num_tokens}, {head_dim})"
    )

    # Write into dst in-place, bit-for-bit (same dtype).
    dst[:num_tokens].copy_(decompressed)
