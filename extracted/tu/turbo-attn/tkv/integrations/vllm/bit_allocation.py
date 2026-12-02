# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Resolve per-layer bit allocations for the vLLM backend."

from __future__ import annotations

import logging
from pathlib import Path

from tkv.config import parse_asymmetric_bits, tkv_flags

# vllm.logger.init_logger registers into vllm's scoped handler config.
# A plain logging.getLogger lands outside that handler tree and messages
# disappear under `vllm serve`. Fall back to getLogger if vllm isn't
# importable (CPU unit tests).
try:
    from vllm.logger import init_logger as _init_logger

    logger = _init_logger(__name__)
except Exception:
    logger = logging.getLogger(__name__)

# ── Per-layer allocation (smart-mix, recorded by calibration) ────────────────
#
# Single user-facing knob: ``TKV_BITS`` -- an int (uniform), ``k<K>v<V>``
# (uniform asymmetric), or a float such as ``4.37`` (smart-mix at that average
# bits per element). A float serves the allocation the calibration file
# records at exactly that budget
# (:func:`tkv.runtime.calibration.resolve_layer_bits_for_bpe`); a budget the
# file was not calibrated at is refused. Hard error on every misconfiguration
# -- no silent fallback.
#
# ``TKV_CALIBRATION_FILE`` is the calibration file (centroids + per-channel
# scales + the smart-mix allocation table). Generate one with::
#
#     python -m tkv.auto_calibrate --model PATH --output FILE

_TKV_ALLOCATION: dict[int, tuple[int, int]] | None = None
_TKV_ALLOCATION_LOADED: bool = False


def _parse_tkv_bits() -> tuple[float | None, bool]:
    "Parse TKV_BITS and indicate whether smart allocation is selected."
    raw = tkv_flags().bits
    if not raw or parse_asymmetric_bits(raw) is not None:
        return None, False
    try:
        val = float(raw)
    except ValueError as e:
        raise RuntimeError(
            f"TKV_BITS={raw!r} is not numeric. Use a float like '4.0' for "
            f"smart-quant, 'k4v5' for uniform asymmetric, or an int like '4' "
            f"for uniform K4V4 (test only)."
        ) from e
    is_smart = "." in raw or "e" in raw.lower()
    return val, is_smart


def _load_layer_bits() -> dict[int, tuple[int, int]] | None:
    "Load per-layer bit allocations when smart quantization is active."
    bpe, is_smart = _parse_tkv_bits()

    if bpe is None or not is_smart:
        # Uniform K_int / no env at all — bundle lookup not needed.
        return None

    store_path = tkv_flags().calibration_file
    if not store_path:
        raise RuntimeError(
            f"TKV: TKV_BITS={bpe} (smart-mix) requires "
            f"TKV_CALIBRATION_FILE set to a calibration store path."
        )
    if not Path(store_path).exists():
        raise RuntimeError(f"TKV: calibration store not found at {store_path}")

    from tkv.runtime.calibration import load_calibration_file, resolve_layer_bits_for_bpe

    # The one load path: version gate, schema + allocation checks, basis
    # selection -- the same store every engine resolves from.
    served = load_calibration_file(store_path)
    if served is None:
        raise RuntimeError(f"TKV: calibration store {store_path} could not be read")
    result = resolve_layer_bits_for_bpe(served, bpe)
    widths = set(result.values())
    if len(widths) == 1:
        (k, v) = next(iter(widths))
        logger.info(
            "TKV: K%dV%d (uniform; no mix beat it at %g bpe) recorded in %s (%d layers)",
            k,
            v,
            bpe,
            store_path,
            len(result),
        )
    else:
        logger.info(
            "TKV: smart-mix %g bpe recorded in %s (%d layers)", bpe, store_path, len(result)
        )
    return result


def per_layer_allocation_active() -> bool:
    "Return whether a per-layer bit allocation is loaded."
    global _TKV_ALLOCATION, _TKV_ALLOCATION_LOADED
    if not _TKV_ALLOCATION_LOADED:
        _TKV_ALLOCATION = _load_layer_bits()
        _TKV_ALLOCATION_LOADED = True
    return _TKV_ALLOCATION is not None


def _get_layer_bits(layer_idx: int | None) -> tuple[int, int]:
    "Return a layer's bit widths, or uniform widths when unavailable."
    global _TKV_ALLOCATION, _TKV_ALLOCATION_LOADED
    if not _TKV_ALLOCATION_LOADED:
        _TKV_ALLOCATION = _load_layer_bits()
        _TKV_ALLOCATION_LOADED = True
    if layer_idx is not None and _TKV_ALLOCATION is not None:
        override = _TKV_ALLOCATION.get(layer_idx)
        if override is not None:
            return override
    return _get_tq_k_bit_width(), _get_tq_v_bit_width()


# ── Draft-head (MTP / Eagle) layer resolution ───────────────────────────────
#
# Models with auxiliary draft heads (MTP, Eagle, Medusa) introduce extra
# attention layers under prefixes like ``mtp.layers.0`` whose
# ``extract_layer_index()`` parse collides with the target model's
# layer-0 (typically a non-calibrated linear-attn layer). Without
# correction the codec applies the default Lloyd centroids to the draft
# head's KV, which sharply degrades MTP acceptance.
#
# A store's entries carry ``draft_head_layers`` specs with per-pattern alias
# rules; the loader files the default table on an entry that has none
# (tkv.calibration.draft_head_specs.file_default_draft_heads).

_DRAFT_HEAD_SPECS: list[dict] | None = None
_DRAFT_HEAD_SPECS_LOADED = False


def _load_draft_head_specs() -> list[dict] | None:
    "Load draft-head alias specifications from the served calibration store."
    global _DRAFT_HEAD_SPECS, _DRAFT_HEAD_SPECS_LOADED
    if _DRAFT_HEAD_SPECS_LOADED:
        return _DRAFT_HEAD_SPECS
    _DRAFT_HEAD_SPECS_LOADED = True
    from tkv.runtime.calibration import load_calibration_file

    served = load_calibration_file()
    if served is None:
        return None
    path = served.path
    by_pattern: dict[str, dict] = {}
    for entry in (served.store.get("calibrations") or {}).values():
        if entry["basis"] != served.basis:
            continue
        for spec in entry.get("draft_head_layers") or []:
            pat = spec.get("pattern")
            prev = by_pattern.get(pat)
            if prev is not None and prev.get("alias_to_layer") != spec.get("alias_to_layer"):
                raise RuntimeError(
                    f"TKV calibration store {path}: draft head {pat!r} aliases layer "
                    f"{prev.get('alias_to_layer')} in one entry and "
                    f"{spec.get('alias_to_layer')} in another."
                )
            by_pattern[pat] = spec
    specs = list(by_pattern.values())
    if not specs:
        return None
    # Every spec must alias a calibrated layer: accepting alias_to_layer=None
    # would leave the draft layer uncalibrated, corrupting its KV cache.
    broken = [s.get("pattern", "?") for s in specs if s.get("alias_to_layer") is None]
    if broken:
        raise RuntimeError(
            f"TKV calibration store {path} has draft_head_layers with "
            f"alias_to_layer=None: {broken}. Every draft-head spec must alias a "
            f"calibrated full-attention layer. Regenerate the store."
        )
    # Patterns are substring-matched against vllm layer names such as
    # ``mtp.layers.0.self_attn.attn``: a leading dot misses every one of them.
    bad = [s.get("pattern") for s in specs if (s.get("pattern") or "").startswith(".")]
    if bad:
        raise RuntimeError(
            f"TKV calibration store {path} has draft_head_layers with leading-dot "
            f"patterns {bad}, which never match a vllm layer name. Use 'mtp.', "
            f"'eagle.', etc."
        )
    _DRAFT_HEAD_SPECS = specs
    logger.info("TKV: loaded %d draft_head_layers entries from %s", len(specs), path)
    return _DRAFT_HEAD_SPECS


def _resolve_draft_layer_alias(layer_name: str) -> int | None:
    """Return the aliased layer index for a draft-head layer, or None
    if ``layer_name`` is not a draft head."""
    specs = _load_draft_head_specs()
    if not specs:
        return None
    name_lc = (layer_name or "").lower()
    for spec in specs:
        pat = (spec.get("pattern") or "").lower()
        if pat and pat in name_lc:
            return spec.get("alias_to_layer")
    return None


# ── Spec ─────────────────────────────────────────────────────────────────────


def _allocation_max_bits() -> tuple[int, int] | None:
    """Max (k_bits, v_bits) across the loaded per-layer allocation."""
    global _TKV_ALLOCATION, _TKV_ALLOCATION_LOADED
    if not _TKV_ALLOCATION_LOADED:
        _TKV_ALLOCATION = _load_layer_bits()
        _TKV_ALLOCATION_LOADED = True
    if not _TKV_ALLOCATION:
        return None
    max_k = max(k for k, _ in _TKV_ALLOCATION.values())
    max_v = max(v for _, v in _TKV_ALLOCATION.values())
    return max_k, max_v


def _uniform_bits_pair() -> tuple[int, int]:
    "Return the declared uniform key and value bit widths."
    from tkv.runtime.calibration import resolve_declared_tkv_bits

    return resolve_declared_tkv_bits(default=None)


def _uniform_bits_fallback() -> int:
    """Slot-sizing width on the uniform path: ``max(k, v)``."""
    return max(_uniform_bits_pair())


def _get_tq_bit_width() -> int:
    """Shared bit width — max across allocation if loaded, else uniform."""
    alloc = _allocation_max_bits()
    if alloc is not None:
        return max(alloc)
    return _uniform_bits_fallback()


def _get_tq_k_bit_width() -> int:
    alloc = _allocation_max_bits()
    if alloc is not None:
        return alloc[0]
    return _uniform_bits_pair()[0]


def _get_tq_v_bit_width() -> int:
    alloc = _allocation_max_bits()
    if alloc is not None:
        return alloc[1]
    return _uniform_bits_pair()[1]


def _resolve_per_layer_bits(layer_name: str | None) -> tuple[int, int] | None:
    "Resolve per-layer bit widths, including draft-head aliases."
    if layer_name is None:
        return None
    # Touch the global allocation cache (None when smart-quant is off).
    if _allocation_max_bits() is None:
        return None
    try:
        from vllm.model_executor.models.utils import extract_layer_index

        layer_idx = extract_layer_index(layer_name)
    except ImportError:
        # vllm not importable (CPU test lane, tooling contexts). The parse
        # itself is trivial and must not silently disable per-layer
        # adoption there — a spec resolved WITHOUT the layer's bits sizes
        # its slot at the allocation max.
        import re

        m = re.search(r"\.(\d+)\.", layer_name)
        if m is None:
            return None
        layer_idx = int(m.group(1))
    except Exception:
        return None
    alias = _resolve_draft_layer_alias(layer_name)
    if alias is not None:
        layer_idx = alias
    if _TKV_ALLOCATION is None:
        return None
    return _TKV_ALLOCATION.get(layer_idx)
