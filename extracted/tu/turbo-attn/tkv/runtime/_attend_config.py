# SPDX-License-Identifier: Apache-2.0
"Configuration and environment helpers for attention dispatch."

from __future__ import annotations

from typing import Any, NamedTuple

from tkv.config import tkv_flags

_MTP_DECODE_BLOCK_M_MAX_CACHE: int | None = None


def _mtp_decode_block_m_max() -> int:
    """Verify-vs-prefill routing threshold for MTP verify chunks.

    A chunk whose ``q_len = K+1 > 1`` is treated as an MTP VERIFY block
    for every block_m at or below this threshold — it does NOT fall back
    to the Turbo prefill kernel as an ordinary chunk.

    WHICH verify kernel then serves the block is a separate decision this
    threshold does not make; read it from
    :meth:`tkv.runtime.attend.decode_attend.DecodeAttend.verify_routes_to_prefill`.
    Under ``TKV_MTP_PREFILL_SPLIT`` (default on) a verify width the
    split-K decode kernel's tensor-core verify does not win is declined by
    that kernel and served by the Turbo prefill kernel tensor-core route, on a
    full-attention layer and on a sliding-window one alike. A width at or
    under the timed crossover stays on the tensor-core verify
    (:meth:`~tkv.runtime.attend.decode_attend.DecodeAttend.keeps_verify_on_mma`),
    and a tree verify always goes to the prefill kernel. With the flag at 0 the
    split-K kernel keeps the whole band, up to its own register ceiling
    (``turbo_attn_decode.mtp_block_m_ceiling``).

    Flag ``mtp_decode_block_m_max`` (env ``TKV_MTP_DECODE_BLOCK_M_MAX``),
    default 128. The kernel's own physical block_m ceiling
    (``mtp_block_m_ceiling``, ``_MTP_BLOCK_M_HARD_MAX``) still bounds what the kernel will actually
    instantiate; this threshold only decides decode-vs-prefill routing and
    must never drop verify below the kernel ceiling onto the prefill path.
    Snapshot once (this sits on the per-step dispatch path); must be >= 1.
    """
    global _MTP_DECODE_BLOCK_M_MAX_CACHE
    if _MTP_DECODE_BLOCK_M_MAX_CACHE is None:
        from tkv.kernels.turbo_attn_decode import mtp_block_m_ceiling

        v = int(tkv_flags().mtp_decode_block_m_max)
        if v < 1:
            raise ValueError(f"TKV_MTP_DECODE_BLOCK_M_MAX must be >= 1, got {v}")
        # The routing threshold must never sit BELOW the kernel ceiling, or
        # verify shapes the kernel can run would be shoved onto the slow
        # prefill path. Lift it to the ceiling so every kernel-capable
        # verify chunk stays on the decode kernel.
        _MTP_DECODE_BLOCK_M_MAX_CACHE = max(v, int(mtp_block_m_ceiling()))
    return _MTP_DECODE_BLOCK_M_MAX_CACHE


def mtp_verify_max_block_m() -> int:
    "Return the maximum MTP verify block size this build serves."
    return _mtp_decode_block_m_max()


def _env_fuse_q_rot_default() -> bool:
    "Return whether fused query rotation is enabled by default."
    return tkv_flags().fuse_qrot


def _layer_fuse_q_rot_default(ops: Any) -> bool:
    "Resolve the fused-query-rotation default for a layer."
    from tkv.config import fuse_qrot_explicit

    if fuse_qrot_explicit():
        return tkv_flags().fuse_qrot
    f = tkv_flags()
    if f.accept_invariant or f.tile_width_invariant:
        return False
    oscar_active = (
        getattr(ops, "oscar_R_k_fwd", None) is not None
        or getattr(ops, "oscar_R_v_fwd", None) is not None
    )
    return not oscar_active


def _layer_fuse_oscar(ops: Any) -> bool:
    "Whether this layer's decode kernels fuse OSCAR rotation."
    return bool(
        getattr(ops, "oscar_R_k_fwd", None) is not None
        and getattr(ops, "oscar_R_v_fwd", None) is not None
    )


class DecodeRotationFusion(NamedTuple):
    "Compile-time rotation-fusion options for a layer's decode kernels."

    fuse_q_rot: bool
    fuse_oscar_q: bool
    fuse_oscar_out: bool


def decode_rotation_fusion(
    fuse_q_rot: bool, fuse_oscar: bool, o_proj_folded: bool
) -> DecodeRotationFusion:
    "Return the rotation-fusion options requested for a decode launch."
    return DecodeRotationFusion(
        bool(fuse_q_rot), bool(fuse_oscar), bool(fuse_oscar) and not bool(o_proj_folded)
    )


def core_decode_rotation_fusion(core: Any) -> DecodeRotationFusion:
    """:func:`decode_rotation_fusion` read off a built ``TKVCore``."""
    return decode_rotation_fusion(
        bool(getattr(core, "_fuse_q_rot", False)),
        bool(getattr(core, "_fuse_oscar", False)),
        bool(getattr(core, "_o_proj_folded", False)),
    )


def servable_decode_rotation_fusions(
    *,
    oscar_served: bool,
    o_proj_fold: bool,
    both_fuse_q_rot: bool = False,
) -> list[tuple[DecodeRotationFusion, bool]]:
    "Return the decode fusion configurations layers may request."
    from types import SimpleNamespace

    rot = object()
    no_oscar = SimpleNamespace(oscar_R_k_fwd=None, oscar_R_v_fwd=None)
    with_oscar = SimpleNamespace(oscar_R_k_fwd=rot, oscar_R_v_fwd=rot)
    states = [(with_oscar, True), (no_oscar, False)] if oscar_served else [(no_oscar, True)]
    folds = (False, True) if o_proj_fold else (False,)

    out: dict[DecodeRotationFusion, bool] = {}
    for ops, primary in states:
        fuse_oscar = _layer_fuse_oscar(ops)
        fq_default = _layer_fuse_q_rot_default(ops)
        fq_options = [fq_default, not fq_default] if both_fuse_q_rot else [fq_default]
        for fq in fq_options:
            if fq and fuse_oscar:
                # tkv.oscar.attach_to_ops refuses this pairing at calibration
                # apply, so no Core ever requests it.
                continue
            for folded in folds if fuse_oscar else (False,):
                fusion = decode_rotation_fusion(fq, fuse_oscar, folded)
                out[fusion] = out.get(fusion, False) or (primary and fq == fq_default)
    return list(out.items())
