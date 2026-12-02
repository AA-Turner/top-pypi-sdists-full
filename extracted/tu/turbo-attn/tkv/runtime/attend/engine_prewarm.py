# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Warm prefill kernels and split-demand measurements for an engine."

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from tkv.core import padded_dim
from tkv.runtime.core_features import get_alibi_slopes, get_logits_soft_cap

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PrewarmLayer:
    """One served attention layer, as the prefill kernels key it."""

    head_dim: int
    num_q_heads: int
    num_kv_heads: int
    k_bits: int
    v_bits: int
    vq_k: bool = False
    vq_v: bool = False
    sliding_window: int | None = None
    k_centroids: Any = None
    v_centroids: Any = None
    ring: Any = None  # RingLayer the layer reads, or None
    #: Logit soft-cap (0 = none) and whether the layer carries ALiBi slopes: each
    #: selects its own prefill build.
    softcap: float = 0.0
    alibi: bool = False
    #: Window ``E`` of the layer's relative bias (0 = none): its own prefill build.
    rel_bias_extent: int = 0

    @classmethod
    def from_ops(
        cls,
        ops: Any,
        *,
        head_dim: int,
        num_q_heads: int,
        num_kv_heads: int,
        k_bits: int,
        v_bits: int,
        sliding_window: int | None = None,
        ring: Any = None,
        softcap: float = 0.0,
        alibi: bool = False,
        rel_bias_extent: int = 0,
    ) -> PrewarmLayer:
        """A layer served with codec ``ops`` (its calibrated centroids)."""
        vq_k = bool(getattr(ops, "vq_mode_k", False))
        vq_v = bool(getattr(ops, "vq_mode_v", False))
        return cls(
            head_dim=int(head_dim),
            num_q_heads=int(num_q_heads),
            num_kv_heads=int(num_kv_heads),
            k_bits=int(k_bits),
            v_bits=int(v_bits),
            vq_k=vq_k,
            vq_v=vq_v,
            sliding_window=int(sliding_window) if sliding_window else None,
            k_centroids=getattr(ops, "vq_k_centroids" if vq_k else "k_centroids", None),
            v_centroids=getattr(ops, "vq_v_centroids" if vq_v else "v_centroids", None),
            ring=ring,
            softcap=float(softcap or 0.0),
            alibi=bool(alibi),
            rel_bias_extent=int(rel_bias_extent),
        )

    @classmethod
    def from_core(
        cls, core: Any, *, sliding_window: int | None = None, impl: Any = None
    ) -> PrewarmLayer:
        """The layer a :class:`~tkv.runtime.attention.TKVCore` serves; ``impl`` is
        the engine's layer impl, which carries the soft-cap and ALiBi slopes."""
        slopes = get_alibi_slopes(core, impl)
        return cls.from_ops(
            core._ops,
            head_dim=core._head_size,
            num_q_heads=core._num_heads,
            num_kv_heads=core._num_kv_heads,
            k_bits=core._k_bw,
            v_bits=core._v_bw,
            sliding_window=sliding_window,
            ring=getattr(core, "_ring", None),
            softcap=get_logits_soft_cap(core, impl),
            alibi=slopes is not None and len(slopes) > 0,
            rel_bias_extent=int(rb.extent)
            if (rb := getattr(impl, "_rel_bias", None)) is not None
            else 0,
        )

    def kernel_key(self) -> tuple:
        "Return the prefill kernel grouping key."
        ring_w = None if self.ring is None else int(self.ring.ring.w)
        return (
            self.head_dim,
            self.num_q_heads,
            self.num_kv_heads,
            self.k_bits,
            self.v_bits,
            self.vq_k,
            self.vq_v,
            ring_w,
        ) + (
            (("softcap", self.softcap),) * bool(self.softcap)
            + (("alibi",),) * self.alibi
            + (("relbias", self.rel_bias_extent),) * bool(self.rel_bias_extent)
        )


def prewarm_engine_prefill(
    layers: Iterable[PrewarmLayer],
    *,
    device: Any,
    page_size: int,
    dtype: Any,
    max_num_seqs: int,
    max_num_batched_tokens: int,
    max_model_len: int,
    mtp_block_m: int | None = None,
    engine: str = "",
) -> dict:
    "Warm the prefill kernels and split measurements reachable by these layers."
    from tkv.runtime.attend.prewarm import prewarm_prefill_kernels
    from tkv.runtime.attend.turbo_prefill_paged_loader import _turbo_attn_int8_requested

    groups: dict[tuple, list[PrewarmLayer]] = {}
    for layer in layers:
        groups.setdefault(layer.kernel_key(), []).append(layer)
    out: dict = {"kernels": {}, "split_demand": {}}
    mtp = int(mtp_block_m) if mtp_block_m and int(mtp_block_m) > 1 else None
    for key, members in groups.items():
        rep = members[0]
        windows = tuple(sorted({m.sliding_window for m in members}, key=lambda w: w or 0))
        try:
            out["kernels"][key] = prewarm_prefill_kernels(
                device=device,
                head_dim=rep.head_dim,
                num_q_heads=rep.num_q_heads,
                num_kv_heads=rep.num_kv_heads,
                page_size=int(page_size),
                dtype=dtype,
                k_bit_width=rep.k_bits,
                v_bit_width=rep.v_bits,
                k_centroids=rep.k_centroids,
                v_centroids=rep.v_centroids,
                sliding_windows=windows,
                vq_mode_k=rep.vq_k,
                vq_mode_v=rep.vq_v,
                mtp_block_m=mtp,
                mtp_num_seqs=tuple(range(1, int(max_num_seqs) + 1)) if mtp else (),
                ring=rep.ring,
                softcap=rep.softcap,
                alibi=rep.alibi,
                rel_bias_extent=rep.rel_bias_extent,
            )
        except Exception as e:  # noqa: BLE001 - a warm must never break a servable boot
            logger.warning("TKV prefill prewarm (%s) %s failed: %s", engine, key, e)
            out["kernels"][key] = e
    if _turbo_attn_int8_requested():
        from tkv.kernels.cuda.prefill.split_demand import prefill_split_demand

        # The int8 route keys on the stored width, not the model's.
        geometries = {(k[1], k[2], padded_dim(k[0]), k[3], k[4]) for k in groups}
        for hq, hkv, d, kb, vb in sorted(geometries):
            try:
                out["split_demand"][(hq, hkv, d, kb, vb)] = prefill_split_demand(
                    max_num_batched_tokens=int(max_num_batched_tokens),
                    max_model_len=int(max_model_len),
                    max_num_seqs=int(max_num_seqs),
                    num_q_heads=hq,
                    num_kv_heads=hkv,
                    head_dim=d,
                    k_bit_width=kb,
                    v_bit_width=vb,
                    device=device,
                )
            except Exception as e:  # noqa: BLE001
                logger.warning(
                    "TKV int8 prefill split warm (%s) H_q=%d H_kv=%d D=%d K%dV%d failed: %s",
                    engine,
                    hq,
                    hkv,
                    d,
                    kb,
                    vb,
                    e,
                )
                out["split_demand"][(hq, hkv, d, kb, vb)] = e
    compiled = sum(
        len(getattr(r, "compiled", ()) or ()) for r in out["kernels"].values() if r is not None
    )
    logger.info(
        "TKV prefill prewarm (%s): %d kernel group(s), %d variant(s) compiled; int8 split "
        "chooser measured for %d geometry(ies).",
        engine,
        len(groups),
        compiled,
        len(out["split_demand"]),
    )
    return out


def int8_prefill_requested() -> bool:
    "Return whether the int8 prefill route is requested."
    from tkv.runtime.attend.turbo_prefill_paged_loader import _turbo_attn_int8_requested

    return _turbo_attn_int8_requested()


def bound_autotune_to_deployment(*, max_batch: int, max_context: int, engine: str = "") -> None:
    "Limit decode autotuning to the deployment's batch and context bounds."
    import os

    from tkv.config import tkv_flags

    flags = tkv_flags()
    wrote = []
    if int(flags.autotune_max_batch or 0) <= 0 and int(max_batch) > 0:
        os.environ.update(TKV_AUTOTUNE_MAX_BATCH=str(int(max_batch)))
        wrote.append(f"TKV_AUTOTUNE_MAX_BATCH={int(max_batch)}")
    if int(flags.autotune_max_context or 0) <= 0 and int(max_context) > 0:
        os.environ.update(TKV_AUTOTUNE_MAX_CONTEXT=str(int(max_context)))
        wrote.append(f"TKV_AUTOTUNE_MAX_CONTEXT={int(max_context)}")
    if wrote:
        logger.info(
            "TKV decode autotune (%s) bounded to the deployment: %s", engine, " ".join(wrote)
        )


__all__ = [
    "PrewarmLayer",
    "bound_autotune_to_deployment",
    "int8_prefill_requested",
    "prewarm_engine_prefill",
]
