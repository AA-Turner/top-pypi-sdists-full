# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Fused CUDA kernels for compressing and storing K/V cache entries."

from __future__ import annotations

import os
import weakref
from typing import NamedTuple

import torch

from tkv.core import (
    check_vq2_bit_width,
    codec_table_identity,
    codec_table_revision,
    hadamard_blocks,
    lane_dim,
    packed_dim,
    padded_dim,
    vq2_num_centroids,
)
from tkv.kernels._jit_common import compile_kernel, ensure_cuda_home
from tkv.kernels.persistent_pool import persistent_pool

ensure_cuda_home()

_module_cache = {}

#: The store and every paged attention read address a layer's cache with its own
#: page stride, so a layer may be one block of each page of a page-major pool
#: (an engine's single region behind its page tables) rather than a tensor of
#: its own.
PAGE_STRIDED_CACHE = True

#: Largest row count the K/V pre-transform runs through the rotation kernel.
#: The kernel re-reads each head's matrix once per tile of rows, which
#: wins at decode sizes and loses to a GEMM at prefill sizes.
OSCAR_ROTATE_MAX_ROWS = 256

#: Largest row count whose K and V the compress gives a warp each: a decode
#: step's handful of rows is then twice the warps with half the serial chain
#: (codebook staging, norm, WHT, search) each. Every output is unchanged.
#: (4090, compress µs/layer at 1..64 rows: 5.6-6.3 -> 3.5-4.2.)
COMPRESS_SPLIT_SIDES_MAX_ROWS = 256


# ──────────────────────────────────────────────────────────────────────
# Single source of truth for where the fused compress-store kernel writes
# each section. These byte offsets MUST match the attention impl's slot
# layout and the runtime layout helpers, or the decode/prefill kernels
# read the wrong bytes (silent cache corruption); a regression test
# enforces it.
# ──────────────────────────────────────────────────────────────────────

# K/V per-vector norms are bf16 (2 bytes); must equal the shared
# NORM_BYTES constant, or the packed row size disagrees with the layout.
_NORM_BYTES = 2

# L2 cache / DRAM sector width. The decode kernel's codec read
# (TkvDecodeLoader::fetch_kv_raw / tq_load_tq_to_smem_vec in
# _turbo_attn_decode_core.cuh) issues one aligned typed load per lane covering a
# contiguous run of packed bytes for the WHOLE kv_head_idx=0..H-1 packed
# region in one shot. A section that starts mid-sector makes each of those
# loads straddle one extra 32B sector and pull in bytes no lane in the warp
# uses; ``fused_cs_layout`` breaks ties between equal-size rows on the number
# of sectors a token's read touches (``_sectors_touched``).
_SECTOR_BYTES = 32


#: Version of the slot layout below. A layout that moves any byte bumps it;
#: the compress-store build name carries it, and the autotune fingerprint keys
#: on what the layout answers (tkv.runtime._layout_domain).
SLOT_LAYOUT_VERSION = 4

#: The page size the page-tail store's build lays its layout out at. A
#: shape's page-tail placement is the same at every multiple of 16 (only the
#: tail's start, ``page_size`` code rows in, moves), so the build emits norm
#: offsets from the tail's start and takes the page size at launch.
PAGE_TAIL_PROBE = 16

# Slot row and V-code alignment. Every reader copies code rows in 16-byte
# chunks (cp.async 16 / LDG.128; the tensor-core bodies' mma_cache_layout_ok),
# so 16 is what correctness needs. Rounding the row up to a 32-byte sector
# instead read that padding from DRAM on every token: the decode walks a
# page's slots contiguously, so a row that ends mid-sector shares the sector
# with the next row's K codes rather than dragging in dead bytes. At D=128,
# H_kv=2, K4V4 that is 272 B per token against 288 B at version 2.
_ROW_ALIGN = 16


def _align_up(x: int, align: int) -> int:
    return ((x + align - 1) // align) * align


def _sectors_touched(spans) -> int:
    """32-byte sectors a read of every ``(offset, length)`` span touches."""
    sectors = set()
    for off, n in spans:
        sectors.update(range(off // _SECTOR_BYTES, (off + n - 1) // _SECTOR_BYTES + 1))
    return len(sectors)


def fused_cs_layout(
    num_kv_heads: int,
    k_packed_dim: int,
    v_packed_dim: int,
    norm_bytes: int = _NORM_BYTES,
    *,
    page_size: int | None,
) -> dict:
    "Compute byte offsets and total size for a K/V cache slot."
    kb = num_kv_heads * k_packed_dim
    vb = num_kv_heads * v_packed_dim
    kn = num_kv_heads * norm_bytes
    vn = num_kv_heads * norm_bytes
    candidates = []
    # Both norm sections after the V codes.
    vpo = _align_up(kb, _ROW_ALIGN)
    kno = _align_up(vpo + vb, 4)
    vno = _align_up(kno + kn, 4)
    candidates.append((vpo, kno, vno, vno + vn))
    # K norms before the V codes, V norms after them.
    kno = _align_up(kb, 4)
    vpo = _align_up(kno + kn, _ROW_ALIGN)
    vno = _align_up(vpo + vb, 4)
    candidates.append((vpo, kno, vno, vno + vn))
    # Both norm sections before the V codes.
    kno = _align_up(kb, 4)
    vno = _align_up(kno + kn, 4)
    vpo = _align_up(vno + vn, _ROW_ALIGN)
    candidates.append((vpo, kno, vno, vpo + vb))

    def cost(c):
        vpo, kno, vno, end = c
        spans = ((0, kb), (vpo, vb), (kno, kn), (vno, vn))
        return (_align_up(end, _ROW_ALIGN), _sectors_touched(spans))

    v_packed_off, k_norm_off, v_norm_off, end = min(candidates, key=cost)
    row_total = _align_up(end, _ROW_ALIGN)
    if page_size is not None and page_size % 16 == 0:
        vpo = _align_up(kb, _ROW_ALIGN)
        code_stride = _align_up(vpo + vb, _ROW_ALIGN)
        # Each side's norms on a 4-byte word (a head pair's word).
        norm_stride = _align_up(kn, 4) + _align_up(vn, 4)
        if code_stride + norm_stride < row_total:
            tail = page_size * code_stride
            return {
                "layout_version": SLOT_LAYOUT_VERSION,
                "k_meta_bytes": norm_bytes,
                "v_meta_bytes": norm_bytes,
                "k_packed_off": 0,
                "v_packed_off": vpo,
                "k_norm_off": tail,
                "v_norm_off": tail + _align_up(kn, 4),
                "k_packed_bytes": kb,
                "v_packed_bytes": vb,
                "k_norm_bytes": kn,
                "v_norm_bytes": vn,
                "norm_stride": norm_stride,
                "page_size": page_size,
                "total_bytes": code_stride + norm_stride,
            }
    return {
        "layout_version": SLOT_LAYOUT_VERSION,
        "k_meta_bytes": norm_bytes,
        "v_meta_bytes": norm_bytes,
        "k_packed_off": 0,
        "v_packed_off": v_packed_off,
        "k_norm_off": k_norm_off,
        "v_norm_off": v_norm_off,
        "k_packed_bytes": kb,
        "v_packed_bytes": vb,
        "k_norm_bytes": kn,
        "v_norm_bytes": vn,
        "norm_stride": 0,
        "page_size": None,
        "total_bytes": row_total,
    }


def page_tail_layout(kv_cache, num_kv_heads: int, k_packed_dim: int, v_packed_dim: int):
    "Return the cache's page-tail layout, or None if absent."
    if kv_cache.dim() == 3 and kv_cache.element_size() == 1:
        page_size, width = int(kv_cache.shape[1]), int(kv_cache.shape[2])
        if page_size % 16 == 0 and int(kv_cache.stride(1)) == width:
            lay = fused_cs_layout(num_kv_heads, k_packed_dim, v_packed_dim, page_size=page_size)
            if lay["norm_stride"] and lay["total_bytes"] == width:
                return lay
    return None


def _layout_of_cache_uncached(
    kv_cache, num_kv_heads: int, k_packed_dim: int, v_packed_dim: int
) -> dict:
    "Determine the cache slot layout, preferring page-tail layout."
    lay = page_tail_layout(kv_cache, num_kv_heads, k_packed_dim, v_packed_dim)
    if lay is not None:
        return lay
    lay = fused_cs_layout(num_kv_heads, k_packed_dim, v_packed_dim, page_size=1)
    if (
        kv_cache.dim() == 3
        and int(kv_cache.stride(1)) * kv_cache.element_size() < lay["total_bytes"]
    ):
        raise ValueError(
            f"cache slot stride {kv_cache.stride(1)} B holds neither the row slot "
            f"({lay['total_bytes']} B) nor this page size's page-tail slot"
        )
    return lay


def has_page_tail(head_dim: int, k_bw: int, v_bw: int, num_kv_heads: int) -> bool:
    "Return whether this shape supports page-tail slots."

    lay = fused_cs_layout(
        num_kv_heads,
        packed_dim(k_bw, head_dim),
        packed_dim(v_bw, head_dim),
        page_size=PAGE_TAIL_PROBE,
    )
    return bool(lay["norm_stride"])


#: :func:`layout_of_cache` answers, keyed on everything it reads off the cache:
#: its sizes, strides and element size (never its data or address), plus the
#: section widths. A served process asks it on every attention call of every
#: layer with the same few caches, and deriving it walks three candidate slot
#: layouts. A refused layout raises and is never stored.
_LAYOUT_OF_CACHE: dict[tuple, dict] = {}


def layout_of_cache(kv_cache, num_kv_heads: int, k_packed_dim: int, v_packed_dim: int) -> dict:
    "Return a copy of the cache's page-tail or row layout."
    key = (
        tuple(kv_cache.shape),
        tuple(kv_cache.stride()),
        kv_cache.element_size(),
        int(num_kv_heads),
        int(k_packed_dim),
        int(v_packed_dim),
    )
    lay = _LAYOUT_OF_CACHE.get(key)
    if lay is None:
        lay = _LAYOUT_OF_CACHE[key] = _layout_of_cache_uncached(
            kv_cache, num_kv_heads, k_packed_dim, v_packed_dim
        )
    return dict(lay)


def cache_page_tail(kv_cache, num_kv_heads: int, head_dim: int, k_bw: int, v_bw: int):
    "Return the cache's page-tail page size, or None for row slots."

    lay = layout_of_cache(
        kv_cache, num_kv_heads, packed_dim(k_bw, head_dim), packed_dim(v_bw, head_dim)
    )
    return lay["page_size"]


def slot_section(kv_cache, off: int, nbytes: int, norm_stride: int, norm: bool):
    "Return a view of one section of cache slots."
    if not norm_stride:
        return kv_cache[:, :, off : off + nbytes]
    stride = norm_stride if norm else kv_cache.stride(1) - norm_stride
    return kv_cache.as_strided(
        (kv_cache.shape[0], kv_cache.shape[1], nbytes),
        (kv_cache.stride(0), stride, 1),
        kv_cache.storage_offset() + off,
    )


def slot_norm_stride(kv_cache, num_kv_heads: int, k_norm_off: int, v_norm_off: int) -> int:
    "Return the norm-tail stride, or zero for row slots."
    width = int(kv_cache.shape[-1]) * kv_cache.element_size()
    if int(k_norm_off) < width:
        return 0
    stride = int(v_norm_off) - int(k_norm_off) + _align_up(int(num_kv_heads) * _NORM_BYTES, 4)
    if int(kv_cache.stride(1)) * kv_cache.element_size() != width:
        raise ValueError("a page-tail slot layout needs the layer's own cache tensor")
    return stride


def _check_wht_blocks(d_store: int, d_pad: int) -> None:
    "Validate that Hadamard blocks contain whole kernel lanes."
    ept = d_pad // 32
    blocks = hadamard_blocks(d_store)
    if d_store % ept or min(blocks) < ept:
        raise ValueError(f"head dim {d_store}: every Hadamard block must hold whole lanes of {ept}")


#: What a padded build's OSCAR entry points raise; the launch pipeline
#: (_cuda_compress_store_host.h, ``oscar_pad_refusal``) carries the same text.
_OSCAR_PAD_REFUSAL = (
    "the OSCAR rotation kernels are instantiated for a power-of-two head_dim only; "
    "this build serves a padded head dim"
)

_KERNELS_DIR = os.path.dirname(os.path.abspath(__file__))
_CU_PATH = os.path.join(_KERNELS_DIR, "_cuda_compress_store.cu")

#: The in-process build's binding stub (load_inline's main.cpp); the
#: device-only module's entries are bound by its launch pipeline
#: (tkv/kernels/_devmod.py, ``compress_store_variant``) with these signatures.
_CPP_HEADER = r"""#include <torch/extension.h>
void oscar_rotate_compress(
    torch::Tensor key, torch::Tensor value, torch::Tensor k_out, torch::Tensor v_out,
    torch::Tensor k_mats, torch::Tensor v_mats,
    c10::optional<torch::Tensor> q, c10::optional<torch::Tensor> q_mats,
    c10::optional<torch::Tensor> q_out,
    torch::Tensor kv_cache, torch::Tensor slot_mapping,
    torch::Tensor k_boundaries, torch::Tensor v_boundaries,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor k_scale_inv, torch::Tensor v_scale_inv,
    int64_t slot_stride,
    c10::optional<torch::Tensor> vq_k_centroids,
    c10::optional<torch::Tensor> vq_v_centroids,
    c10::optional<torch::Tensor> ring_q,
    c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_dst,
    torch::Tensor counters,
    c10::optional<torch::Tensor> pre_k_raw, c10::optional<torch::Tensor> pre_v_raw,
    c10::optional<torch::Tensor> pre_q_raw, c10::optional<torch::Tensor> pre_q_out,
    c10::optional<torch::Tensor> pre_q_norm_w, c10::optional<torch::Tensor> pre_k_norm_w,
    int64_t pre_norm_mode, double pre_eps,
    c10::optional<torch::Tensor> pre_positions,
    c10::optional<torch::Tensor> pre_cos, c10::optional<torch::Tensor> pre_sin,
    int64_t pre_rot_dim,
    c10::optional<torch::Tensor> pre_q_rot_scale);
void oscar_prefill_compress(
    torch::Tensor key, torch::Tensor value,
    c10::optional<torch::Tensor> k_mats, c10::optional<torch::Tensor> v_mats,
    torch::Tensor kv_cache, torch::Tensor slot_mapping,
    torch::Tensor k_boundaries, torch::Tensor v_boundaries,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor k_scale_inv, torch::Tensor v_scale_inv,
    int64_t slot_stride,
    c10::optional<torch::Tensor> k_rot_out,
    c10::optional<torch::Tensor> v_rot_out,
    c10::optional<torch::Tensor> vq_k_centroids,
    c10::optional<torch::Tensor> vq_v_centroids,
    c10::optional<torch::Tensor> ring_q,
    c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_dst,
    c10::optional<torch::Tensor> pre_k_raw, c10::optional<torch::Tensor> pre_v_raw,
    c10::optional<torch::Tensor> pre_q_raw, c10::optional<torch::Tensor> pre_q_out,
    c10::optional<torch::Tensor> pre_q_norm_w, c10::optional<torch::Tensor> pre_k_norm_w,
    int64_t pre_norm_mode, double pre_eps,
    c10::optional<torch::Tensor> pre_positions,
    c10::optional<torch::Tensor> pre_cos, c10::optional<torch::Tensor> pre_sin,
    int64_t pre_rot_dim,
    c10::optional<torch::Tensor> pre_q_rot_scale);
void oscar_pretransform_kv(
    torch::Tensor key, torch::Tensor value, torch::Tensor k_out, torch::Tensor v_out,
    c10::optional<torch::Tensor> k_mats, c10::optional<torch::Tensor> v_mats,
    c10::optional<torch::Tensor> q, c10::optional<torch::Tensor> q_mats,
    c10::optional<torch::Tensor> q_out);
void fused_compress_store(
    torch::Tensor key, torch::Tensor value, torch::Tensor kv_cache,
    torch::Tensor slot_mapping,
    torch::Tensor k_boundaries, torch::Tensor v_boundaries,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor k_scale_inv, torch::Tensor v_scale_inv,
    int64_t slot_stride,
    c10::optional<torch::Tensor> k_rot_out,
    c10::optional<torch::Tensor> v_rot_out,
    c10::optional<torch::Tensor> vq_k_centroids,
    c10::optional<torch::Tensor> vq_v_centroids,
    c10::optional<torch::Tensor> ring_q,
    c10::optional<torch::Tensor> ring_s,
    c10::optional<torch::Tensor> ring_dst,
    c10::optional<torch::Tensor> pre_k_raw, c10::optional<torch::Tensor> pre_v_raw,
    c10::optional<torch::Tensor> pre_q_raw, c10::optional<torch::Tensor> pre_q_out,
    c10::optional<torch::Tensor> pre_q_norm_w, c10::optional<torch::Tensor> pre_k_norm_w,
    int64_t pre_norm_mode, double pre_eps,
    c10::optional<torch::Tensor> pre_positions,
    c10::optional<torch::Tensor> pre_cos, c10::optional<torch::Tensor> pre_sin,
    int64_t pre_rot_dim,
    c10::optional<torch::Tensor> pre_q_rot_scale,
    bool split_sides);
"""

_EXPORTED = [
    "fused_compress_store",
    "oscar_pretransform_kv",
    "oscar_rotate_compress",
    "oscar_prefill_compress",
]


def _cs_defines(
    *,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    num_kv_heads: int,
    k_norm_correction: bool,
    warps_per_block: int,
    vq_mode_k: bool,
    vq_mode_v: bool,
    page_tail: bool,
) -> dict:
    """The ``TKV_CS_*`` defines of one variant of _cuda_compress_store.cu: its
    shape, its slot layout (``fused_cs_layout``, the single source of truth
    the kernel writes at) and the vq2 grid LUT geometry the table builder uses.
    Insertion-ordered, so the flags and the module's key are stable."""
    # The warp's lane tiling (D_PAD: 32 lanes x EPT) and the stored width
    # (D_STORE), which differ for an exact head (tkv.core.EXACT_HEAD_DIMS).
    pd = lane_dim(head_dim)
    d_store = padded_dim(head_dim)
    _check_wht_blocks(d_store, pd)
    k_pkd = packed_dim(k_bit_width, head_dim)
    v_pkd = packed_dim(v_bit_width, head_dim)
    # Page-tail slots: whether a shape has them does not depend on the page
    # size (any multiple of 16 lays them out the same per token); the norm
    # offsets are emitted from the tail's start (the page base plus the
    # page's code rows), which the kernel finds from the launch's page size.
    layout = fused_cs_layout(
        num_kv_heads, k_pkd, v_pkd, page_size=PAGE_TAIL_PROBE if page_tail else None
    )
    if page_tail and not layout["norm_stride"]:
        raise ValueError("this shape has no page-tail layout")
    norm_stride = layout["norm_stride"]
    k_norm_off = layout["k_norm_off"]
    v_norm_off = layout["v_norm_off"]
    total_bytes = layout["total_bytes"]
    if norm_stride:
        tail = PAGE_TAIL_PROBE * (total_bytes - norm_stride)
        k_norm_off -= tail
        v_norm_off -= tail
    return {
        "TKV_CS_HEAD_DIM": head_dim,
        "TKV_CS_D_PAD": pd,
        "TKV_CS_D_STORE": d_store,
        "TKV_CS_LOG_D": pd.bit_length() - 1,
        "TKV_CS_K_BIT_WIDTH": k_bit_width,
        "TKV_CS_V_BIT_WIDTH": v_bit_width,
        "TKV_CS_K_PACKED_DIM": k_pkd,
        "TKV_CS_V_PACKED_DIM": v_pkd,
        "TKV_CS_K_NUM_BOUNDARIES": (1 << k_bit_width) - 1,
        "TKV_CS_V_NUM_BOUNDARIES": (1 << v_bit_width) - 1,
        "TKV_CS_K_EPB": 8 // k_bit_width if 8 % k_bit_width == 0 else 1,
        "TKV_CS_V_EPB": 8 // v_bit_width if 8 % v_bit_width == 0 else 1,
        "TKV_CS_VQ2_LUT_G": _VQ2_LUT_G,
        "TKV_CS_VQ2_LUT_SIGMAS": f"{float(_VQ2_LUT_SIGMAS)!r}f",
        "TKV_CS_VQ2_LUT_EXACT_SCAN": f"0x{_VQ2_LUT_EXACT_SCAN:08X}u",
        "TKV_CS_NUM_KV_HEADS": num_kv_heads,
        "TKV_CS_V_PACKED_OFF": layout["v_packed_off"],
        "TKV_CS_K_NORM_OFF": k_norm_off,
        "TKV_CS_V_NORM_OFF": v_norm_off,
        "TKV_CS_TOTAL_BYTES": total_bytes,
        "TKV_CS_PAGE_TAIL": int(bool(norm_stride)),
        "TKV_CS_NORM_STRIDE": norm_stride,
        "TKV_CS_INV_SQRT_D": f"{1.0 / (pd**0.5)}f",
        "TKV_CS_EPT": pd // 32,
        "TKV_CS_K_NORM_CORRECT": int(k_norm_correction),
        "TKV_CS_WARPS_PER_BLOCK": warps_per_block,
        "TKV_CS_K_NUM_CENTROIDS": 1 << k_bit_width,
        "TKV_CS_V_NUM_CENTROIDS": 1 << v_bit_width,
        "TKV_CS_VQ_MODE_K": int(vq_mode_k),
        "TKV_CS_VQ_MODE_V": int(vq_mode_v),
        "TKV_CS_VQ_NCENT_K": 4**k_bit_width,
        "TKV_CS_VQ_NCENT_V": 4**v_bit_width,
    }


def _bind(path: str):
    """A compress-store fatbin bound to its launch pipeline (tkv/kernels/_devmod.py)."""
    from tkv.kernels import _devmod

    return _devmod.compress_store_variant(path)


def _get_module(
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    num_kv_heads: int,
    k_norm_correction: bool = False,
    warps_per_block: int = 1,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    page_tail: int | bool | None = None,
    *,
    in_process: bool = False,
    device_only: bool = False,
):
    "Build or retrieve a fused compress-store kernel variant."
    page_tail = bool(page_tail)
    key = (
        head_dim,
        k_bit_width,
        v_bit_width,
        num_kv_heads,
        bool(k_norm_correction),
        int(warps_per_block),
        bool(vq_mode_k),
        bool(vq_mode_v),
        page_tail,
        "in_process" if in_process else ("device_only" if device_only else ""),
    )
    got = _module_cache.get(key)
    if got is not None:
        return got

    if warps_per_block not in (1, 2, 4):
        raise ValueError(f"warps_per_block must be 1, 2, or 4 (got {warps_per_block})")

    # A VQ side's codebook has 4**bw entries and its pair index occupies a
    # 2*bw-bit field of that side's canonical bitstream (see
    # tkv.core.VQ2_SERVABLE_BIT_WIDTHS). Each side is guarded independently, so
    # asymmetric configs — K=vq2/V=lloyd, or K=vq2@4/V=vq2@6 — pass on their
    # own widths.
    check_vq2_bit_width(vq_mode_k, k_bit_width, "k")
    check_vq2_bit_width(vq_mode_v, v_bit_width, "v")

    # cache_name carries a version tag for what no key can see: the vq2 BW=3/4
    # arm is compiled against the grid LUT's geometry and its exact-scan
    # marker, so an artifact built against a different table reads the wrong
    # cell for every pair — a plausible-looking cache rather than a crash.
    # warps_per_block>1 gets its own w<N> suffix so the w=1 name stays stable.
    nc_tag = "_nck" if k_norm_correction else ""
    w_tag = f"w{warps_per_block}" if warps_per_block > 1 else ""
    # Per-side VQ tag: distinct module per (vq_mode_k, vq_mode_v) combo so an
    # asymmetric K=vq/V=scalar variant never aliases the all-VQ or scalar one.
    vq_tag = ("_vqk1" if vq_mode_k else "") + ("_vqv1" if vq_mode_v else "")
    cache_name = (
        f"tkv_fused_cs_d{head_dim}_k{k_bit_width}_v{v_bit_width}_h{num_kv_heads}"
        f"_v11_sl{SLOT_LAYOUT_VERSION}{w_tag}{nc_tag}{vq_tag}" + ("_pt" if page_tail else "")
    )
    defines = _cs_defines(
        head_dim=head_dim,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        num_kv_heads=num_kv_heads,
        k_norm_correction=bool(k_norm_correction),
        warps_per_block=int(warps_per_block),
        vq_mode_k=bool(vq_mode_k),
        vq_mode_v=bool(vq_mode_v),
        page_tail=page_tail,
    )
    builder, device = compile_kernel, {}
    if device_only:
        from tkv.kernels._devmod import compile_device_kernel as builder
    elif not in_process:
        device = {"device_variant": _bind}
    module = builder(
        **device,
        cu_path=_CU_PATH,
        cpp_header=_CPP_HEADER,
        exported_functions=list(_EXPORTED),
        cache_name=cache_name,
        defines=defines,
        cache_dict={},
        key=key,
        kernel_label="fused compress-store kernel",
        params_repr=(
            f"head_dim={head_dim} k_bw={k_bit_width} v_bw={v_bit_width} num_kv_heads={num_kv_heads}"
        ),
    )
    if isinstance(module, str) or hasattr(module, "fused_compress_store"):
        # A planned build (a bake plan, another shard's module) is an empty
        # stand-in: not cached, so a later real build is not shadowed.
        _module_cache[key] = module
    return module


# ──────────────────────────────────────────────────────────────────────
# vq2 grid-bucketed search table.
#
# The rotated vector the quantizer sees is unit-norm over D_PAD channels,
# so every adjacent-channel pair is a 2-D point with sigma = 1/sqrt(D_PAD).
# On a uniform G x G grid over +-4.5 sigma, an interval bound decides per
# cell which codewords can win anywhere in it: a codeword is a candidate
# only if its MINIMUM squared distance to the cell box does not exceed the
# smallest per-codeword MAXIMUM over that box.  Where that set fits the
# kernel's compiled 4-wide probe, the 256-way scan collapses to one 32-bit
# table read plus four distances.
#
# The bound is conservative, not tight, so a cell's candidate set is not a
# property of the codebook alone — it also shrinks with the cell.  Two shapes
# overflow four at any grid we can afford: a DENSE codebook, whose codewords
# sit within a couple of cell widths of each other in the core, and the
# outermost ring of the grid, which lies far outside a compact codebook's hull
# where many boundary codewords are near-equidistant.  Neither converges
# cheaply — the grid area, and so the table, grows as G^2 while the candidate
# sets shrink only linearly in the cell width.
#
# So the table does not require the bound to close.  A cell it cannot prove
# carries _VQ2_LUT_EXACT_SCAN, and the kernel runs for it the same full
# 256-way scan it already runs for out-of-grid points.  The picked codeword is
# then the exact nearest one for EVERY input under the same ascending-index
# tie-break, at every cell, with no assumption about codebook shape — the
# table is an accelerator, never an approximation.
#
# G is chosen against calibrated codebooks rather than for the bound: the
# smallest power-of-two grid at which every calibrated BW=4 codebook in
# tests/kernels/fixtures/vq2_bw4_codebooks.fixture.json stays under
# _VQ2_LUT_FALLBACK_BUDGET, while the table stays a
# G*G table of one 32-bit cell each.  ``_vq2_grid_lut`` computes each
# codebook's deferred mass and refuses one over budget;
# ``test_shipped_codebooks_sit_well_under_the_fallback_budget`` in
# tests/kernels/test_vq2_grid_lut_exact.py reports the margin the shipped set
# holds, and is what a smaller G has to be re-run against.
# ──────────────────────────────────────────────────────────────────────
_VQ2_LUT_G = 256
_VQ2_LUT_SIGMAS = 4.5
#: Bit widths whose vq2 online encode uses the 2D grid LUT (64 and 256 codewords).
#: BW=2 (16 codewords) is already fast with the streaming scan.
_VQ2_LUT_BIT_WIDTHS = (3, 4)
_VQ2_LUT_NCENTS = tuple(vq2_num_centroids(bw) for bw in _VQ2_LUT_BIT_WIDTHS)
#: Cell marker meaning "the bound did not close here — scan the whole codebook".
#: Unreachable as a real entry: the four slots hold STRICTLY ascending distinct
#: codeword indices, so all-ones cannot be produced by a proven cell.
_VQ2_LUT_EXACT_SCAN = 0xFFFFFFFF
#: Largest share of the pair distribution that may take the full-scan path
#: before the table stops being an accelerator.  The probe is warp-wide, so a
#: per-pair fallback probability p puts 1-(1-p)^32 of the unrolled iterations
#: at full-scan price — the share of iterations that pay the scan grows far
#: faster than p, and past this line the table is buying less than it costs to
#: consult.  ``_vq2_grid_lut`` refuses a codebook over the budget, and
#: ``test_shipped_codebooks_sit_well_under_the_fallback_budget`` in
#: tests/kernels/test_vq2_grid_lut_exact.py reports how far under it the
#: shipped set sits.
_VQ2_LUT_FALLBACK_BUDGET = 0.01
#: ``codec_table_identity(cent)`` -> ``(weakref(cent), revision, table, content)``,
#: where ``content`` keys the shared device table in :data:`_vq2_shared` (None
#: for a private table a refresh rebuilt in place).
#: Keyed on the buffer and GUARDED on its revision, never keyed on the address
#: alone: a same-config calibration reload refreshes the codebook with a
#: pointer-stable in-place ``copy_``, so an address-keyed entry hits and hands
#: the compress kernel a table whose codebook half holds the previous
#: codewords and whose LUT half is the shortlist those codewords needed. Every
#: page compressed after such a refresh would then be encoded against a
#: codebook no decoder uses. One entry per buffer, replaced on a revision move,
#: so a server that reloads calibration repeatedly does not accumulate tables.
#:
#: The reference to the codebook is WEAK, with a finaliser that evicts the
#: entry. It cannot simply be dropped: the key carries the buffer's address,
#: so an entry outliving its codebook could be taken by a later codebook that
#: lands there. Evicting AT the codebook's death closes that without pinning
#: anything — a strong reference kept every dropped variant's codebook and its
#: table alive for the life of the process, in a pool the host is trying to
#: tear down.
_vq2_lut_cache: dict = {}


def _vq2_grid_lut_cached(cent: torch.Tensor, head_dim: int, side: str) -> torch.Tensor:
    "Return the cached grid LUT for a codebook, building it if needed."
    what = f"vq_{side}_centroids"
    ident = codec_table_identity(cent)
    revision = codec_table_revision(cent, what)
    hit = _vq2_lut_cache.get(ident)
    # ``hit[0]()`` is the entry's own codebook while it lives. A dead one means
    # the finaliser has not run yet, and the address it was keyed on is no
    # longer proof of anything, so the entry is not served.
    if hit is not None and hit[0]() is not None and hit[1] == revision:
        return hit[2]
    content = _vq2_content_key(cent, head_dim)
    if hit is not None:
        _vq2_lut_cache.pop(ident, None)
        sole = _vq2_release(hit[3]) and hit[0]() is not None
        if sole:
            # This buffer was the table's only user: rebuild IN it, so a
            # captured launch that holds it by address reads the new shortlist.
            fresh = _vq2_grid_lut(cent, head_dim)
            if hit[2].shape == fresh.shape and hit[2].device == fresh.device:
                hit[2].copy_(fresh)
                fresh = hit[2]
            owned = content not in _vq2_shared
            if owned:
                _vq2_shared[content] = [fresh, 1]
            _vq2_register(ident, cent, revision, fresh, content if owned else None)
            return fresh
    # Identical codebooks share ONE device table. A served vq2 store gives most
    # layers the reference layer's codebook, so a per-buffer table held the
    # same 256 KB once per (layer, side). Sharing is copy-on-write: a refresh
    # of a shared codebook takes a table of its own (above, ``sole`` is False)
    # instead of rewriting one other layers read.
    entry = _vq2_shared.get(content)
    if entry is not None:
        entry[1] += 1
        table = entry[0]
    else:
        table = _vq2_grid_lut(cent, head_dim)
        _vq2_shared[content] = [table, 1]
    _vq2_register(ident, cent, revision, table, content)
    return table


#: ``content key`` -> ``[table, users]``: one device table per distinct
#: (codewords, head_dim, device), shared by every codebook buffer holding them.
_vq2_shared: dict = {}


def _vq2_content_key(cent: torch.Tensor, head_dim: int) -> tuple:
    """What a grid LUT is a function of: the codewords' bytes, the head dim
    and the device it lives on."""
    import hashlib

    host = cent.detach().to("cpu", torch.float32).contiguous().reshape(-1)
    digest = hashlib.sha256(host.numpy().tobytes()).digest()
    return (digest, int(head_dim), int(host.numel()), str(cent.device))


def _vq2_release(content) -> bool:
    """Drop one user of the shared table at ``content``; True if it had no other."""
    if content is None:
        return True
    entry = _vq2_shared.get(content)
    if entry is None:
        return True
    entry[1] -= 1
    if entry[1] <= 0:
        _vq2_shared.pop(content, None)
        return True
    return False


def _vq2_register(ident, cent, revision, table, content) -> None:
    # A refreshed buffer keeps every finaliser it was ever registered with, so
    # each one acts only on the entry it created: a stale one firing must not
    # pop (or release the share of) the entry that replaced it.
    def _gone(r, k=ident):
        e = _vq2_lut_cache.get(k)
        if e is not None and e[0] is r:
            _vq2_lut_cache.pop(k, None)
            _vq2_release(e[3])

    _vq2_lut_cache[ident] = (weakref.ref(cent, _gone), revision, table, content)


def _vq2_grid_lut(cent: torch.Tensor, head_dim: int) -> torch.Tensor:
    """flat fp32 codebook -> [codebook | (G*G,) fp32-viewed uint32 LUT]."""
    from tkv.kernels._vq2_grid_lut import grid_lut_bytes

    vq = cent.detach().to("cpu", torch.float64).reshape(-1, 2).numpy()
    if vq.shape[0] not in _VQ2_LUT_NCENTS:
        raise ValueError(
            f"vq2 grid LUT: codebook has {vq.shape[0]} codewords, expected one of "
            f"{_VQ2_LUT_NCENTS} — the table's cell slots are 8-bit indices and the "
            "kernel reads the table at a fixed offset past the codebook"
        )
    packed = grid_lut_bytes(
        vq.tobytes(),
        padded_dim(head_dim),
        _VQ2_LUT_G,
        _VQ2_LUT_SIGMAS,
        _VQ2_LUT_FALLBACK_BUDGET,
        _VQ2_LUT_EXACT_SCAN,
    )
    # Cache only immutable HOST bytes here. Device tables are shared per
    # content by ``_vq2_grid_lut_cached``, which also keeps a table's address
    # across an in-place calibration refresh while no other codebook shares it.
    with torch.inference_mode(False):
        lut = torch.frombuffer(bytearray(packed), dtype=torch.float32).to(cent.device)
        with persistent_pool():
            return torch.cat([cent.detach().reshape(-1).float(), lut]).contiguous()


def oscar_pretransform_kv(
    key: torch.Tensor,
    value: torch.Tensor,
    k_mats: torch.Tensor | None,
    v_mats: torch.Tensor | None,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    num_kv_heads: int,
    *,
    k_norm_correction: bool = False,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    q_oscar: tuple[torch.Tensor, torch.Tensor] | None = None,
    page_tail: int | None = None,
) -> tuple[torch.Tensor, ...]:
    "Rotate K and V rows before compression, optionally rotating Q in the same launch."
    mod = _get_module(
        head_dim,
        k_bit_width,
        v_bit_width,
        num_kv_heads,
        page_tail=page_tail,
        k_norm_correction=k_norm_correction,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
    )
    key = key if key.stride(-1) == 1 else key.contiguous()
    value = value if value.stride(-1) == 1 else value.contiguous()
    k_out = torch.empty(key.shape, dtype=key.dtype, device=key.device)
    v_out = torch.empty(value.shape, dtype=value.dtype, device=value.device)
    if q_oscar is None:
        mod.oscar_pretransform_kv(key, value, k_out, v_out, k_mats, v_mats, None, None, None)
    else:
        q, q_mats = q_oscar
        q = q if q.stride(-1) == 1 else q.contiguous()
        q_out = torch.empty(q.shape, dtype=q.dtype, device=q.device)
        mod.oscar_pretransform_kv(key, value, k_out, v_out, k_mats, v_mats, q, q_mats, q_out)
    k_res = k_out if k_mats is not None else key
    v_res = v_out if v_mats is not None else value
    return (k_res, v_res) if q_oscar is None else (k_res, v_res, q_out)


#: Rows up to which the decode's OSCAR K/V pre-transform and compress-store
#: run as ONE launch (oscar_rotate_compress). Its compress runs in the CTA that
#: completes a row tile, a warp per row; past 8 rows a warp compresses several
#: rows in turn while the separate compress-store gives every row its own warp.
#: Side kernels per layer, 4090, cold L2 (µs, two launches -> one):
#: 1 row 7.06 -> 6.37, 2: 7.15 -> 6.50, 4: 7.28 -> 6.67, 8: 7.58 -> 7.21,
#: 12: 8.18 -> 9.03, 16: 8.28 -> 9.30, 64: 11.48 -> 14.75.
ROTATE_COMPRESS_MAX_ROWS = 8

#: Row tiles the one-launch rotate+compress counts arrivals over: rows up to
#: OSCAR_ROTATE_MAX_ROWS in tiles of the narrow body's 8 rows (the wide body's
#: tiles are larger, so fewer).
_RC_MAX_ROW_TILES = (OSCAR_ROTATE_MAX_ROWS + 7) // 8


def oscar_rotate_counters(num_kv_heads: int, device: torch.device) -> torch.Tensor:
    "Allocate a zeroed arrival-count buffer for fused rotation and compression."
    with persistent_pool():
        return torch.zeros(2 * num_kv_heads * _RC_MAX_ROW_TILES, dtype=torch.int32, device=device)


def oscar_rotate_compress(
    key: torch.Tensor,
    value: torch.Tensor,
    k_mats: torch.Tensor,
    v_mats: torch.Tensor,
    kv_cache: torch.Tensor,
    slot_mapping: torch.Tensor,
    k_boundaries: torch.Tensor,
    v_boundaries: torch.Tensor,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    num_kv_heads: int,
    counters: torch.Tensor,
    *,
    q_oscar: tuple[torch.Tensor, torch.Tensor] | None = None,
    k_centroids: torch.Tensor | None = None,
    v_centroids: torch.Tensor | None = None,
    k_norm_correction: bool = False,
    k_scale_inv: torch.Tensor | None = None,
    v_scale_inv: torch.Tensor | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    vq_k_centroids: torch.Tensor | None = None,
    vq_v_centroids: torch.Tensor | None = None,
    ring_q: torch.Tensor | None = None,
    ring_s: torch.Tensor | None = None,
    ring_dst: torch.Tensor | None = None,
    pre: CompressPrologue | None = None,
) -> torch.Tensor | None:
    """Rotate K/V and compress them into the cache in one launch; optionally return rotated Q.

    With ``pre`` the launch also runs the prologue: ``key``/``value`` (and the
    query, which rides exactly when ``pre`` has one) are the rows it writes,
    and the rotation reads them from the raw rows it writes them from."""
    if key.shape[0] > OSCAR_ROTATE_MAX_ROWS:
        raise ValueError(f"rotate+compress takes at most {OSCAR_ROTATE_MAX_ROWS} rows")
    # (It is correct at any row count up to that; the decode takes it only up
    # to ROTATE_COMPRESS_MAX_ROWS, where it is the faster form.)
    if vq_mode_k and k_bit_width in _VQ2_LUT_BIT_WIDTHS:
        vq_k_centroids = _vq2_grid_lut_cached(vq_k_centroids, head_dim, "k")
    if vq_mode_v and v_bit_width in _VQ2_LUT_BIT_WIDTHS:
        vq_v_centroids = _vq2_grid_lut_cached(vq_v_centroids, head_dim, "v")
    mod = _get_module(
        head_dim,
        k_bit_width,
        v_bit_width,
        num_kv_heads,
        page_tail=cache_page_tail(kv_cache, num_kv_heads, head_dim, k_bit_width, v_bit_width),
        k_norm_correction=k_norm_correction,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
    )
    key = key if key.stride(-1) == 1 else key.contiguous()
    value = value if value.stride(-1) == 1 else value.contiguous()
    k_out = torch.empty(key.shape, dtype=key.dtype, device=key.device)
    v_out = torch.empty(value.shape, dtype=value.dtype, device=value.device)
    if k_centroids is None:
        k_centroids = k_boundaries
    if v_centroids is None:
        v_centroids = v_boundaries

    pd = padded_dim(head_dim)
    if k_scale_inv is None:
        k_scale_inv = torch.ones(pd, dtype=torch.float32, device=key.device)
    if v_scale_inv is None:
        v_scale_inv = torch.ones(pd, dtype=torch.float32, device=value.device)
    slot_stride = int(kv_cache.stride(1)) if kv_cache.dim() >= 2 else int(kv_cache.shape[-1])
    q = q_mats = q_out = None
    if q_oscar is not None:
        q, q_mats = q_oscar
        q = q if q.stride(-1) == 1 else q.contiguous()
        q_out = torch.empty(q.shape, dtype=q.dtype, device=q.device)
    mod.oscar_rotate_compress(
        key,
        value,
        k_out,
        v_out,
        k_mats,
        v_mats,
        q,
        q_mats,
        q_out,
        kv_cache,
        slot_mapping.contiguous().to(torch.int64),
        k_boundaries,
        v_boundaries,
        k_centroids,
        v_centroids,
        k_scale_inv,
        v_scale_inv,
        slot_stride,
        vq_k_centroids,
        vq_v_centroids,
        ring_q,
        ring_s,
        ring_dst,
        counters,
        *_pre_fields(pre),
    )
    return q_out


class CompressPrologue(NamedTuple):
    "Inputs and options for per-head preprocessing before compression."

    k_raw: torch.Tensor
    v_raw: torch.Tensor
    q_raw: torch.Tensor | None
    q_out: torch.Tensor | None
    q_norm_w: torch.Tensor | None
    k_norm_w: torch.Tensor | None
    norm_mode: int
    eps: float
    positions: torch.Tensor | None
    cos: torch.Tensor | None
    sin: torch.Tensor | None
    rot_dim: int
    #: ``(D,)`` fp32 ``c``: Q leaves in the codec basis with ``c`` folded in,
    #: ``WHT(q * c) / sqrt(block)``; None leaves Q in the model basis.
    q_rot_scale: torch.Tensor | None = None


def _pre_fields(pre: CompressPrologue | None) -> tuple:
    "The prologue's entry arguments, in the order every entry takes them."
    if pre is None:
        return (None,) * 6 + (0, 0.0, None, None, None, 0, None)
    return (
        pre.k_raw,
        pre.v_raw,
        pre.q_raw,
        pre.q_out,
        pre.q_norm_w,
        pre.k_norm_w,
        int(pre.norm_mode),
        float(pre.eps),
        pre.positions,
        pre.cos,
        pre.sin,
        int(pre.rot_dim),
        pre.q_rot_scale,
    )


#: Rows per K/V tile and warps per CTA of the prefill rotate+compress
#: (kCsPrcRows, kCsPrcWarps in _cuda_compress_store_meta.h).
OSCAR_PREFILL_TILE_ROWS = 64
_OSCAR_PREFILL_WARPS = 8


def oscar_prefill_pack(mats: torch.Tensor) -> torch.Tensor:
    """Per-head ``(H, D, D)`` bf16 pre-transform matrices in the prefill
    rotate+compress's B-fragment order (see _oscar_prefill_compress.cuh)."""
    h, d, d2 = mats.shape
    if d != d2 or d % 64 or not 64 <= d <= 256 or mats.dtype != torch.bfloat16:
        raise ValueError(f"oscar_prefill_pack: (H, D, D) bf16 with D in 64..256, got {mats.shape}")
    nt = d // 64
    # k = 16 ks + 8 r + 2 t + pair, n = (D/8) w + 8 nt + g, lane = 4 g + t.
    v = mats.reshape(h, d // 16, 2, 4, 2, _OSCAR_PREFILL_WARPS, nt, 8)
    return v.permute(0, 1, 5, 7, 3, 6, 2, 4).contiguous().reshape(h, d, d)


def oscar_prefill_compress(
    key: torch.Tensor,
    value: torch.Tensor,
    k_packed: torch.Tensor | None,
    v_packed: torch.Tensor | None,
    kv_cache: torch.Tensor,
    slot_mapping: torch.Tensor,
    k_boundaries: torch.Tensor,
    v_boundaries: torch.Tensor,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    num_kv_heads: int,
    *,
    k_centroids: torch.Tensor | None = None,
    v_centroids: torch.Tensor | None = None,
    k_norm_correction: bool = False,
    k_scale_inv: torch.Tensor | None = None,
    v_scale_inv: torch.Tensor | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    vq_k_centroids: torch.Tensor | None = None,
    vq_v_centroids: torch.Tensor | None = None,
    k_rot_out: torch.Tensor | None = None,
    v_rot_out: torch.Tensor | None = None,
    ring_q: torch.Tensor | None = None,
    ring_s: torch.Tensor | None = None,
    ring_dst: torch.Tensor | None = None,
    pre: CompressPrologue | None = None,
) -> None:
    """Rotate a prefill chunk's K/V rows (on tensor cores for OSCAR sides, or
    directly via in-register WHT when ``k_packed``/``v_packed`` is ``None``)
    and compress them, in one launch.

    ``k_packed``/``v_packed`` are :func:`oscar_prefill_pack` of the per-head
    pre-transforms (or ``None`` for a Hadamard side). With ``pre`` the launch
    also runs the prologue (``key``/``value`` are the rows it writes,
    ``slot_mapping`` the compressed rows); without it ``key``/``value`` are the
    rows to rotate."""
    if vq_mode_k and k_bit_width in _VQ2_LUT_BIT_WIDTHS:
        vq_k_centroids = _vq2_grid_lut_cached(vq_k_centroids, head_dim, "k")
    if vq_mode_v and v_bit_width in _VQ2_LUT_BIT_WIDTHS:
        vq_v_centroids = _vq2_grid_lut_cached(vq_v_centroids, head_dim, "v")
    mod = _get_module(
        head_dim,
        k_bit_width,
        v_bit_width,
        num_kv_heads,
        page_tail=cache_page_tail(kv_cache, num_kv_heads, head_dim, k_bit_width, v_bit_width),
        k_norm_correction=k_norm_correction,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
    )
    if pre is None:
        key = (
            key
            if key.stride(-1) == 1
            and key.stride(-2) == head_dim
            and key.stride(0) % 8 == 0
            and key.data_ptr() % 16 == 0
            else key.contiguous()
        )
        value = (
            value
            if value.stride(-1) == 1
            and value.stride(-2) == head_dim
            and value.stride(0) % 8 == 0
            and value.data_ptr() % 16 == 0
            else value.contiguous()
        )
    pd = padded_dim(head_dim)
    if k_scale_inv is None:
        k_scale_inv = torch.ones(pd, dtype=torch.float32, device=key.device)
    if v_scale_inv is None:
        v_scale_inv = torch.ones(pd, dtype=torch.float32, device=key.device)
    slot_stride = int(kv_cache.stride(1)) if kv_cache.dim() >= 2 else int(kv_cache.shape[-1])
    mod.oscar_prefill_compress(
        key,
        value,
        k_packed,
        v_packed,
        kv_cache,
        slot_mapping.contiguous().to(torch.int64),
        k_boundaries,
        v_boundaries,
        k_boundaries if k_centroids is None else k_centroids,
        v_boundaries if v_centroids is None else v_centroids,
        k_scale_inv,
        v_scale_inv,
        slot_stride,
        k_rot_out,
        v_rot_out,
        vq_k_centroids,
        vq_v_centroids,
        ring_q,
        ring_s,
        ring_dst,
        *_pre_fields(pre),
    )


def fused_compress_store(
    key: torch.Tensor,  # (N, H, D) bf16
    value: torch.Tensor,  # (N, H, D) bf16
    kv_cache: torch.Tensor,  # (num_blocks, block_size, total_bytes) uint8
    slot_mapping: torch.Tensor,  # (N,) int64
    k_boundaries: torch.Tensor,  # (k_num_boundaries,) float32
    v_boundaries: torch.Tensor,  # (v_num_boundaries,) float32
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    num_kv_heads: int,
    k_centroids: torch.Tensor | None = None,  # (2^k_bw,) f32; required if k_norm_correction
    v_centroids: torch.Tensor | None = None,  # reserved (V NC unused)
    k_norm_correction: bool = False,
    k_scale_inv: torch.Tensor | None = None,  # (D_PAD,) fp32 per-channel 1/s_k
    v_scale_inv: torch.Tensor | None = None,  # (D_PAD,) fp32 per-channel 1/s_v
    warps_per_block: int = 1,  # 1=single-warp pack, 2|4=multi-warp pack
    k_rot_out: torch.Tensor | None = None,  # (N, H, D) bf16 — rotated-K side output
    v_rot_out: torch.Tensor | None = None,  # (N, H, D) bf16 — rotated-V side output
    vq_mode_k: bool = False,  # group-2 VQ quantize K side
    vq_mode_v: bool = False,  # group-2 VQ quantize V side
    vq_k_centroids: torch.Tensor
    | None = None,  # (4**k_bw * 2,) f32 flat [cx,cy,...]; required if vq_mode_k
    vq_v_centroids: torch.Tensor
    | None = None,  # (4**v_bw * 2,) f32 flat [cx,cy,...]; required if vq_mode_v
    ring_q: torch.Tensor | None = None,  # (2, rows, H, D) s8 ring rows, K then V
    ring_s: torch.Tensor | None = None,  # (2, rows, H) f32 row scales
    ring_dst: torch.Tensor | None = None,  # (N,) int64 ring row per token, < 0: none
    pre: CompressPrologue | None = None,
) -> None:
    "Compress, pack, and store K/V rows in a CUDA kernel."
    if head_dim != padded_dim(head_dim) and (
        k_rot_out is not None or v_rot_out is not None or ring_q is not None
    ):
        # These rows are head_dim lanes wide but the rotated vector the kernel
        # computes is padded_dim lanes: storing the first head_dim of them
        # drops lanes the inverse rotation needs.
        raise ValueError(
            "the rotated-chunk and s8-ring side outputs are not defined for a "
            f"padded head dim (head_dim={head_dim})"
        )
    if vq_mode_k or vq_mode_v:
        if warps_per_block != 1:
            raise ValueError("vq_mode is only wired for warps_per_block=1")
        if vq_mode_k and vq_k_centroids is None:
            raise ValueError("vq_mode_k requires vq_k_centroids")
        if vq_mode_v and vq_v_centroids is None:
            raise ValueError("vq_mode_v requires vq_v_centroids")
        # The kernel indexes vq_centroids by a 2*bw-bit pair index, so a
        # short codebook is an out-of-bounds read, not a smaller search.
        for _side, _on, _bw, _cents in (
            ("k", vq_mode_k, k_bit_width, vq_k_centroids),
            ("v", vq_mode_v, v_bit_width, vq_v_centroids),
        ):
            if not _on:
                continue
            want = 2 * vq2_num_centroids(_bw)
            if _cents.numel() < want:
                raise ValueError(
                    f"vq_{_side}_centroids has {_cents.numel()} floats, expected "
                    f"{want} ({vq2_num_centroids(_bw)} (x,y) centroids for a "
                    f"{_bw}-bit vq2 side)"
                )

    if vq_mode_k and k_bit_width in _VQ2_LUT_BIT_WIDTHS:
        vq_k_centroids = _vq2_grid_lut_cached(vq_k_centroids, head_dim, "k")
    if vq_mode_v and v_bit_width in _VQ2_LUT_BIT_WIDTHS:
        vq_v_centroids = _vq2_grid_lut_cached(vq_v_centroids, head_dim, "v")

    mod = _get_module(
        head_dim,
        k_bit_width,
        v_bit_width,
        num_kv_heads,
        page_tail=cache_page_tail(kv_cache, num_kv_heads, head_dim, k_bit_width, v_bit_width),
        k_norm_correction=k_norm_correction,
        warps_per_block=warps_per_block,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
    )

    key_c = key.contiguous()
    value_c = value.contiguous()
    slot_c = slot_mapping.contiguous().to(torch.int64)

    # Provide non-null pointers even when NC is off — kernel branches
    # on K_NORM_CORRECT compile-time and never reads centroids when 0.
    if k_centroids is None:
        k_centroids = k_boundaries
    if v_centroids is None:
        v_centroids = v_boundaries

    pd = padded_dim(head_dim)
    if k_scale_inv is None:
        k_scale_inv = torch.ones(pd, dtype=torch.float32, device=key.device)
    if v_scale_inv is None:
        v_scale_inv = torch.ones(pd, dtype=torch.float32, device=value.device)

    # slot_stride = actual byte stride to advance to the next slot.
    # For a contiguous (NB, BS, slot_bytes) cache this equals shape[-1]
    # (or stride(1)). For a composite-spec per-layer slice (strides
    # inherited from the composite tensor) stride(1) is the COMPOSITE
    # slot bytes — exactly what the kernel needs to walk slots in the
    # shared backing store. Read it directly off ``kv_cache.stride(1)``
    # instead of building a fresh ``reshape(-1, shape[-1])`` view per
    # call: the kernel reads only ``data_ptr()`` + ``slot_stride``, it
    # does not care about the tensor's rank/shape — so we can pass
    # ``kv_cache`` itself, saving one ``torch.Tensor`` Python alloc per
    # layer per step on the decode hot path.
    slot_stride = int(kv_cache.stride(1)) if kv_cache.dim() >= 2 else int(kv_cache.shape[-1])

    mod.fused_compress_store(
        key_c,
        value_c,
        kv_cache,
        slot_c,
        k_boundaries,
        v_boundaries,
        k_centroids,
        v_centroids,
        k_scale_inv,
        v_scale_inv,
        slot_stride,
        k_rot_out,
        v_rot_out,
        vq_k_centroids,
        vq_v_centroids,
        ring_q,
        ring_s,
        ring_dst,
        *_pre_fields(pre),
        (pre.k_raw.shape[0] if pre is not None else key_c.shape[0])
        <= COMPRESS_SPLIT_SIDES_MAX_ROWS,
    )
