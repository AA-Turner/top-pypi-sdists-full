# SPDX-License-Identifier: Apache-2.0
"Precompile kernels and build tuning cores for serving variants."

from __future__ import annotations

import logging
from types import SimpleNamespace

from tkv.config import tkv_flags
from tkv.core import padded_dim
from tkv.errors import TkvKernelError
from tkv.runtime._autotune_ring import ring_window, tuning_ring_layer

logger = logging.getLogger(__name__)


class WarmCompileError(TkvKernelError, RuntimeError):
    "A production-reachable kernel variant failed to precompile."

    def __init__(self, msg: str, *, k_bw: int, v_bw: int, transient: bool):
        super().__init__(msg)
        self.k_bw = k_bw
        self.v_bw = v_bw
        self.transient = transient


#: Substrings that mark a compile failure as resource exhaustion rather than a
#: structural defect. Matched against ``"<ExcType>: <msg>"`` lower-cased. nvcc
#: reaped by the host OOM killer surfaces as a non-zero subprocess exit whose
#: output carries one of these; a genuinely unbuildable variant does not.
_TRANSIENT_COMPILE_MARKERS = (
    "out of memory",
    "cannot allocate memory",
    "no space left on device",
    "resource temporarily unavailable",
    "cannot fork",
    "killed",
)


def _is_transient_compile_failure(exc: BaseException) -> bool:
    """True when ``exc`` looks like resource exhaustion, not a broken variant."""
    text = f"{type(exc).__name__}: {exc}".lower()
    return any(marker in text for marker in _TRANSIENT_COMPILE_MARKERS)


def _combo_label(spec, bits: tuple[int, int]) -> str:
    """Name one ``(k_bw, v_bw)`` combo by the resolved serving shape."""
    gqa = int(spec.num_heads) // max(1, int(spec.num_kv_heads))
    return (
        f"K{bits[0]}/V{bits[1]} (head_dim={int(spec.head_size)}, "
        f"kv_heads={int(spec.num_kv_heads)}, q_heads={int(spec.num_heads)}, gqa={gqa})"
    )


def _fail_fix_hint(transient: bool) -> str:
    """Operator action for a warm-path failure, by classification."""
    if transient:
        return (
            "re-run the boot — nvcc/CUDA hit resource exhaustion (host RAM, VRAM or "
            "disk), which a retry can clear. If it repeats, it is not transient: cut "
            "variant build parallelism (TKV_BAKE_JOBS=1 forces one compile at a time; "
            "each concurrent worker peaks around 3.5 GiB of nvcc resident set) or free "
            "host RAM."
        )
    return (
        "fix the build/config — the variant is named by the RESOLVED serving shape, "
        "so a structural failure means the kernel serving will request cannot be "
        "built here (unsupported shape/bit combo, missing nvcc, or a kernel-source "
        "bug). A retry will not clear it."
    )


def _compile_fail_msg(label: str, exc: BaseException, *, transient: bool, detail: str) -> str:
    """Message for a failed ``compile_decode_and_cs`` on a reachable combo."""
    return (
        f"warm_autotune_layers: kernel pre-compile FAILED for {label} {detail} — "
        f"{'TRANSIENT' if transient else 'STRUCTURAL'}: {type(exc).__name__}: {exc}\n"
        f"This variant is production-reachable: compile_decode_and_cs builds only what "
        f"serving requests, so deferring it to the first request JITs it ON THE HOT PATH "
        f"— a multi-second stall on a live request, and a deadlock when the request is "
        f"under CUDA-graph capture. Refusing to boot rather than serving silently-slow.\n"
        f"Fix: {_fail_fix_hint(transient)}"
    )


def _core_fail_msg(label: str, exc: BaseException, *, transient: bool) -> str:
    "Build-failure message for a tuning core."
    return (
        f"warm_autotune_layers: tuning-Core build FAILED for {label} — "
        f"{'TRANSIENT' if transient else 'STRUCTURAL'}: {type(exc).__name__}: {exc}\n"
        f"Without this Core the fingerprint is never swept, and the context-blind "
        f"_static_splits_heuristic is frozen into the captured decode graph for the LIFE "
        f"of the process — a permanent throughput loss invisible to the API caller. "
        f"Refusing to boot rather than serving silently-slow.\n"
        f"Fix: {_fail_fix_hint(transient)}"
    )


def _build_tuning_core(spec, bits: tuple[int, int], device):
    "Build a tuning core and decode wrapper for one combo."
    from tkv.runtime.attend.decode_attend import DecodeAttend
    from tkv.runtime.attention import TKVCore

    d_pad = padded_dim(spec.head_size)
    try:
        stub = SimpleNamespace(
            _layer_name=f"warmtune.k{bits[0]}v{bits[1]}",
            _layer_idx=-1,
            alibi_slopes=None,
            logits_soft_cap=None,
        )
        wrapper = DecodeAttend(stub)
        core = TKVCore(
            ops=spec.ops,
            head_size=spec.head_size,
            num_kv_heads=spec.num_kv_heads,
            num_heads=spec.num_heads,
            k_bits=bits[0],
            v_bits=bits[1],
            layout_offsets=spec.layout_offsets,
            decode_attend=wrapper,
            device=device,
            d_pad=d_pad,
            # The standard softmax scale (1/sqrt(head_size)). The autotune
            # table fingerprint is scale-INDEPENDENT (see
            # _autotune_fingerprint), so any valid scale yields the table
            # production reuses. We set it here so the throwaway tuning Core
            # can finalize a rotation state below — without which
            # _time_decode_call cannot resolve q_prescale() and silently
            # falls back to probing/timing the fuse_q_rot=False kernel
            # variant, while production (fuse_qrot default-ON) and the
            # compile_decode_and_cs pre-compile both use fuse_q_rot=True.
            # That mismatch (1) wastes the fq1 pre-compile, (2) JIT-compiles
            # a SECOND full set of fq0 splitk variants serially during the
            # sweep, stalling the boot, and (3) tunes the table against the
            # wrong kernel. A real per-layer
            # scale lives on the serving Core; it does not change the table.
            scale=(1.0 / (spec.head_size**0.5)) if spec.head_size > 0 else 1.0,
        )
        # Before anything reads the fusion axes: the rotation warmup, the
        # pre-compile and the fingerprint all key on it.
        core._o_proj_folded = bool(getattr(spec, "o_proj_folded", False))
        # The slot layout the served cache holds, as an attend binds it: a
        # page-tail cache handed over with row-layout offsets would sweep a
        # loader whose code rows the tensor-core body refuses (vLLM's caches
        # at a block size that is a multiple of 16), and the table would be
        # SIMT-only. A no-op for offsets that already match the cache.
        bind = getattr(core, "_bind_cache_layout", None)
        if bind is not None:
            bind(spec.kv_cache)
        ring = tuning_ring_layer(
            getattr(spec, "ring", None), spec.num_kv_heads, spec.head_size, device
        )
        if ring is not None:
            core.attach_ring(ring)
        wrapper._ensure_init(device)
    except Exception as e:
        transient = _is_transient_compile_failure(e)
        raise WarmCompileError(
            _core_fail_msg(_combo_label(spec, bits), e, transient=transient),
            k_bw=bits[0],
            v_bw=bits[1],
            transient=transient,
        ) from e
    return wrapper, core


def _warm_rotation_state(core, bits: tuple[int, int], device) -> None:
    "Warm the tuning core's rotation state before the sweep."
    if not bool(getattr(core, "_fuse_q_rot", False) or getattr(core, "_fuse_oscar", False)):
        return
    try:
        import torch

        core._build_rotation_state(device)
        # Materialize the fp32 prescale once so the sweep's q_prescale() is a
        # cache hit (and surfaces any bind error here, not mid-sweep).
        if core._fuse_q_rot:
            core._rotation_state.q_prescale()
        if core._fuse_oscar:
            core._rotation_state.oscar_q_matrix(torch.bfloat16)
            if not core._o_proj_folded:
                core._rotation_state.oscar_output_matrix(torch.bfloat16)
    except Exception as e:
        logger.warning(
            "warm_autotune_layers: rotation-state warmup skipped (K%s/V%s); "
            "sweep will probe fuse_q_rot=False, matching what the runtime will "
            "then request: %s",
            bits[0],
            bits[1],
            e,
        )


def _compile_combo_or_raise(
    core, spec, bits: tuple[int, int], *, mtp_block_ms, decode_cells=None
) -> int:
    "Compile decode and compress-store kernels for a serving combo."
    from tkv.kernels.bake_grid import compile_decode_and_cs
    from tkv.runtime._attend_config import core_decode_rotation_fusion

    # Compile ONLY the variants this layer actually serves:
    #  - SWA range kernel only for sliding-window layers
    #    (sw>0; Qwen3.5 full-attn = 0 → skipped).
    #  - LSE-emitting decode only when partial results are merged
    #    (spec-decode / chunked-prefill); off by default.
    # Keeps a plain full-attention smart-mix boot to the minimal
    # rngfull/lse0/tiles set instead of the full cross-product.
    sw = int(getattr(core, "_sliding_window", 0) or 0)
    # Each side's codec family is part of the .so name (_vqk1/_vqv1), so it
    # is read from the layer's REAL codec — the same attribute the decode
    # and compress-store call sites dispatch on. Omitting it bakes scalar
    # kernels a vq2 layer never loads and leaves the variant it does load
    # to be compiled incidentally by the sweep below, or on the hot path.
    vq_k = bool(getattr(spec.ops, "vq_mode_k", False))
    vq_v = bool(getattr(spec.ops, "vq_mode_v", False))
    vq_tag = f", vq=k{int(vq_k)}v{int(vq_v)}" if (vq_k or vq_v) else ""
    detail = (
        f"[swa={'on' if sw > 0 else 'off'}, "
        f"mtp_block_m={list(mtp_block_ms or ()) or 'none'}{vq_tag}"
        f"{', ring=on' if ring_window(core) is not None else ''}]"
    )

    def _compile() -> int:
        return compile_decode_and_cs(
            spec.head_size,
            spec.num_kv_heads,
            spec.num_heads,
            bits[0],
            bits[1],
            **core_decode_rotation_fusion(core)._asdict(),
            k_nc=tkv_flags().k_nc,
            include_swa=sw > 0,
            # Speculative-verify fused kernel at the serving tile
            # width(s); no-op when the caller passes None.
            mtp_block_ms=mtp_block_ms,
            vq_mode_k=vq_k,
            vq_mode_v=vq_v,
            ring=ring_window(core) is not None,
            decode_cells=decode_cells,
        )

    try:
        return _compile()
    except Exception as e:
        transient = _is_transient_compile_failure(e)
        if not transient:
            raise WarmCompileError(
                _compile_fail_msg(_combo_label(spec, bits), e, transient=False, detail=detail),
                k_bw=bits[0],
                v_bw=bits[1],
                transient=False,
            ) from e
        logger.warning(
            "warm_autotune_layers: kernel pre-compile hit resource exhaustion for "
            "%s %s (%s: %s) — retrying ONCE before failing the boot.",
            _combo_label(spec, bits),
            detail,
            type(e).__name__,
            e,
        )
    try:
        return _compile()
    except Exception as e:
        raise WarmCompileError(
            _compile_fail_msg(
                _combo_label(spec, bits),
                e,
                transient=_is_transient_compile_failure(e),
                detail=f"{detail} (failed twice; retried once)",
            ),
            k_bw=bits[0],
            v_bw=bits[1],
            transient=_is_transient_compile_failure(e),
        ) from e
