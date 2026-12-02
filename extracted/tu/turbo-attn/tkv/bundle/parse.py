# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Parse and validate per-layer calibration data from a served store."

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Literal

import torch

from tkv.bundle.schema import (
    codec_for_width,
    entry_for_width,
    entry_key,
    served_layers,
)
from tkv.config import tkv_flags
from tkv.core import check_vq2_bit_width, vq2_num_centroids

logger = logging.getLogger(__name__)

# Uniform k4v4 without a store runs the scalar Lloyd family; a store whose
# basis carries a vq2 entry serves the vq2 widths through it, which switches
# compress, prefill AND decode to the group-2 VQ family, which has different numerics and a different decode
# kernel. That is an operator-visible change of served behaviour, so it is
# announced. Every engine reaches the decision through parse_layer_calibration
# -- arbi-serve consumes this half directly and never calls
# apply_calibration_to_ops -- which makes this the one seam that covers them
# all. Latched to once per process: the parse runs per layer.
_vq2_family_announced = False


def _announce_vq2_family(vq_mode_k: bool, vq_mode_v: bool, k_bw: int, v_bw: int) -> None:
    global _vq2_family_announced
    if _vq2_family_announced:
        return
    _vq2_family_announced = True
    logger.info(
        "TKV: the calibration store serves these widths in the group-2 VQ (vq2) codec family "
        "-- vq_mode_k=%s (K %d-bit), vq_mode_v=%s (V %d-bit). This is NOT the "
        "default served path: the scalar Lloyd family runs wherever the store has "
        "no vq2 entry. Numerics and decode kernel both differ.",
        vq_mode_k,
        k_bw,
        vq_mode_v,
        v_bw,
    )


@dataclass
class ServedCalibration:
    "A calibration store served with a selected basis and source path."

    store: dict
    basis: str
    path: str = "<store>"
    #: The recorded smart-mix allocation when ``TKV_BITS`` is fractional, else ``None``.
    allocation: dict[int, tuple[int, int]] | None = None
    notes: dict = field(default_factory=dict)

    @property
    def basis_sha256(self) -> str | None:
        return ((self.store.get("bases") or {}).get(self.basis) or {}).get("sha256")

    @property
    def model(self) -> dict:
        return self.store["model"]

    def layers(self) -> list[str]:
        return served_layers(self.store)

    def codec(self, bits: int) -> str:
        return codec_for_width(self.store, self.basis, bits)

    def entry(self, bits: int) -> dict:
        return entry_for_width(self.store, self.basis, bits)

    def entry_key(self, bits: int) -> str:
        return entry_key(self.basis, self.codec(bits))

    def draft_head_spec(self) -> dict | None:
        "Return the first draft-head spec for the served basis, or None."
        for entry in (self.store.get("calibrations") or {}).values():
            if entry.get("basis") != self.basis:
                continue
            for spec in entry.get("draft_head_layers") or []:
                if spec.get("pattern") and spec.get("alias_to_layer") is not None:
                    return spec
        return None


def _block(served: ServedCalibration, lid: str, side: str, bw: int) -> tuple[dict | None, dict]:
    """``(layer block, entry)`` serving ``(lid, side)`` at ``bw``."""
    entry = served.entry(bw)
    return (entry.get("layers") or {}).get(lid), entry


def _draft_head_spec(served: ServedCalibration, layer_name: str, bw: int) -> dict | None:
    """The ``draft_head_layers`` spec of ``bw``'s entry whose pattern matches
    ``layer_name``, or ``None``."""
    name_lc = (layer_name or "").lower()
    for spec in served.entry(bw).get("draft_head_layers") or []:
        pat = (spec.get("pattern") or "").lower()
        if pat and pat in name_lc:
            return spec
    return None


def _side_data(served, layer_idx, side, bw, *, layer_name):
    """``(cell, scales, head_dim, rotation_layer_idx, where)`` for one side, or
    ``None`` when the store has nothing for this layer."""
    lid = str(layer_idx)
    spec = _draft_head_spec(served, layer_name, bw) if layer_name is not None else None
    if spec is not None:
        cent, pcs = spec.get("centroids"), spec.get("per_channel_scales")
        if cent is None or pcs is None:
            raise RuntimeError(
                f"TKV draft-head layer {layer_name!r} matched spec {spec.get('pattern')!r} "
                f"in {served.entry_key(bw)!r} but the spec lacks inline centroids/"
                f"per_channel_scales. A draft head carries its own calibration; it never "
                f"silently reads its alias_to_layer's. Regenerate the store."
            )
        c = cent.get(f"{side}_bits_{bw}")
        if c is None:
            raise RuntimeError(
                f"TKV draft-head layer {layer_name!r} needs {side}_bits_{bw} inline in "
                f"{served.entry_key(bw)!r}; it has "
                f"{sorted(k for k in cent if k.startswith(side + '_bits_'))}."
            )
        alias = spec.get("alias_to_layer")
        rot = int(alias) if alias is not None else layer_idx
        return c, pcs[side], cent.get("head_dim"), rot, f"draft head {layer_name!r}"
    block, entry = _block(served, lid, side, bw)
    if not block:
        return None
    c = block.get(f"{side}_bits_{bw}")
    if not isinstance(c, dict) or not c.get("centroids"):
        have = sorted(k for k in block if k.startswith(side + "_bits_"))
        raise RuntimeError(
            f"TKV calibration entry {served.entry_key(bw)!r} has no {side}_bits_{bw} cell "
            f"for layer {lid} (it has {have}). Every width the allocation can pick must "
            f"have a calibrated cell; there is no default codebook to fall back on."
        )
    vec = ((entry.get("per_channel_scales") or {}).get(side) or {}).get(lid)
    if vec is None:
        raise RuntimeError(
            f"TKV calibration entry {served.entry_key(bw)!r} has no {side} "
            f"per_channel_scales for layer {lid}."
        )
    return c, vec, block.get("head_dim"), layer_idx, f"layer {lid}"


def _validate_codebook(
    centroids: torch.Tensor,
    boundaries: torch.Tensor,
    bw: int,
    *,
    layer_idx: int,
    side: str,
) -> None:
    "Validate a cell's centroids and boundaries before codec use."
    want_c = 1 << bw
    want_b = want_c - 1
    if centroids.numel() != want_c:
        raise RuntimeError(
            f"TKV calibration layer {layer_idx} {side}_centroids has "
            f"{centroids.numel()} entries, expected {want_c} (= 2**{bw}). "
            f"A mismatched codebook causes out-of-bounds GPU reads during "
            f"decode. Regenerate the store with "
            f"python -m tkv.auto_calibrate."
        )
    if boundaries.numel() != want_b:
        raise RuntimeError(
            f"TKV calibration layer {layer_idx} {side}_boundaries has "
            f"{boundaries.numel()} entries, expected {want_b} (= 2**{bw} - 1). "
            f"Regenerate the store with python -m tkv.auto_calibrate."
        )
    if not torch.isfinite(centroids).all():
        raise RuntimeError(
            f"TKV calibration layer {layer_idx} {side}_centroids contains "
            f"non-finite values (NaN/Inf) — these silently corrupt all "
            f"decode for this layer. Regenerate the store with "
            f"python -m tkv.auto_calibrate."
        )
    if not torch.isfinite(boundaries).all():
        raise RuntimeError(
            f"TKV calibration layer {layer_idx} {side}_boundaries contains "
            f"non-finite values (NaN/Inf). Regenerate the store with "
            f"python -m tkv.auto_calibrate."
        )


def _validate_vq2_codebook(
    centroids: torch.Tensor,
    bw: int,
    *,
    layer_idx: int,
    side: str,
) -> None:
    "Validate a group-2 VQ codebook for its served width."
    check_vq2_bit_width(True, bw, side)
    want = vq2_num_centroids(bw)
    if centroids.shape[0] != want:
        raise RuntimeError(
            f"TKV vq2 codebook for layer {layer_idx} side {side} has "
            f"{centroids.shape[0]} entries, expected {want} (= 4**{bw}, the "
            f"group-2 codebook a {bw}-bit vq2 side is indexed against by its "
            f"2*{bw}-bit pair index). Regenerate the store's vq2 entry."
        )
    if centroids.shape[1] != 2:
        raise RuntimeError(
            f"TKV vq2 codebook for layer {layer_idx} side {side} has "
            f"{centroids.shape[1]} components per entry, expected 2 (group-2 "
            f"quantises adjacent CHANNEL PAIRS)."
        )
    if not torch.isfinite(centroids).all():
        raise RuntimeError(
            f"TKV vq2 codebook for layer {layer_idx} side {side} contains "
            f"non-finite values (NaN/Inf) — these silently corrupt all decode "
            f"for this layer. Regenerate the store's vq2 entry."
        )


ApplyResult = Literal["applied", "skip_hetero_dim", "missing"]


@dataclass(frozen=True)
class LayerCalibration:
    "Parsed and validated calibration data for one layer. Only an applied status carries tensors; other statuses indicate no calibration is available."

    status: ApplyResult
    k_quantizer: str = "lloyd"
    v_quantizer: str = "lloyd"
    k_centroids: torch.Tensor | None = None
    k_boundaries: torch.Tensor | None = None
    v_centroids: torch.Tensor | None = None
    v_boundaries: torch.Tensor | None = None
    vq_mode_k: bool = False
    vq_mode_v: bool = False
    vq_k_centroids: torch.Tensor | None = None
    vq_v_centroids: torch.Tensor | None = None
    k_per_channel_scale: torch.Tensor | None = None
    v_per_channel_scale: torch.Tensor | None = None
    k_improvement_pct: Any = "?"
    v_improvement_pct: Any = "?"
    #: The layer whose OSCAR rotation this calibration's codebooks were fit
    #: in. Equals the requested ``layer_idx`` for a real model layer; for a
    #: draft head (whose inline codebook is a copy of another layer's) it is
    #: that spec's ``alias_to_layer``. Pass this, never the raw layer index,
    #: to :func:`tkv.oscar.attach_to_ops`.
    rotation_layer_idx: int | None = None
    #: sha256 of the basis these codebooks were fit in (``None`` for the
    #: Hadamard): they are only valid under that rotation.
    fit_rotation_sha256: str | None = None

    @property
    def vq_mode(self) -> bool:
        """Family switch: the VQ compress/decode/prefill kernel family runs
        when EITHER side uses the group-2 VQ codebook."""
        return bool(self.vq_mode_k or self.vq_mode_v)


def parse_layer_calibration(
    served: ServedCalibration,
    layer_idx: int,
    *,
    k_bw: int,
    v_bw: int,
    head_size: int,
    device: torch.device | str,
    layer_name: str | None = None,
) -> LayerCalibration:
    "Parse and validate one layer's calibration without modifying a live codec."
    k = _side_data(served, layer_idx, "k", k_bw, layer_name=layer_name)
    v = _side_data(served, layer_idx, "v", v_bw, layer_name=layer_name)
    if k is None or v is None:
        return LayerCalibration(status="missing")
    k_cell, k_vec, stored_d, rot_idx, where = k
    v_cell, v_vec, _vd, _vr, _vw = v
    # Hetero-dim: a layer whose recorded head_dim differs from this codec's is
    # a different kind of layer (hybrid linear attention, Gemma-4's wide
    # layers served elsewhere). Expected and benign, not a store defect.
    if stored_d is not None and int(stored_d) != head_size:
        logger.debug(
            "TKV calibration: %s default codebook (hetero-dim, codec %d vs store %d)",
            where,
            head_size,
            stored_d,
        )
        return LayerCalibration(status="skip_hetero_dim")
    k_kind, v_kind = served.codec(k_bw), served.codec(v_bw)
    dev = torch.device(device)

    def _side(c: dict, kind: str, bw: int, side: str):
        cen = torch.tensor(c["centroids"], dtype=torch.float32, device=dev)
        bnd = torch.tensor(c["boundaries"], dtype=torch.float32, device=dev)
        _validate_codebook(cen, bnd, bw, layer_idx=layer_idx, side=side)
        vq = None
        if kind == "vq2":
            raw_vq = c.get("vq2_centroids")
            if raw_vq is None:
                raise RuntimeError(
                    f"TKV {where}: {served.entry_key(bw)!r} serves {side.upper()} at "
                    f"{bw} bits as vq2 but its {side}_bits_{bw} cell has no vq2_centroids."
                )
            vq = torch.tensor(raw_vq, dtype=torch.float32, device=dev).reshape(-1, 2)
            _validate_vq2_codebook(vq, bw, layer_idx=layer_idx, side=side)
            vq = vq.contiguous()
        return cen, bnd, vq

    k_c, k_b, kvq = _side(k_cell, k_kind, k_bw, "k")
    v_c, v_b, vvq = _side(v_cell, v_kind, v_bw, "v")
    k_t = torch.tensor(k_vec, dtype=torch.float32, device=dev)
    v_t = torch.tensor(v_vec, dtype=torch.float32, device=dev)
    if tkv_flags().disable_prescale:
        # Ablation toggle: identity per-channel scales make the R-fold a no-op
        # and the compress-side 1/s_c identity, without changing the store.
        k_t, v_t = torch.ones_like(k_t), torch.ones_like(v_t)
        logger.info(
            "TKV_DISABLE_PRESCALE=1: forcing identity per-channel scales for layer %d",
            layer_idx,
        )
    vq_mode_k, vq_mode_v = k_kind == "vq2", v_kind == "vq2"
    if vq_mode_k or vq_mode_v:
        _announce_vq2_family(vq_mode_k, vq_mode_v, k_bw, v_bw)
    return LayerCalibration(
        status="applied",
        k_quantizer=k_kind,
        v_quantizer=v_kind,
        k_centroids=k_c,
        k_boundaries=k_b,
        v_centroids=v_c,
        v_boundaries=v_b,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
        vq_k_centroids=kvq,
        vq_v_centroids=vvq,
        k_per_channel_scale=k_t,
        v_per_channel_scale=v_t,
        k_improvement_pct=k_cell.get("improvement_pct", "?"),
        v_improvement_pct=v_cell.get("improvement_pct", "?"),
        rotation_layer_idx=int(rot_idx),
        fit_rotation_sha256=served.basis_sha256,
    )
