# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Calibration-loading mixin for :class:`TkvAttentionImpl`."

from __future__ import annotations

from typing import Any, ClassVar

from tkv.config import tkv_flags
from tkv.integrations.vllm._fold import maybe_fold_o_proj_for_instance
from tkv.integrations.vllm._vllm_compat import get_logger
from tkv.oscar import declare_tp_head_shard, kv_head_shard

logger = get_logger(__name__)

__all__ = ["TkvCalibrationMixin", "kv_head_shard"]


def _declare_oscar_head_shard() -> None:
    "Declare this rank's shard of the installed OSCAR rotation."
    from tkv.oscar import installed_table

    table = installed_table()
    if table is None or not table.pre:
        return
    from vllm.distributed import parallel_state as ps

    if not ps.model_parallel_is_initialized():
        return
    declare_tp_head_shard(
        ps.get_tensor_model_parallel_rank(), ps.get_tensor_model_parallel_world_size()
    )


def _served_hf_config():
    """The served model's HF config from vLLM's current config, or None."""
    from tkv.integrations.vllm._impl_refusals import get_current_vllm_config_or_none

    vc = get_current_vllm_config_or_none()
    return getattr(getattr(vc, "model_config", None), "hf_config", None)


class TkvCalibrationMixin:
    """Calibration coordination state + load/apply for TkvAttentionImpl."""

    # Class-level state for calibration coordination across layers.
    # Keyed by layer_idx (assigned from forward()'s ``layer`` param on
    # first call).
    _calibration_instances: ClassVar[dict[int, TkvCalibrationMixin]] = {}
    _calibration_file: ClassVar[str | None] = None

    _calibration_load_attempted: ClassVar[bool] = False

    # The served calibration store (None = not loaded / not configured).
    _k_calibration: ClassVar[Any] = None

    @classmethod
    def _load_calibration_file(cls) -> None:
        "Load the configured calibration store and declare its OSCAR head shard."
        if cls._calibration_load_attempted:
            return
        cls._calibration_load_attempted = True
        path = tkv_flags().calibration_file
        if path:
            cls._calibration_file = path
        from tkv.runtime.calibration import load_calibration_file

        cls._k_calibration = load_calibration_file(path, model=_served_hf_config())
        _declare_oscar_head_shard()

    @classmethod
    def _apply_calibration_to_instance(cls, inst) -> None:
        "Apply the matching layer's calibration and fold its o_proj."
        if inst._layer_idx is None:
            return
        k_calib = cls._k_calibration
        if k_calib is None:
            return
        from tkv.runtime.calibration import apply_calibration_to_ops

        # Cross-layer KV sharing (Gemma 4 YOCO): a sharing layer stores no
        # KV of its own — it reads the TARGET (owner) layer's cache, which
        # was quantized with the OWNER's centroids/boundaries. The bundle
        # therefore has no entry for the sharing layer's own layer_idx.
        # Resolve to the target's layer_idx so calibration applies exactly
        # the codebook the shared cache was written with — the source's
        # centroids ARE the correct quantizer for the shared KV, not a
        # silent default. Mirrors the MTP/Eagle draft-head alias seam
        # (``_is_mtp_aliased``); we key off vLLM's own
        # ``kv_sharing_target_layer_name`` (the layer this module reuses)
        # rather than re-deriving Gemma's sharing pattern by hand. The
        # instance later adopts ``owner._ops`` wholesale in forward(); this
        # pre-adoption apply makes the o_proj V-fold use the owner's
        # (correct) v_R_inv instead of the default codebook.
        calib_layer_idx = inst._layer_idx
        share_target = getattr(inst, "kv_sharing_target_layer_name", None)
        if share_target is not None:
            from vllm.model_executor.models.utils import extract_layer_index

            calib_layer_idx = extract_layer_index(share_target)
            inst._is_kv_share_aliased = True
            logger.info(
                "TKV KV-sharing layer %s (layer_idx=%s) — resolving "
                "calibration to target %s (layer_idx=%d).",
                getattr(inst, "_layer_name", "?"),
                inst._layer_idx,
                share_target,
                calib_layer_idx,
            )

        result = apply_calibration_to_ops(
            k_calib,
            calib_layer_idx,
            inst._ops,
            k_bw=int(inst._k_bw),
            v_bw=int(inst._v_bw),
            head_size=inst.head_size,
            layer_name=getattr(inst, "_layer_name", None),
        )
        if result == "missing":
            # Layer was expected to have calibration but didn't. A missing
            # entry must fail loud: silently using default Lloyd centroids
            # passes per-token round-trip but degrades decode quality
            # undetectably.
            #
            # Legit non-calibrated layers (linear-attn, sliding-only,
            # GDN/SSM) never reach this path — they're hardcoded-skipped
            # by the kernel-spec dispatch and don't get a TkvAttentionImpl
            # instance. So `missing` means the bundle is incomplete for a
            # layer the runtime expects to quantize.
            raise RuntimeError(
                f"TKV: calibration store has no entry for "
                f"layer_idx={calib_layer_idx} (layer_name={getattr(inst, '_layer_name', '?')!r}, "
                f"own_layer_idx={inst._layer_idx}, "
                f"k_bw={inst._k_bw}, v_bw={inst._v_bw}, "
                f"is_mtp_aliased={getattr(inst, '_is_mtp_aliased', False)}, "
                f"is_kv_share_aliased={getattr(inst, '_is_kv_share_aliased', False)}, "
                f"kv_sharing_target={getattr(inst, 'kv_sharing_target_layer_name', None)!r}). "
                f"This layer would silently run with default Lloyd "
                f"centroids — refusing to boot. Check the calibration "
                f"bundle has an entry for this layer (or the alias "
                f"target if MTP/Eagle/KV-sharing)."
            )
        if result == "applied":
            # The bundle apply above MUTATED inst._ops (new centroids +
            # per-channel scales). A TKVCore may already exist for this
            # layer: the autotune-warm hook (``on_kv_cache_initialized``)
            # calls ``impl._get_core(device)`` for every layer BEFORE the
            # first real forward — and the vLLM profile run passes
            # ``attn_metadata=None``, so the per-layer init (and this
            # calibration apply) never ran there. ``_get_core`` eagerly
            # materialises the RotationState (CG-safety), which SNAPSHOTS
            # ``scale * s_k`` / ``v_R_inv * s_v`` from the ops at build
            # time — i.e. the IDENTITY scales. Serving then compresses
            # K/V divided by the calibrated s_c while Q-rotation /
            # output-rotation never multiply it back: every channel wrong
            # by s_c, degenerate decode. Drop the stale core so the next
            # ``_get_core()`` rebuilds every derived snapshot
            # (RotationState, CompressStoreState, wrapper centroid
            # caches) from the now-calibrated ops. Mirrors the
            # ``_rebuild_ops_and_bit_layout`` invalidation pattern.
            if getattr(inst, "_core", None) is not None:
                inst._core = None
        # result == "skip_hetero_dim" is a legit Gemma-4-style hetero-dim
        # skip (codec keeps default codebook; no ops mutation happened).
        # result == "applied" is the success path. Both fall through to
        # the o_proj fold below.
        # Per-layer o_proj fold (one-shot per instance). If the model
        # ref isn't stashed yet (load_model hasn't finished), defers —
        # on_model_loaded will catch up via fold_o_proj_for_pending_instances.
        maybe_fold_o_proj_for_instance(inst)
