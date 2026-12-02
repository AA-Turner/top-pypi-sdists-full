# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Host-side PyTorch reference dequantization for packed TQ4 data."

import torch


def _dequant_tq4(
    packed: torch.Tensor,  # (B, S, H, packed_dim) uint8
    norms: torch.Tensor,  # (B, S, H) float32
    centroids: torch.Tensor,  # (n_centroids,) float32
    out_dtype: torch.dtype = torch.bfloat16,
) -> torch.Tensor:
    "Dequantize packed TQ4 values to shape (B, S, H, 2 * packed_dim)."
    assert packed.dtype == torch.uint8
    assert centroids.dtype == torch.float32
    B, S, H, packed_dim = packed.shape
    head_dim = packed_dim * 2

    # Unpack nibbles: each byte → 2 nibbles
    lo = (packed & 0xF).long()  # (B, S, H, packed_dim)
    hi = ((packed >> 4) & 0xF).long()  # (B, S, H, packed_dim)
    # Interleave: out[..., 2k] = centroids[lo[..., k]], out[..., 2k+1] = centroids[hi[..., k]]
    nibbles = torch.stack([lo, hi], dim=-1).view(B, S, H, head_dim)
    out = centroids[nibbles] * norms.unsqueeze(-1)
    return out.to(out_dtype).contiguous()
