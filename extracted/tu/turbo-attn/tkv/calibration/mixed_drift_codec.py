# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Dispatch mixed-codec allocation widths to VQ2 or scalar codec builders."""

from __future__ import annotations

from typing import Any

from tkv.calibration.bit_allocation._activation_cache import _CodecManager
from tkv.calibration.vq2_drift_codec import _build_layer_codec_vq2, _vq2_roundtrip
from tkv.oscar import OscarTable


class _MixedSideCodec:
    "Cached per-layer, per-side codec with a unified roundtrip interface."

    __slots__ = ("kind", "vq2_data", "scalar_codec", "is_k", "num_kv_heads", "head_dim")

    def __init__(
        self,
        *,
        kind: str,
        is_k: bool,
        num_kv_heads: int,
        head_dim: int,
        vq2_data=None,
        scalar_codec=None,
    ):
        assert kind in ("vq2", "scalar")
        self.kind = kind
        self.vq2_data = vq2_data
        self.scalar_codec = scalar_codec
        self.is_k = is_k
        self.num_kv_heads = num_kv_heads
        self.head_dim = head_dim

    def roundtrip(self, flat):
        if self.kind == "vq2":
            d = self.vq2_data
            # _vq2_roundtrip casts back to flat's dtype internally.
            return _vq2_roundtrip(
                flat,
                R_fwd=d.R_fwd,
                R_inv=d.R_inv,
                centroids=d.centroids,
                per_channel_scale=d.per_channel_scale,
                norm_correct=d.norm_correct,
            )
        from tkv.calibration.empirical_anchor import scalar_roundtrip

        return scalar_roundtrip(self.scalar_codec, flat, is_k=self.is_k).to(flat.dtype)


class _MixedAllocationKVHook:
    "Forward hook that roundtrips projection output using its side codec."

    __slots__ = ("data",)

    def __init__(self, data: _MixedSideCodec):
        self.data = data

    def __call__(self, _module, _inputs, output):
        d = self.data
        B, T, HD = output.shape
        flat = output.reshape(-1, d.num_kv_heads, d.head_dim)
        recovered = d.roundtrip(flat)
        return recovered.reshape(B, T, HD)


class _CodecManagerMixed(_CodecManager):
    "Manages per-layer, per-side codecs selected by allocation bit width."

    def __init__(
        self,
        *,
        served,
        oscar_table: OscarTable | None,
        layer_modules: dict[int, Any],
        head_dim: int,
        num_kv_heads: int,
        device: str,
        fresh_window: int = 0,
    ) -> None:
        if fresh_window:
            raise NotImplementedError(
                "fresh_window > 0 is not implemented for the mixed codec manager "
                "(neither per-side hook path supports it); this experiment runs at 0."
            )
        from tkv.calibration.empirical_anchor import _build_layer_codec

        self._build_scalar_codec = _build_layer_codec
        self.served = served
        self.oscar_table = oscar_table
        self.layer_modules = layer_modules
        self.head_dim = head_dim
        self.num_kv_heads = num_kv_heads
        self.device = device
        self.fresh_window = 0
        self.k_hooks: dict[int, Any] = {}
        self.v_hooks: dict[int, Any] = {}
        self.k_handles: dict[int, Any] = {}
        self.v_handles: dict[int, Any] = {}
        self.cur_alloc: dict[str, tuple[int, int]] = {}
        self._side_cache: dict[tuple[str, str, int], _MixedSideCodec] = {}

    def _get_side_codec(self, lid_str: str, side: str, bits: int) -> _MixedSideCodec:
        key = (lid_str, side, bits)
        cached = self._side_cache.get(key)
        if cached is not None:
            return cached
        is_k = side == "K"
        layer_device = self._layer_device(lid_str)
        if self.served.codec(bits) == "vq2":
            k_data, v_data = _build_layer_codec_vq2(
                served=self.served,
                layer_id=lid_str,
                k_bits=bits,
                v_bits=bits,
                head_dim=self.head_dim,
                device=layer_device,
                num_kv_heads=self.num_kv_heads,
                oscar_table=self.oscar_table,
            )
            data = k_data if is_k else v_data
            codec = _MixedSideCodec(
                kind="vq2",
                is_k=is_k,
                num_kv_heads=self.num_kv_heads,
                head_dim=self.head_dim,
                vq2_data=data,
            )
        else:
            k_codec, v_codec = self._build_scalar_codec(
                served=self.served,
                layer_id=lid_str,
                k_bits=bits,
                v_bits=bits,
                head_dim=self.head_dim,
                device=layer_device,
            )
            scalar = k_codec if is_k else v_codec
            codec = _MixedSideCodec(
                kind="scalar",
                is_k=is_k,
                num_kv_heads=self.num_kv_heads,
                head_dim=self.head_dim,
                scalar_codec=scalar,
            )
        self._side_cache[key] = codec
        return codec

    def set_alloc(self, alloc: dict[str, tuple[int, int]]) -> None:
        self.clear()
        for lid_str, (kb, vb) in alloc.items():
            lid = int(lid_str)
            module = self.layer_modules.get(lid)
            if module is None:
                continue
            k_proj = getattr(module, "k_proj", None)
            v_proj = getattr(module, "v_proj", None)
            if k_proj is None or v_proj is None:
                continue
            k_hook = _MixedAllocationKVHook(self._get_side_codec(lid_str, "K", kb))
            v_hook = _MixedAllocationKVHook(self._get_side_codec(lid_str, "V", vb))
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
        self.k_hooks[lid].data = self._get_side_codec(lid_str, "K", k_bits)
        self.v_hooks[lid].data = self._get_side_codec(lid_str, "V", v_bits)
        self.cur_alloc[lid_str] = (k_bits, v_bits)
        return old

    def invalidate_codecs(self) -> None:
        self._side_cache.clear()
        for lid, k_hook in self.k_hooks.items():
            lid_str = str(lid)
            kb, vb = self.cur_alloc[lid_str]
            k_hook.data = self._get_side_codec(lid_str, "K", kb)
            self.v_hooks[lid].data = self._get_side_codec(lid_str, "V", vb)
