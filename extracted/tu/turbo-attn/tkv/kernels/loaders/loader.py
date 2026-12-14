# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Loader types for selecting KV formats during prefill and decode."

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import torch

from tkv.core import check_codebook_family, vq2_codebook_for_kernel
from tkv.kernels.loaders.ring import RingLayer

# ──────────────────────────────────────────────────────────────────────
# Prefill side.
# ──────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class PrefillLoader:
    "Per-format prefill loader configuration and runtime tensors."

    kind: str
    fill_K: Callable[..., None]
    fill_V: Callable[..., None]
    format_tensors_K: tuple[torch.Tensor, ...]
    format_tensors_V: tuple[torch.Tensor, ...]
    cache_axes: tuple[Any, ...]
    # Optional page table (paged mode). When non-None, the tensor flows
    # through the kernel via the ``tq_loader_tensors`` hook tail
    # slot. Kept as a separate field (rather than appended to
    # ``format_tensors_*``) so the kernel side's tuple unpack is
    # uniform across loaders.
    page_table: torch.Tensor | None = None
    # ``is_paged`` is a constexpr at compile time and a runtime branch
    # in the dispatcher's view-construction. It's redundant with
    # ``page_table is not None`` but explicit so the dispatcher doesn't
    # need to reach inside the page-table tensor on every call.
    is_paged: bool = False
    paged_block_size: int = 32


# Stable identity for fill_K / fill_V used in the kernel-cache key.
# A cute-DSL ``@cute.jit`` function is decorated; its ``__module__`` +
# ``__qualname__`` are stable across calls and across processes (and do
# not change between Python sessions for the same source). Using ``id()``
# would re-key on every reimport.
def _fn_identity(fn: Callable[..., Any]) -> tuple[str, str]:
    """Return ``(module, qualname)`` for a ``@cute.jit``-decorated function."""
    inner = getattr(fn, "__wrapped__", fn)
    mod = getattr(inner, "__module__", "")
    qn = getattr(inner, "__qualname__", getattr(inner, "__name__", str(inner)))
    return (mod, qn)


def _vq2_normalised_centroids(
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    k_bw: int,
    v_bw: int,
    vq_mode_k: bool,
    vq_mode_v: bool,
) -> tuple[torch.Tensor, torch.Tensor]:
    "Normalize VQ2 codebooks for kernel use."
    if vq_mode_k:
        k_centroids = vq2_codebook_for_kernel(k_centroids, k_bw, "k")
    else:
        check_codebook_family(k_centroids, k_bw, "k", False)
    if vq_mode_v:
        v_centroids = vq2_codebook_for_kernel(v_centroids, v_bw, "v")
    else:
        check_codebook_family(v_centroids, v_bw, "v", False)
    return k_centroids, v_centroids


# ──────────────────────────────────────────────────────────────────────
# TKV codec loader (the canonical bundled loader).
# ──────────────────────────────────────────────────────────────────────


class TkvLoader(PrefillLoader):
    "Prefill loader for TKV-compressed KV caches."

    @classmethod
    def from_compressed(
        cls,
        *,
        k_packed: torch.Tensor,
        v_packed: torch.Tensor,
        k_norms: torch.Tensor,
        v_norms: torch.Tensor,
        k_centroids: torch.Tensor,
        v_centroids: torch.Tensor,
        k_bw: int = 4,
        v_bw: int = 4,
        is_paged: bool = False,
        paged_block_size: int = 32,
        page_table: torch.Tensor | None = None,
        vq_mode_k: bool = False,
        vq_mode_v: bool = False,
    ) -> TkvLoader:
        "Construct a TkvLoader from compressed KV tensors."
        from tkv.kernels.loaders.tkv import tkv_fill

        # Loader -> tkv_fill -> the Turbo CuTeDSL prefill kernel. Byte-aligned
        # widths (2/4/8) take dedicated fast paths; bitstream widths
        # (3/5/6/7) take the per-element funnel-shift path. See
        # ``tkv.kernels.loaders.tkv.tkv_fill`` for the per-bw branch
        # selection (constexpr-DCE'd at compile).
        assert 2 <= k_bw <= 8, f"k_bw must be in [2, 8] (TKV codec range), got {k_bw}"
        assert 2 <= v_bw <= 8, f"v_bw must be in [2, 8] (TKV codec range), got {v_bw}"
        assert k_centroids.dtype == torch.float32
        assert v_centroids.dtype == torch.float32
        assert k_norms.dtype == torch.bfloat16
        assert v_norms.dtype == torch.bfloat16
        k_centroids, v_centroids = _vq2_normalised_centroids(
            k_centroids, v_centroids, k_bw, v_bw, vq_mode_k, vq_mode_v
        )
        return cls(
            kind="tkv",
            fill_K=tkv_fill,
            fill_V=tkv_fill,
            format_tensors_K=(k_packed, k_norms, k_centroids),
            format_tensors_V=(v_packed, v_norms, v_centroids),
            cache_axes=(
                int(k_bw),
                int(v_bw),
                bool(is_paged),
                int(paged_block_size),
                bool(vq_mode_k),
                bool(vq_mode_v),
            ),
            page_table=page_table,
            is_paged=bool(is_paged),
            paged_block_size=int(paged_block_size),
        )

    @property
    def k_bw(self) -> int:
        """K-side bit width (first constexpr cache axis)."""
        return int(self.cache_axes[0])

    @property
    def v_bw(self) -> int:
        """V-side bit width (second constexpr cache axis)."""
        return int(self.cache_axes[1])

    @property
    def vq_mode_k(self) -> bool:
        "Whether K uses the VQ decode variant."
        return bool(self.cache_axes[4])

    @property
    def vq_mode_v(self) -> bool:
        "Whether V uses the VQ decode variant."
        return bool(self.cache_axes[5])

    @property
    def vq_mode(self) -> bool:
        "Whether either side uses the VQ codebook."
        return self.vq_mode_k or self.vq_mode_v


# ──────────────────────────────────────────────────────────────────────
# Hybrid (compressed past + fresh rotated current) loader — the
# fresh-diagonal single-launch continuation-prefill format.
# ──────────────────────────────────────────────────────────────────────


class HybridLoader(TkvLoader):
    "Prefill loader combining compressed past KV with fresh rotated KV."

    @classmethod
    def from_compressed_with_fresh(
        cls,
        *,
        k_packed: torch.Tensor,
        v_packed: torch.Tensor,
        k_norms: torch.Tensor,
        v_norms: torch.Tensor,
        k_centroids: torch.Tensor,
        v_centroids: torch.Tensor,
        fresh_k: torch.Tensor,
        fresh_v: torch.Tensor,
        cached_len: torch.Tensor,
        fresh_off: torch.Tensor,
        k_bw: int = 4,
        v_bw: int = 4,
        is_paged: bool = False,
        paged_block_size: int = 32,
        page_table: torch.Tensor | None = None,
        vq_mode_k: bool = False,
        vq_mode_v: bool = False,
    ) -> HybridLoader:
        "Construct a HybridLoader from compressed KV and fresh KV tensors."
        from tkv.kernels.loaders.hybrid import hybrid_fill

        assert 2 <= k_bw <= 8, f"k_bw must be in [2, 8] (TKV codec range), got {k_bw}"
        assert 2 <= v_bw <= 8, f"v_bw must be in [2, 8] (TKV codec range), got {v_bw}"
        assert k_centroids.dtype == torch.float32
        assert v_centroids.dtype == torch.float32
        assert k_norms.dtype == torch.bfloat16
        assert v_norms.dtype == torch.bfloat16
        assert fresh_k.dtype in (torch.bfloat16, torch.float16), (
            f"fresh_k must be bf16/fp16, got {fresh_k.dtype}"
        )
        assert fresh_v.dtype == fresh_k.dtype
        assert fresh_k.dim() == 4 and fresh_k.shape[0] == 1, (
            f"fresh_k must be (1, total_fresh, H_kv, D), got {tuple(fresh_k.shape)}"
        )
        assert cached_len.dtype == torch.int32 and fresh_off.dtype == torch.int32
        assert cached_len.dim() == 1 and fresh_off.shape == cached_len.shape
        k_centroids, v_centroids = _vq2_normalised_centroids(
            k_centroids, v_centroids, k_bw, v_bw, vq_mode_k, vq_mode_v
        )
        return cls(
            kind="tkv_hybrid",
            fill_K=hybrid_fill,
            fill_V=hybrid_fill,
            format_tensors_K=(k_packed, k_norms, k_centroids, fresh_k, cached_len, fresh_off),
            format_tensors_V=(v_packed, v_norms, v_centroids, fresh_v, cached_len, fresh_off),
            cache_axes=(
                int(k_bw),
                int(v_bw),
                bool(is_paged),
                int(paged_block_size),
                bool(vq_mode_k),
                bool(vq_mode_v),
            ),
            page_table=page_table,
            is_paged=bool(is_paged),
            paged_block_size=int(paged_block_size),
        )


# ──────────────────────────────────────────────────────────────────────
# Bypass (raw bf16/fp16) loader — bundled reference for non-codec KV.
# ──────────────────────────────────────────────────────────────────────


class BypassLoader(PrefillLoader):
    "Prefill loader for raw bf16 or fp16 KV caches."

    @classmethod
    def from_bf16(
        cls,
        k: torch.Tensor,
        v: torch.Tensor,
        *,
        is_paged: bool = False,
        paged_block_size: int = 32,
        page_table: torch.Tensor | None = None,
    ) -> BypassLoader:
        "Construct a BypassLoader from raw bf16 or fp16 KV tensors."
        from tkv.kernels.loaders.bypass import bypass_fill

        assert k.dtype == v.dtype, f"k.dtype ({k.dtype}) != v.dtype ({v.dtype})"
        assert k.dtype in (
            torch.bfloat16,
            torch.float16,
        ), f"BypassLoader expects bf16/fp16, got {k.dtype}"
        return cls(
            kind="bypass",
            fill_K=bypass_fill,
            fill_V=bypass_fill,
            format_tensors_K=(k,),
            format_tensors_V=(v,),
            cache_axes=(bool(is_paged), int(paged_block_size)),
            page_table=page_table,
            is_paged=bool(is_paged),
            paged_block_size=int(paged_block_size),
        )


# ──────────────────────────────────────────────────────────────────────
# Decode side.
# ──────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class DecodeLoader:
    "Per-format loader configuration for paged KV decoding."

    loader_name: str
    # Constexpr axes that gate the .cu compile cache (bit widths, etc.).
    cache_axes: tuple[Any, ...]
    # Common paged-cache fields — every decode loader needs these.
    kv_cache: torch.Tensor
    paged_kv_indptr: torch.Tensor
    paged_kv_indices: torch.Tensor
    paged_kv_last_page_len: torch.Tensor
    page_size: int
    num_kv_heads: int


@dataclass(frozen=True)
class TkvDecodeLoader(DecodeLoader):
    "Loader for TKV-codec paged KV decoding."

    k_centroids: torch.Tensor = None  # type: ignore[assignment]
    v_centroids: torch.Tensor = None  # type: ignore[assignment]
    k_packed_off: int = 0
    k_norm_off: int = 0
    v_packed_off: int = 0
    v_norm_off: int = 0
    k_packed_dim: int = 0
    v_packed_dim: int = 0
    # Page-tail slots (fused_cs_layout with a page size): bytes per token of
    # the page's norm tail; the norm offsets are then from the page base and
    # the code rows sit at the token stride less this. 0: norms in the row.
    norm_stride: int = 0
    k_bw: int = 4
    v_bw: int = 4
    # Per-side group-2 VQ decode: a VQ side's centroids holds the flat
    # (256*2,) VQ codebook instead of the (2**bw,) scalar Lloyd table; the
    # compiled kernel module must be the matching VQ_MODE_K / VQ_MODE_V
    # variant (see turbo_attn_decode.py's per-side threading) or it will
    # misinterpret the buffer layout. ``vq_mode`` is the derived family
    # switch (vq_mode_k or vq_mode_v).
    vq_mode: bool = False
    vq_mode_k: bool = False
    vq_mode_v: bool = False
    # s8 ring: the newest positions read from an s8 copy of the compress
    # kernel's rotated output (see :mod:`tkv.kernels.loaders.ring`).
    ring_q: torch.Tensor | None = None
    ring_s: torch.Tensor | None = None
    ring_tag: torch.Tensor | None = None
    ring_w: int = 0
    ring_entries: int = 0

    @classmethod
    def from_compressed(
        cls,
        *,
        kv_cache: torch.Tensor,
        k_centroids: torch.Tensor,
        v_centroids: torch.Tensor,
        paged_kv_indptr: torch.Tensor,
        paged_kv_indices: torch.Tensor,
        paged_kv_last_page_len: torch.Tensor,
        page_size: int,
        num_kv_heads: int,
        k_packed_off: int = 0,
        k_norm_off: int = 0,
        v_packed_off: int = 0,
        v_norm_off: int = 0,
        k_packed_dim: int = 0,
        v_packed_dim: int = 0,
        k_bw: int = 4,
        v_bw: int = 4,
        vq_mode_k: bool = False,
        vq_mode_v: bool = False,
        ring: RingLayer | None = None,
    ) -> TkvDecodeLoader:
        "Construct a TkvDecodeLoader from a TKV paged cache."
        assert k_bw in (2, 3, 4, 5, 6, 7, 8), f"k_bw must be 2..8, got {k_bw}"
        assert v_bw in (2, 3, 4, 5, 6, 7, 8), f"v_bw must be 2..8, got {v_bw}"
        check_codebook_family(k_centroids, k_bw, "k", vq_mode_k)
        check_codebook_family(v_centroids, v_bw, "v", vq_mode_v)
        from tkv.kernels.cuda_compress_store import slot_norm_stride

        norm_stride = slot_norm_stride(kv_cache, num_kv_heads, k_norm_off, v_norm_off)
        return cls(
            loader_name="tkv",
            cache_axes=(k_bw, v_bw),
            kv_cache=kv_cache,
            paged_kv_indptr=paged_kv_indptr.contiguous().to(torch.int32),
            paged_kv_indices=paged_kv_indices.contiguous().to(torch.int32),
            paged_kv_last_page_len=paged_kv_last_page_len.contiguous().to(torch.int32),
            page_size=page_size,
            num_kv_heads=num_kv_heads,
            k_centroids=k_centroids.contiguous().float(),
            v_centroids=v_centroids.contiguous().float(),
            k_packed_off=k_packed_off,
            k_norm_off=k_norm_off,
            v_packed_off=v_packed_off,
            v_norm_off=v_norm_off,
            k_packed_dim=k_packed_dim,
            v_packed_dim=v_packed_dim,
            norm_stride=norm_stride,
            k_bw=k_bw,
            v_bw=v_bw,
            vq_mode=bool(vq_mode_k or vq_mode_v),
            vq_mode_k=bool(vq_mode_k),
            vq_mode_v=bool(vq_mode_v),
            **({} if ring is None else ring.loader_fields()),
        )


#: Element types a raw (uncompressed) paged K/V slab may hold.
BYPASS_ELEM_DTYPES = (torch.bfloat16, torch.float16)


@dataclass(frozen=True)
class BypassDecodeLoader(DecodeLoader):
    "Loader for raw 16-bit paged KV decoding."

    k_off: int = 0
    v_off: int = 0
    elem_dtype: torch.dtype = torch.bfloat16
    q_scale: float = 1.0

    def __post_init__(self) -> None:
        if self.elem_dtype not in BYPASS_ELEM_DTYPES:
            raise ValueError(
                f"BypassDecodeLoader.elem_dtype must be one of "
                f"{BYPASS_ELEM_DTYPES}, got {self.elem_dtype}"
            )

    @classmethod
    def from_raw_kv(
        cls,
        *,
        kv_cache: torch.Tensor,
        paged_kv_indptr: torch.Tensor,
        paged_kv_indices: torch.Tensor,
        paged_kv_last_page_len: torch.Tensor,
        page_size: int,
        num_kv_heads: int,
        k_off: int,
        v_off: int,
        elem_dtype: torch.dtype = torch.bfloat16,
        q_scale: float = 1.0,
    ) -> BypassDecodeLoader:
        "Construct a BypassDecodeLoader over a raw paged cache."
        return cls(
            loader_name="bypass",
            cache_axes=(),
            kv_cache=kv_cache,
            paged_kv_indptr=paged_kv_indptr.contiguous().to(torch.int32),
            paged_kv_indices=paged_kv_indices.contiguous().to(torch.int32),
            paged_kv_last_page_len=paged_kv_last_page_len.contiguous().to(torch.int32),
            page_size=page_size,
            num_kv_heads=num_kv_heads,
            k_off=k_off,
            v_off=v_off,
            elem_dtype=elem_dtype,
            q_scale=float(q_scale),
        )


__all__ = [
    "BYPASS_ELEM_DTYPES",
    "PrefillLoader",
    "TkvLoader",
    "HybridLoader",
    "BypassLoader",
    "DecodeLoader",
    "TkvDecodeLoader",
    "BypassDecodeLoader",
    "_fn_identity",
]
