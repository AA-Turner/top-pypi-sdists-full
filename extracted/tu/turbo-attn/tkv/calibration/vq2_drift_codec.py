# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"VQ2 codec construction for offline bit-allocation drift measurement."

from __future__ import annotations

import torch

from tkv.calibration.bit_allocation._activation_cache import _CodecManager
from tkv.codec import TkvCodec
from tkv.core import VQ2_SERVABLE_BIT_WIDTHS, check_vq2_bit_width
from tkv.oscar import OscarTable

# Rotation matrices depend only on (head_dim, WHT), never on bit_width --
# fit_all_layers makes the identical choice (`_codec(4)` to fetch R_fwd for
# every width). A throwaway bit_width=4 scalar TkvCodec is used purely
# as a container to build k_R_fwd/k_R_inv/v_R_fwd/v_R_inv once per head_dim.
_R_CACHE: dict[tuple[int, str], TkvCodec] = {}


def _rotation_codec(head_dim: int, device: str) -> TkvCodec:
    key = (head_dim, device)
    if key not in _R_CACHE:
        c = TkvCodec(head_dim=head_dim, bit_width=4, seed=42, device=device)
        c.to(device)
        _R_CACHE[key] = c
    return _R_CACHE[key]


def _rotation_for_layer(
    *,
    layer_id: str,
    side: str,  # "k" | "v"
    head_dim: int,
    device: str,
    oscar_table: OscarTable | None,
) -> tuple[torch.Tensor, torch.Tensor]:
    "Return forward and inverse rotations for a layer and side."
    if oscar_table is not None and oscar_table.has(int(layer_id), side):
        R_fwd = oscar_table.r_fwd(int(layer_id), side, device, dtype=torch.float32)
        return R_fwd, R_fwd.transpose(-1, -2).contiguous()
    rc = _rotation_codec(head_dim, device)
    if side == "k":
        return rc.k_R_fwd, rc.k_R_inv
    return rc.v_R_fwd, rc.v_R_inv


def _rotate(x: torch.Tensor, R: torch.Tensor) -> torch.Tensor:
    "Apply a shared or per-head rotation to a tensor."
    if R.dim() == 3:
        from tkv.runtime.rotation import _oscar_matmul

        return _oscar_matmul(x, R)
    return torch.matmul(x, R)


def _vq2_roundtrip(
    x: torch.Tensor,
    *,
    R_fwd: torch.Tensor,
    R_inv: torch.Tensor,
    centroids: torch.Tensor,
    per_channel_scale: torch.Tensor,
    norm_correct: bool,
) -> torch.Tensor:
    "Apply a group-2 VQ compression and decompression round trip."
    orig_dtype = x.dtype
    xf = x.to(torch.float32) / per_channel_scale
    n2 = xf.norm(dim=-1, keepdim=True).clamp_min(1e-10)
    u = xf / n2
    U = _rotate(u, R_fwd)
    pd = U.shape[-1]
    pairs = U.reshape(-1, pd // 2, 2)
    flat = pairs.reshape(-1, 2)
    cn = (centroids * centroids).sum(-1)
    idx = torch.empty(flat.shape[0], dtype=torch.long, device=flat.device)
    chunk = 2_000_000
    for start in range(0, flat.shape[0], chunk):
        p = flat[start : start + chunk]
        d = cn.unsqueeze(0) - 2.0 * (p @ centroids.T)
        idx[start : start + chunk] = d.argmin(dim=1)
    rec = centroids[idx].reshape(U.shape)
    if norm_correct:
        rec = rec / rec.norm(dim=-1, keepdim=True).clamp_min(1e-10)
    rec = rec * n2
    rec = _rotate(rec, R_inv)
    rec = rec * per_channel_scale
    return rec.to(orig_dtype)


class _Vq2CodecData:
    "Immutable codec data for a layer, side, and bit width."

    __slots__ = (
        "R_fwd",
        "R_inv",
        "centroids",
        "per_channel_scale",
        "norm_correct",
        "num_kv_heads",
        "head_dim",
    )

    def __init__(
        self,
        R_fwd,
        R_inv,
        centroids,
        per_channel_scale,
        norm_correct: bool,
        num_kv_heads: int,
        head_dim: int,
    ):
        self.R_fwd = R_fwd
        self.R_inv = R_inv
        self.centroids = centroids
        self.per_channel_scale = per_channel_scale
        self.norm_correct = norm_correct
        self.num_kv_heads = num_kv_heads
        self.head_dim = head_dim


class _Vq2AllocationKVHook:
    "Forward hook that applies the VQ2 round trip to projection outputs."

    __slots__ = ("data",)

    def __init__(self, data: _Vq2CodecData):
        self.data = data

    def __call__(self, _module, _inputs, output):
        # Mirror empirical_anchor._AllocationKVHook: k_proj/v_proj emit
        # (B, T, num_kv_heads * head_dim) -- reshape to per-head vectors
        # BEFORE the scale/rotate/quantize round trip (per_channel_scale is
        # head_dim-wide, not (num_kv_heads*head_dim)-wide), then reshape back.
        d = self.data
        B, T, HD = output.shape
        flat = output.reshape(-1, d.num_kv_heads, d.head_dim)
        recovered = _vq2_roundtrip(
            flat,
            R_fwd=d.R_fwd,
            R_inv=d.R_inv,
            centroids=d.centroids,
            per_channel_scale=d.per_channel_scale,
            norm_correct=d.norm_correct,
        )
        return recovered.reshape(B, T, HD)


def _build_layer_codec_vq2(
    *,
    served,
    layer_id: str,
    k_bits: int,
    v_bits: int,
    head_dim: int,
    device: str,
    num_kv_heads: int,
    oscar_table: OscarTable | None = None,
) -> tuple[_Vq2CodecData, _Vq2CodecData]:
    "Build codec data for a layer's requested VQ2 bit widths."
    check_vq2_bit_width(True, k_bits, "k")
    check_vq2_bit_width(True, v_bits, "v")
    from tkv.bundle.schema import cell, layer_head_dim, scales

    store, basis = served.store, served.basis
    head_dim = layer_head_dim(store, str(layer_id))
    k_sec = cell(store, basis, str(layer_id), "k", k_bits)
    v_sec = cell(store, basis, str(layer_id), "v", v_bits)
    if "vq2_centroids" not in k_sec:
        raise RuntimeError(
            f"layer {layer_id}: missing vq2_centroids at k_bits_{k_bits} -- "
            f"this store's vq2 entry was not fit at every width in {VQ2_SERVABLE_BIT_WIDTHS}"
        )
    if "vq2_centroids" not in v_sec:
        raise RuntimeError(
            f"layer {layer_id}: missing vq2_centroids at v_bits_{v_bits} -- "
            f"this store's vq2 entry was not fit at every width in {VQ2_SERVABLE_BIT_WIDTHS}"
        )

    k_scale = torch.tensor(
        scales(store, basis, str(layer_id), "k", k_bits), dtype=torch.float32, device=device
    )
    v_scale = torch.tensor(
        scales(store, basis, str(layer_id), "v", v_bits), dtype=torch.float32, device=device
    )

    n_k = 1 << (2 * k_bits)
    n_v = 1 << (2 * v_bits)
    vq_k = torch.tensor(k_sec["vq2_centroids"], dtype=torch.float32, device=device).reshape(n_k, 2)
    vq_v = torch.tensor(v_sec["vq2_centroids"], dtype=torch.float32, device=device).reshape(n_v, 2)

    k_R_fwd, k_R_inv = _rotation_for_layer(
        layer_id=layer_id, side="k", head_dim=head_dim, device=device, oscar_table=oscar_table
    )
    v_R_fwd, v_R_inv = _rotation_for_layer(
        layer_id=layer_id, side="v", head_dim=head_dim, device=device, oscar_table=oscar_table
    )
    k_data = _Vq2CodecData(
        k_R_fwd,
        k_R_inv,
        vq_k,
        k_scale,
        norm_correct=True,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
    )
    v_data = _Vq2CodecData(
        v_R_fwd,
        v_R_inv,
        vq_v,
        v_scale,
        norm_correct=False,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
    )
    return k_data, v_data


class _CodecManagerVQ2(_CodecManager):
    "Manage VQ2 codec hooks for allocation measurement."

    def __init__(self, *, oscar_table: OscarTable | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.oscar_table = oscar_table

    def _get_codec(self, lid_str: str, k_bits: int, v_bits: int):
        key = (lid_str, k_bits, v_bits)
        if key not in self._codec_cache:
            self._codec_cache[key] = _build_layer_codec_vq2(
                served=self.served,
                layer_id=lid_str,
                k_bits=k_bits,
                v_bits=v_bits,
                head_dim=self.head_dim,
                device=self._layer_device(lid_str),
                oscar_table=self.oscar_table,
                num_kv_heads=self.num_kv_heads,
            )
        return self._codec_cache[key]

    def set_alloc(self, alloc: dict[str, tuple[int, int]]) -> None:
        self.clear()
        for lid_str, (kb, vb) in alloc.items():
            lid = int(lid_str)
            module = self.layer_modules.get(lid)
            if module is None:
                continue
            k_data, v_data = self._get_codec(lid_str, kb, vb)
            k_proj = getattr(module, "k_proj", None)
            v_proj = getattr(module, "v_proj", None)
            if k_proj is None or v_proj is None:
                continue
            k_hook = _Vq2AllocationKVHook(k_data)
            v_hook = _Vq2AllocationKVHook(v_data)
            self.k_hooks[lid] = k_hook
            self.v_hooks[lid] = v_hook
            self.k_handles[lid] = k_proj.register_forward_hook(k_hook)
            self.v_handles[lid] = v_proj.register_forward_hook(v_hook)
        self.cur_alloc = dict(alloc)

    def swap_layer(self, lid_str: str, k_bits: int, v_bits: int) -> tuple[int, int]:
        lid = int(lid_str)
        old = self.cur_alloc[lid_str]
        if old == (k_bits, v_bits):
            return old
        k_data, v_data = self._get_codec(lid_str, k_bits, v_bits)
        self.k_hooks[lid].data = k_data
        self.v_hooks[lid].data = v_data
        self.cur_alloc[lid_str] = (k_bits, v_bits)
        return old

    def invalidate_codecs(self) -> None:
        self._codec_cache.clear()
        for lid, k_hook in self.k_hooks.items():
            lid_str = str(lid)
            k_data, v_data = self._get_codec(lid_str, *self.cur_alloc[lid_str])
            k_hook.data = k_data
            self.v_hooks[lid].data = v_data
