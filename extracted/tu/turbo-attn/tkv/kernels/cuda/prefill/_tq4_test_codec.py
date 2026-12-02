"Reference TQ4 codec for prefill tests and benchmarks."

from __future__ import annotations

import torch

# Fixed Gaussian quantile centroids for TQ4 (16 levels), normal-distribution
# optimal under MSE assuming inputs are mean-zero, variance ~1.
KCENT = torch.tensor(
    [
        -1.85,
        -1.42,
        -1.10,
        -0.84,
        -0.62,
        -0.42,
        -0.24,
        -0.08,
        0.08,
        0.24,
        0.42,
        0.62,
        0.84,
        1.10,
        1.42,
        1.85,
    ],
    dtype=torch.float32,
)


def tq4_compress(x: torch.Tensor, centroids: torch.Tensor):
    "Quantize and pack TQ4 values, returning packed data and row norms."
    assert x.ndim == 4
    B, S, H, D = x.shape
    assert D % 2 == 0
    assert centroids.numel() == 16
    cents = centroids.to(x.device).to(torch.float32)
    xf = x.float()
    norms = xf.abs().amax(dim=-1)
    norms_safe = norms.clamp(min=1e-6)
    xn = xf / norms_safe.unsqueeze(-1)
    diff = (xn.unsqueeze(-1) - cents.view(1, 1, 1, 1, 16)).abs()
    idx = diff.argmin(dim=-1).to(torch.uint8)
    lo = idx[..., 0::2]
    hi = idx[..., 1::2]
    packed = (lo | (hi << 4)).to(torch.uint8)
    return packed, norms.contiguous()
