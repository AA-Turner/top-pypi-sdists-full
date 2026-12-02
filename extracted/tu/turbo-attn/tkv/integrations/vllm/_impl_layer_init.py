# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Per-layer initialization mixin for TkvAttentionImpl."

from __future__ import annotations

from tkv.integrations.vllm._vllm_compat import get_logger
from tkv.integrations.vllm.bit_allocation import (
    _get_layer_bits,
    _resolve_draft_layer_alias,
)

logger = get_logger(__name__)

__all__ = ["TkvLayerInitMixin"]


class TkvLayerInitMixin:
    """Per-layer one-time init (identity + calibration + KV-sharing)."""

    def _ensure_one_time_init(self, layer) -> None:
        "Initialize layer identity, calibration, and KV-sharing state once per instance."
        # getattr, not attribute access: __init__ deliberately leaves
        # _layer_idx UNSET when the engine did not inject `_tq_layer_idx`
        # (see the NOTE there), so a bare `self._layer_idx` raises
        # AttributeError on exactly the case this branch exists to handle.
        if getattr(self, "_layer_idx", None) is None:
            from vllm.model_executor.models.utils import extract_layer_index

            self._layer_idx = extract_layer_index(layer.layer_name)
        if hasattr(self, "_layer_name"):
            return
        self._layer_name = layer.layer_name
        # Draft-head (MTP / Eagle) layer-idx alias. vLLM constructs
        # draft heads under prefixes like ``mtp.layers.0`` whose
        # ``extract_layer_index()`` parse collides with the target
        # model's layer-0 (a non-calibrated linear-attn layer in
        # Qwen3.6). Without correction the codec applies default
        # uncalibrated Lloyd centroids, sharply degrading MTP acceptance.
        # The resolver below reads explicit ``draft_head_layers``
        # specs when the bundle carries them, with a name-pattern
        # fallback otherwise. See _load_draft_head_specs (bit_allocation.py).
        _alias = _resolve_draft_layer_alias(self._layer_name)
        if _alias is not None:
            logger.info(
                "TKV draft-head layer %s detected — aliasing layer_idx %d → %d (bundle-driven).",
                self._layer_name,
                self._layer_idx,
                _alias,
            )
            self._layer_idx = _alias
            self._is_mtp_aliased = True
            # Refresh per-layer bit widths from the aliased idx
            # AND rebuild the codec + slot layout to match. Without
            # the rebuild the impl keeps __init__'s max-bits
            # fallback layout while the composite-spec allocates the
            # alias-resolved slot (e.g. K=4,V=4) — the impl then
            # writes packed bytes
            # past the end of its slot, corrupts adjacent layers'
            # data, and eventually crashes the worker with
            # cudaErrorIllegalAddress. See
            # _rebuild_ops_and_bit_layout() for the rebuild.
            _new_k, _new_v = _get_layer_bits(self._layer_idx)
            if (_new_k, _new_v) != (self._k_bw, self._v_bw):
                self._rebuild_ops_and_bit_layout(_new_k, _new_v)
        # type(self), not a hardcoded TkvAttentionImpl reference: this
        # mixin must not import the concrete class it's mixed into (that
        # would be circular — attention_impl.py imports THIS module to
        # build TkvAttentionImpl). Identical at runtime: self is always a
        # TkvAttentionImpl instance, so type(self) IS that class, same as
        # every other classmethod on the TkvCalibrationMixin siblings
        # below reach it (Python binds `cls` to the calling class, not
        # the defining mixin, so they never needed the hardcoded name
        # either).
        cls = type(self)
        cls._calibration_instances[self._layer_idx] = self
        if not hasattr(cls, "_instances_by_name"):
            cls._instances_by_name = {}
        cls._instances_by_name[layer.layer_name] = self
        cls._load_calibration_file()
        cls._apply_calibration_to_instance(self)
        # KV-sharing layers (Gemma 4 YOCO): adopt the owner layer's
        # _ops so Q rotation matches the K rotation that's already
        # in cache. Without this each sharing layer would pre-rotate
        # Q with its own k_R_fwd (different rotation matrix from the
        # owner's stored K) → garbage attention scores.
        if self.kv_sharing_target_layer_name is not None:
            owner = cls._instances_by_name.get(self.kv_sharing_target_layer_name)
            if owner is None or getattr(owner, "_ops", None) is None:
                raise RuntimeError(
                    f"TKV KV-sharing layer {layer.layer_name!r} cannot "
                    f"find owner {self.kv_sharing_target_layer_name!r} "
                    f"in _instances_by_name. Owner must initialize before "
                    f"any sharing layer. (If this fired from the boot-time "
                    f"warm-tune pass — TkvAttentionBackend."
                    f"on_kv_cache_initialized — the owner layer must appear "
                    f"before this sharing layer in model.modules(); real "
                    f"serving forward() calls layers in the same order, so "
                    f"this would also have failed there.)"
                )
            self._ops = owner._ops
            # Invalidate the TKVCore so it rebuilds with the
            # owner's ops + a `kv_sharing_owner` marker.
            self._core = None
