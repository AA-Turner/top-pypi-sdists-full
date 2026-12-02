# SPDX-License-Identifier: Apache-2.0
"Kernel operations for tkv."

from __future__ import annotations

import torch

_backend: str | None = None


_has_triton: bool | None = None
_has_cuda: bool | None = None


def _check_triton() -> bool:
    global _has_triton
    if _has_triton is None:
        try:
            import triton  # noqa: F401

            from tkv.codec import triton_kernels as _  # noqa: F401

            _has_triton = True
        except ImportError:
            _has_triton = False
    return _has_triton


def _check_cuda() -> bool:
    global _has_cuda
    if _has_cuda is None:
        try:
            from tkv.kernels import cuda as _  # noqa: F401

            _has_cuda = True
        except ImportError:
            _has_cuda = False
    return _has_cuda


def get_backend() -> str:
    """Return the active kernel backend name."""
    global _backend
    if _backend is not None:
        return _backend
    if _check_cuda():
        _backend = "cuda"
    elif _check_triton():
        _backend = "triton"
    else:
        _backend = "pytorch"
    return _backend


def compress(
    x: torch.Tensor,
    R_fwd: torch.Tensor,
    boundaries: torch.Tensor,
    bit_width: int,
    head_dim: int,
) -> tuple[torch.Tensor, torch.Tensor]:
    "Compress vectors into packed indices and norms."
    if _check_triton() and x.is_cuda:
        from tkv.codec.triton_kernels import triton_compress

        return triton_compress(x, R_fwd, boundaries, bit_width, head_dim)
    # Fallback to PyTorch
    from tkv.core import pack_indices, quantize

    # quantize() only reads centroids.shape[0] (for the index clamp); the
    # values are unused. num_centroids = 2**bit_width = num_boundaries + 1.
    centroids_shape = x.new_empty(1 << bit_width)
    indices, norms = quantize(x, R_fwd, centroids_shape, boundaries, head_dim)
    return pack_indices(indices, bit_width, head_dim), norms


def decompress_raw(
    packed: torch.Tensor,
    norms: torch.Tensor,
    centroids: torch.Tensor,
    bit_width: int,
    head_dim: int,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    "Decompress packed vectors without rotation."
    if _check_triton() and packed.is_cuda:
        from tkv.codec.triton_kernels import triton_decompress_raw

        return triton_decompress_raw(packed, norms, centroids, bit_width, head_dim, out=out)
    # Fallback to PyTorch
    from tkv.core import dequantize_raw, unpack_indices

    indices = unpack_indices(packed, bit_width, head_dim)
    return dequantize_raw(indices, norms, centroids)


def decompress(
    packed: torch.Tensor,
    norms: torch.Tensor,
    R_inv: torch.Tensor,
    centroids: torch.Tensor,
    bit_width: int,
    head_dim: int,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    "Decompress packed vectors with rotation."
    if _check_triton() and packed.is_cuda:
        from tkv.codec.triton_kernels import triton_decompress

        return triton_decompress(packed, norms, R_inv, centroids, bit_width, head_dim, out=out)
    # Fallback to PyTorch
    from tkv.core import dequantize, unpack_indices

    indices = unpack_indices(packed, bit_width, head_dim)
    return dequantize(indices, norms, R_inv, centroids, head_dim)
