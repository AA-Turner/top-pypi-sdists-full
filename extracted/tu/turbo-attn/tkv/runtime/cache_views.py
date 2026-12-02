# SPDX-License-Identifier: Apache-2.0
"Provides zero-copy typed views of the TKV paged cache."

from __future__ import annotations

from dataclasses import dataclass

import torch

# Norm storage: 2 bytes per per-head norm (bf16). Mirrors the constant
# the vLLM backend exports via ``TKV_NORM_BYTES`` /
# ``TKV_NORM_TORCH_DTYPE`` — kept here for engine-agnostic reuse.
NORM_BYTES = 2
NORM_TORCH_DTYPE = torch.bfloat16


@dataclass(frozen=True)
class CacheViews:
    "Typed zero-copy views into paged cache storage."

    k_packed: torch.Tensor
    v_packed: torch.Tensor
    k_norms: torch.Tensor
    v_norms: torch.Tensor
    k_norms_bf16: torch.Tensor
    v_norms_bf16: torch.Tensor
    prefill_k_packed_i32: torch.Tensor
    prefill_v_packed_i32: torch.Tensor
    prefill_k_norms_bf16: torch.Tensor
    prefill_v_norms_bf16: torch.Tensor


def compute_cache_views(
    kv_cache: torch.Tensor,
    *,
    num_kv_heads: int,
    k_norm_off: int,
    v_packed_off: int,
    v_norm_off: int,
    k_pd: int,
    v_pd: int,
) -> CacheViews:
    """Build all reshape views for one ``kv_cache`` tensor.

    Args:
        kv_cache: ``(NB, BS, slot_bytes)`` uint8 paged cache.
        num_kv_heads: H — number of KV heads in this layer.
        k_norm_off: byte offset of the K norms (``fused_cs_layout``).
        v_packed_off: byte offset of the V codes.
        v_norm_off: byte offset of the V norms. (K codes start at 0.)
        k_pd, v_pd: per-head packed bytes for K and V.

    Returns: :class:`CacheViews` with all 10 views.
    """
    from tkv.kernels.cuda_compress_store import slot_norm_stride, slot_section

    NB, BS = kv_cache.shape[0], kv_cache.shape[1]
    H = num_kv_heads
    ns = slot_norm_stride(kv_cache, H, k_norm_off, v_norm_off)

    def sec(off, nbytes, norm=False):
        return slot_section(kv_cache, off, nbytes, ns, norm)

    k_packed = sec(0, H * k_pd).reshape(NB, BS, H, k_pd)
    v_packed = sec(v_packed_off, H * v_pd).reshape(NB, BS, H, v_pd)
    # Norms: H * NORM_BYTES at each norm section's offset.
    k_norms = sec(k_norm_off, H * NORM_BYTES, True).reshape(NB, BS, H, NORM_BYTES)
    v_norms = sec(v_norm_off, H * NORM_BYTES, True).reshape(NB, BS, H, NORM_BYTES)
    # Bf16 reinterpret views (zero-copy). Kernels load bf16, cast to
    # fp32 internally.
    k_norms_bf16 = k_norms.view(NORM_TORCH_DTYPE).squeeze(-1)
    v_norms_bf16 = v_norms.view(NORM_TORCH_DTYPE).squeeze(-1)
    # Turbo prefill paged-mode views: pre-bit-cast int32 packed + bf16 norm
    # views the varlen wrapper otherwise rebuilds per call.
    # All bit-cast reinterprets of the same storage — zero copy.
    prefill_k_packed_i32 = sec(0, H * k_pd).reshape(NB, BS, H, k_pd).view(torch.int32)
    prefill_v_packed_i32 = sec(v_packed_off, H * v_pd).reshape(NB, BS, H, v_pd).view(torch.int32)
    prefill_k_norms_bf16 = (
        sec(k_norm_off, H * NORM_BYTES, True).view(NORM_TORCH_DTYPE).reshape(NB, BS, H)
    )
    prefill_v_norms_bf16 = (
        sec(v_norm_off, H * NORM_BYTES, True).view(NORM_TORCH_DTYPE).reshape(NB, BS, H)
    )

    return CacheViews(
        k_packed=k_packed,
        v_packed=v_packed,
        k_norms=k_norms,
        v_norms=v_norms,
        k_norms_bf16=k_norms_bf16,
        v_norms_bf16=v_norms_bf16,
        prefill_k_packed_i32=prefill_k_packed_i32,
        prefill_v_packed_i32=prefill_v_packed_i32,
        prefill_k_norms_bf16=prefill_k_norms_bf16,
        prefill_v_norms_bf16=prefill_v_norms_bf16,
    )


class CacheViewsCache:
    "Caches computed views for a paged cache tensor."

    def __init__(
        self,
        *,
        num_kv_heads: int,
        k_norm_off: int,
        v_packed_off: int,
        v_norm_off: int,
        k_pd: int,
        v_pd: int,
    ) -> None:
        self._H = num_kv_heads
        self._k_norm_off = k_norm_off
        self._v_packed_off = v_packed_off
        self._v_norm_off = v_norm_off
        self._k_pd = k_pd
        self._v_pd = v_pd
        self._cached_id: int | None = None
        self._cached_views: CacheViews | None = None

    def get(self, kv_cache: torch.Tensor) -> CacheViews:
        """Return the cached views, rebuilding when ``kv_cache`` was
        reallocated (changed ``data_ptr()``)."""
        cache_id = kv_cache.data_ptr()
        if self._cached_id != cache_id or self._cached_views is None:
            self._cached_views = compute_cache_views(
                kv_cache,
                num_kv_heads=self._H,
                k_norm_off=self._k_norm_off,
                v_packed_off=self._v_packed_off,
                v_norm_off=self._v_norm_off,
                k_pd=self._k_pd,
                v_pd=self._v_pd,
            )
            self._cached_id = cache_id
        return self._cached_views
