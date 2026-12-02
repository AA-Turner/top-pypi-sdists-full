# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Shared calibration loading, validation, and application utilities."

from __future__ import annotations

import json
import logging
import os
from typing import Any

from tkv.bundle.model_geometry import (
    geometry_violations,
    refuse_model_mismatch,
    refuse_old_store,
    try_geometry_of,
)
from tkv.bundle.model_geometry import refuse as refuse_geometry
from tkv.bundle.parse import (
    ApplyResult as ApplyResult,
)
from tkv.bundle.parse import (
    LayerCalibration as LayerCalibration,
)
from tkv.bundle.parse import (
    ServedCalibration as ServedCalibration,
)
from tkv.bundle.parse import (
    parse_layer_calibration as parse_layer_calibration,
)
from tkv.bundle.schema import (
    BUNDLE_VERSION_TOKEN as BUNDLE_VERSION_TOKEN,
)
from tkv.bundle.schema import (
    RETIRED_CALIBRATION_KEYS as RETIRED_CALIBRATION_KEYS,
)
from tkv.bundle.schema import (
    RETIRED_TOP_LEVEL_KEYS as RETIRED_TOP_LEVEL_KEYS,
)
from tkv.bundle.schema import (
    SCHEMA_VERSION as SCHEMA_VERSION,
)
from tkv.bundle.schema import (
    SERVED_SOURCES as SERVED_SOURCES,
)
from tkv.bundle.schema import bases as _bases
from tkv.bundle.schema import (
    refuse_violations,
    refuse_wrong_format,
    store_problems,
    widths_available,
)
from tkv.bundle.schema import (
    retired_key_violations as retired_key_violations,
)
from tkv.bundle.schema import (
    served_source_violations as served_source_violations,
)
from tkv.config import TKV_MAX_BITS, TKV_MIN_BITS, parse_asymmetric_bits, tkv_flags
from tkv.runtime._peer_scale import (
    PEER_SCALE_MIN_GROUP as PEER_SCALE_MIN_GROUP,
)
from tkv.runtime._peer_scale import (
    PEER_SCALE_TOL as PEER_SCALE_TOL,
)
from tkv.runtime._peer_scale import (
    peer_scale_coverage as peer_scale_coverage,
)
from tkv.runtime._peer_scale import (
    peer_scale_violations as peer_scale_violations,
)
from tkv.runtime.smartmix import ALLOCATIONS_KEY, allocation_violations

logger = logging.getLogger(__name__)


def validate_store(store: Any, path: str) -> None:
    "Validate the calibration store and its allocation tables."
    refuse_wrong_format(store, path)
    problems = store_problems(store)
    have = set(_bases(store))
    for basis in store.get(ALLOCATIONS_KEY) or {}:
        if basis not in have:
            problems.append(
                f"{ALLOCATIONS_KEY} names basis {basis!r}, which no entry is filed under"
            )
            continue
        problems += allocation_violations(store, basis)
    refuse_violations(problems, path)


def _select_basis(store: dict, path: str) -> str:
    "Select the calibration basis to serve."
    have = _bases(store)
    if not have:
        raise RuntimeError(f"TKV: {path} is a calibration store with no calibrations in it.")
    want = tkv_flags().calibration_basis
    if want:
        if want not in have:
            raise RuntimeError(
                f"TKV: TKV_CALIBRATION_BASIS={want!r} is not in {path}. Present: {have}."
            )
        return want
    if len(have) == 1:
        return have[0]
    raise RuntimeError(
        f"TKV: {path} holds {len(have)} bases and TKV_CALIBRATION_BASIS is unset, so "
        f"there is no way to know which to serve. Set it to one of: {have}."
    )


def _file_default_draft_heads(store: dict, path: str) -> None:
    "Add default draft-head entries to the store in memory."
    from tkv.bundle.draft_heads import file_default_draft_heads

    filed = file_default_draft_heads(store)
    if filed:
        logger.info(
            "TKV: %s carries no draft_head_layers; a draft head is served with layer "
            "%s's codebooks, scales and rotation (%s)",
            path,
            store["model"]["draft_head_meta"]["alias_target"],
            ", ".join(sorted(filed)),
        )


def load_calibration_file(
    path: str | None = None, *, model: Any = None
) -> ServedCalibration | None:
    "Load, validate, and select the calibration store for serving."
    from tkv.runtime.calibration_store import install_basis

    if path is None:
        path = tkv_flags().calibration_file
    if not path:
        return None
    if not os.path.exists(path):
        logger.warning("TKV: %s missing — calibration will not apply.", path)
        return None
    with open(path) as f:
        store = json.load(f)
    refuse_old_store(store, path)
    validate_store(store, path)
    refuse_geometry(geometry_violations(store), path, "its own model block")
    if model is not None:
        geom = try_geometry_of(model)
        if geom is None:
            logger.warning(
                "TKV: could not read the served model's config (%r); the store's "
                "geometry was not checked against it.",
                model,
            )
        else:
            refuse_model_mismatch(store, path, geom)
    peer = peer_scale_violations(store)
    if peer:
        head = "; ".join(peer[:8]) + (" ..." if len(peer) > 8 else "")
        raise RuntimeError(
            f"TKV calibration file {path} has {len(peer)} codebook cell(s) mis-scaled vs "
            f"their same-(side, width, head_dim) peers — each discards log2(ratio) bits "
            f"of resolution. Regenerate it with `python -m tkv.auto_calibrate`.\n  {head}"
        )
    _file_default_draft_heads(store, path)
    basis = _select_basis(store, path)
    install_basis(store, basis)
    served = ServedCalibration(store=store, basis=basis, path=str(path))
    served.allocation = served_layer_bits(served)
    logger.info(
        "TKV: loaded calibration store %s (schema v%d, basis %r, entries %s, %d layers)",
        path,
        SCHEMA_VERSION,
        basis,
        sorted(store.get("calibrations") or {}),
        len(served.layers()),
    )
    return served


def apply_calibration_to_ops(
    served: ServedCalibration,
    layer_idx: int,
    ops: Any,
    *,
    k_bw: int,
    v_bw: int,
    head_size: int,
    layer_name: str | None = None,
) -> ApplyResult:
    "Apply a layer's calibration to codec operations."
    cal = parse_layer_calibration(
        served,
        layer_idx,
        k_bw=k_bw,
        v_bw=v_bw,
        head_size=head_size,
        device=ops.k_centroids.device,
        layer_name=layer_name,
    )
    if cal.status != "applied":
        return cal.status
    ops.k_centroids = cal.k_centroids
    ops.k_boundaries = cal.k_boundaries
    if cal.vq_mode_k:
        ops.vq_mode_k = True
        ops.vq_k_centroids = cal.vq_k_centroids
    ops.v_centroids = cal.v_centroids
    ops.v_boundaries = cal.v_boundaries
    if cal.vq_mode_v:
        ops.vq_mode_v = True
        ops.vq_v_centroids = cal.vq_v_centroids
    # Family switch: the VQ kernel family runs when EITHER side is vq2; read
    # off ``ops`` so a codec left in VQ mode by an earlier apply keeps it.
    ops.vq_mode = bool(ops.vq_mode_k or ops.vq_mode_v)
    ops.set_per_channel_scales(cal.k_per_channel_scale, cal.v_per_channel_scale)
    from tkv.oscar import attach_for_calibration

    if attach_for_calibration(ops, cal, layer_key=layer_name or layer_idx):
        logger.info("TKV: OSCAR rotation installed on layer %d (the store's basis)", layer_idx)
    k_note = (
        f"vq2 ({cal.vq_k_centroids.shape[0]} codewords)"
        if cal.vq_mode_k
        else f"lloyd {cal.k_improvement_pct}%"
    )
    v_note = (
        f"vq2 ({cal.vq_v_centroids.shape[0]} codewords)"
        if cal.vq_mode_v
        else f"lloyd {cal.v_improvement_pct}%"
    )
    logger.info(
        "TKV calibration applied to layer %d: K=%d-bit %s, V=%d-bit %s",
        layer_idx,
        k_bw,
        k_note,
        v_bw,
        v_note,
    )
    return "applied"


def serving_oscar() -> bool:
    "Return whether the configured calibration store serves an OSCAR basis."
    served = load_calibration_file()
    return served is not None and served.basis_sha256 is not None


# ── allocation resolution ───────────────────────────────────────────────────
#
# Shared across the vLLM backend, the SGLang pool and arbi-serve. The per-layer
# allocation for a fractional TKV_BITS is the one the store's calibration
# recorded at exactly that budget (tkv.runtime.smartmix); any other is refused.


def resolve_layer_bits_for_bpe(served: ServedCalibration, bpe: float) -> dict[int, tuple[int, int]]:
    """``{layer_idx: (k_bits, v_bits)}`` recorded for ``bpe`` in ``served``'s
    basis (:func:`tkv.runtime.smartmix.solve_allocation`)."""
    from tkv.runtime.smartmix import solve_allocation

    forced = tkv_flags().forced_allocation
    if forced:
        return _forced_layer_bits(served, bpe, forced)
    return solve_allocation(served.store, bpe, basis=served.basis, path=served.path).layers


def _forced_layer_bits(
    served: ServedCalibration, bpe: float, path: str
) -> dict[int, tuple[int, int]]:
    "Return per-layer widths from a forced allocation file."
    from tkv.bundle.schema import served_layers
    from tkv.runtime.smartmix import allocation_bytes, bpe_to_byte_budget

    with open(path) as f:
        doc = json.load(f)
    if abs(float(doc.get("bpe", -1)) - float(bpe)) > 1e-9:
        raise RuntimeError(
            f"TKV_FORCED_ALLOCATION={path} is for {doc.get('bpe')} bpe, but TKV_BITS asks for {bpe}"
        )
    layers = {str(k): (int(v[0]), int(v[1])) for k, v in (doc.get("layers") or {}).items()}
    want = served_layers(served.store)
    if sorted(layers, key=int) != sorted(want, key=int):
        raise RuntimeError(
            f"TKV_FORCED_ALLOCATION={path} names layers {sorted(layers, key=int)}, "
            f"the store serves {sorted(want, key=int)}"
        )
    for lid, pair in layers.items():
        for side, w in zip(("k", "v"), pair, strict=True):
            if w not in widths_available(served.store, served.basis, lid, side):
                raise RuntimeError(
                    f"TKV_FORCED_ALLOCATION={path}: layer {lid} {side.upper()} at {w} bits "
                    f"has no cell in {served.path} basis {served.basis!r}"
                )
    used = allocation_bytes(served.store, layers)
    budget = bpe_to_byte_budget(served.store, bpe)
    if used > budget:
        raise RuntimeError(
            f"TKV_FORCED_ALLOCATION={path} needs {used} B/token, over the {budget} B/token "
            f"{bpe} bpe buys"
        )
    logger.warning(
        "TKV: FORCED allocation at %g bpe from %s (%d B/token of %d; experiment, not a "
        "calibration verdict)",
        bpe,
        path,
        used,
        budget,
    )
    return {int(k): v for k, v in layers.items()}


def served_layer_bits(served: ServedCalibration) -> dict[int, tuple[int, int]] | None:
    "Return the configured, store-validated widths for each served layer."
    decl = tkv_flags().bits
    if not decl:
        return None
    pair = _checked_bit_pair(decl)
    if pair is None:
        val = _parse_bits(decl)
        if _is_smart(decl):
            return resolve_layer_bits_for_bpe(served, val)
        pair = (int(val), int(val))
    out = {}
    for lid in served.layers():
        for side, w in zip(("k", "v"), pair, strict=True):
            if w not in widths_available(served.store, served.basis, lid, side):
                raise RuntimeError(
                    f"TKV_BITS={decl}: {served.path} basis {served.basis!r} cannot serve "
                    f"{side.upper()} at {w} bits on layer {lid} (entry "
                    f"{served.entry_key(w)!r} has no {side}_bits_{w} cell)."
                )
        out[int(lid)] = pair
    return out


def _checked_bit_pair(raw: str) -> tuple[int, int] | None:
    """``(k, v)`` for a ``k<K>v<V>`` ``TKV_BITS``, range-checked; else ``None``."""
    pair = parse_asymmetric_bits(raw)
    if pair is None:
        return None
    for side, bits in zip(("K", "V"), pair, strict=True):
        if not (TKV_MIN_BITS <= bits <= TKV_MAX_BITS):
            raise RuntimeError(
                f"TKV_BITS={raw!r}: {side}={bits} must be in [{TKV_MIN_BITS}, {TKV_MAX_BITS}]."
            )
    return pair


def _is_smart(raw: str) -> bool:
    return "." in raw or "e" in raw.lower()


def _parse_bits(raw: str) -> float:
    try:
        val = float(raw)
    except ValueError as e:
        raise RuntimeError(
            f"TKV_BITS must be an int (uniform), k<K>v<V> (uniform asymmetric) "
            f"or a float (smart-mix); got {raw!r}."
        ) from e
    if not _is_smart(raw) and not (TKV_MIN_BITS <= int(val) <= TKV_MAX_BITS):
        raise RuntimeError(
            f"TKV_BITS={int(val)!r} (uniform) must be in [{TKV_MIN_BITS}, {TKV_MAX_BITS}]."
        )
    return val


def _declared(default: int | None) -> str:
    raw = tkv_flags().bits
    if raw:
        return raw
    if default is None:
        raise RuntimeError(
            "TKV_BITS is unset. Set TKV_BITS=<int 2..8> for uniform K=V, "
            "TKV_BITS=k<K>v<V> (e.g. k4v5) for uniform asymmetric, or "
            "TKV_BITS=<float, e.g. 4.5> + TKV_CALIBRATION_FILE=<store> for "
            "smart-mix. Refusing to silently assume a default width."
        )
    return str(default)


def _smartmix_bits(raw: str) -> dict[int, tuple[int, int]]:
    path = tkv_flags().calibration_file
    if not path:
        raise RuntimeError(
            f"TKV_BITS={raw} (smart-mix) requires TKV_CALIBRATION_FILE set to a "
            f"calibration store path."
        )
    served = load_calibration_file(path)
    if served is None:
        raise RuntimeError(f"TKV calibration file not found: {path}")
    return resolve_layer_bits_for_bpe(served, float(raw))


def resolve_declared_tkv_bits(*, default: int | None = 4) -> tuple[int, int]:
    "Resolve the serving-time K and V bit widths declared by TKV_BITS."
    raw = _declared(default)
    asym = _checked_bit_pair(raw)
    if asym is not None:
        return asym
    val = _parse_bits(raw)
    if not _is_smart(raw):
        return int(val), int(val)
    bits = _smartmix_bits(raw)
    return max(k for k, _ in bits.values()), max(v for _, v in bits.values())


def resolve_per_layer_tkv_bits(
    num_layers: int,
    start_layer: int = 0,
    *,
    default: int | None = 4,
    layer_ids: list[int] | None = None,
) -> list[tuple[int, int]]:
    "Return per-layer K and V widths for the requested layers."
    if num_layers <= 0:
        raise ValueError(f"num_layers must be >= 1, got {num_layers}")
    ids = layer_ids if layer_ids is not None else [start_layer + i for i in range(num_layers)]
    raw = _declared(default)
    asym = _checked_bit_pair(raw)
    if asym is not None:
        return [asym] * len(ids)
    val = _parse_bits(raw)
    if not _is_smart(raw):
        return [(int(val), int(val))] * len(ids)
    bits = _smartmix_bits(raw)
    top = (max(k for k, _ in bits.values()), max(v for _, v in bits.values()))
    return [bits.get(lid, top) for lid in ids]
