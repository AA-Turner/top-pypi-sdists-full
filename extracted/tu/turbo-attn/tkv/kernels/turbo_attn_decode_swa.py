# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Sliding-window-aware split-K decode wrapper."

from __future__ import annotations

import torch

from tkv.config import tkv_flags
from tkv.errors import UnsupportedFeatureError
from tkv.kernels._jit_common import (
    ensure_cuda_home,
)
from tkv.kernels._splitk_call_args import (
    UnifiedSplitKCodecLaunchArgs,
    UnifiedSplitKCompileArgs,
)
from tkv.kernels._swa_direct_gate import (  # noqa: F401 -- the key's part is re-exported
    swa_direct_fingerprint_fields,
    swa_direct_served,
)
from tkv.kernels._turbo_attn_decode_common import (
    prepare_alibi_slopes,
    prepare_attn_sink,
    prepare_q_prescale,
    resolve_vec_size,
    validate_lse_out,
    validate_softcap,
)
from tkv.kernels.loaders import DecodeLoader
from tkv.kernels.loaders.registry import decode_format_for
from tkv.kernels.reduce_epilogue import ReduceEpilogue, epilogue_operands, finish_epilogue
from tkv.kernels.turbo_attn_decode import (
    _RANGE_SWA,
    _VEC_DEQUANT_ENABLED,
    DEFAULT_TILE_TOKENS,
    _capability_cached,
    _get_unified_splitk_module,
    _require_tkv_load_alignment,
    accept_invariant_decode_hpw,
    accept_invariant_pins,
    decode_ring_build,
    swa_decode_variant_flags,
)
from tkv.rel_bias import RelBias, prepare_rel_bias, rel_bias_form, require_rel_bias_alone

ensure_cuda_home()


def tq_swa_splitk_batch_decode(
    q: torch.Tensor,
    *,
    loader: DecodeLoader,
    sliding_window: int,
    num_splits: int = 4,
    out: torch.Tensor | None = None,
    lse_out: torch.Tensor | None = None,
    attn_sink: torch.Tensor | None = None,
    # Fused Q-rotation prologue variant.
    fuse_q_rot: bool = False,
    # Per-layer fp32 prescale (scale * s_k); REQUIRED when
    # fuse_q_rot=True. Length must equal head_dim. Passed by pointer to
    # the kernel — each layer's launch reads its OWN prescale (no shared
    # ``__constant__`` bank).
    q_prescale: torch.Tensor | None = None,
    oscar_q: torch.Tensor | None = None,
    oscar_out: torch.Tensor | None = None,
    # Cooperative-tile token count, the autotune pick (for the
    # tensor-core body, warps per CTA: see ``tq_decode_mma_warps``).
    tile_tokens: int = DEFAULT_TILE_TOKENS,
    # Autotuned __launch_bounds__ minBlocks hint; None resolves to
    # :data:`~tkv.kernels.turbo_attn_decode.LEGACY_MIN_BLOCKS_PER_SM`, the
    # sliding-window default. Occupancy only, never numerics.
    min_blocks_per_sm: int | None = None,
    # Autotuned query heads per warp; ``DECODE_HPW_MMA`` is the tensor-core
    # body, None the SIMT body (see :func:`resolve_decode_hpw`).
    hpw: int | None = None,
    # Hierarchical phase-2 reduce group count, mirroring
    # :func:`tkv.kernels.turbo_attn_decode.tq_splitk_batch_decode`. SWA
    # rows share the same compiled kernel and its ``reduce_groups``
    # argument, so this must be threaded through even though SWA's own
    # autotune ladder does not vary it (1 = a single reduce group, i.e.
    # one flat phase-2 pass over every split).
    reduce_groups: int = 1,
    # Attention logit soft-cap (``cap * tanh(s / cap)`` on every score, 0 = off)
    # and per-query-head ALiBi slopes (fp32, ``(num_qo_heads,)``; ``slope *
    # (k_pos - q_pos)`` added to every score). Build parameters of the kernel;
    # neither moves a plain call's module.
    softcap: float = 0.0,
    alibi_slopes: torch.Tensor | None = None,
    # Additive low-rank relative bias (tkv.rel_bias.RelBias), exclusive with the other two.
    rel_bias: RelBias | None = None,
    # The value rotation and gate to fold into the split reduce (tkv.kernels.reduce_epilogue); the call sets
    # ``.fused``.
    reduce_epilogue: ReduceEpilogue | None = None,
    # The step's longest context. It only picks the build (tkv.kernels._swa_direct_gate); a
    # caller that does not say it gets the build that serves every context.
    max_seq_len: int | None = None,
) -> torch.Tensor:
    "Decode a batch of single-token queries with sliding-window split-K attention."
    # A format without the ``swa`` role has no sliding-window wrapper; the
    # registry says so by name. An externally registered one brings its own.
    fmt = decode_format_for(loader, "swa", "tq_swa_splitk_batch_decode")
    if not fmt.builtin:
        if softcap or alibi_slopes is not None or rel_bias is not None:
            raise UnsupportedFeatureError(
                f"TKV: the {loader.loader_name!r} decode format's kernel applies no attention "
                "logit soft-capping, ALiBi or relative bias, and takes no per-token sink; "
                "only the built-in tkv and bypass decode loaders do."
            )
        return fmt.launch["swa"](
            q,
            loader=loader,
            sliding_window=sliding_window,
            num_splits=num_splits,
            out=out,
            lse_out=lse_out,
            attn_sink=attn_sink,
            fuse_q_rot=fuse_q_rot,
            q_prescale=q_prescale,
            tile_tokens=tile_tokens,
            min_blocks_per_sm=min_blocks_per_sm,
        )

    # TKV_ACCEPT_INVARIANT: the same pins the full-attention wrapper applies
    # (single partition, one tile, the verify's body), so a sliding-window
    # layer's decode and its pinned verify group the fp32 reduction alike.
    # They override the autotune pick and the caller's arguments.
    pins = accept_invariant_pins()
    if pins is not None:
        num_splits = pins.num_splits
        tile_tokens = pins.tile_tokens
        hpw = accept_invariant_decode_hpw()
    elif tkv_flags().tile_width_invariant:
        # The verify's body, as under the pins (see tq_splitk_batch_decode).
        hpw = accept_invariant_decode_hpw()

    num_qo_heads = q.shape[1]
    head_dim = q.shape[2]
    gqa_ratio = num_qo_heads // loader.num_kv_heads
    vec_size = resolve_vec_size(head_dim, "tq_swa_splitk_batch_decode")
    _require_tkv_load_alignment(loader, vec_size, "tq_swa_splitk_batch_decode")

    emit_lse = validate_lse_out(lse_out, (q.shape[0], num_qo_heads))
    sink_t = prepare_attn_sink(attn_sink, num_qo_heads, q, num_tokens=q.shape[0])
    softcap = validate_softcap(softcap, "tq_swa_splitk_batch_decode")
    alibi_t = prepare_alibi_slopes(alibi_slopes, num_qo_heads, q)
    rb_t = prepare_rel_bias(
        rel_bias,
        num_tokens=q.shape[0],
        num_qo_heads=num_qo_heads,
        device=q.device,
        fn_name="tq_swa_splitk_batch_decode",
        allow_logits=True,
    )
    require_rel_bias_alone(rb_t, softcap, alibi_t, "tq_swa_splitk_batch_decode")
    prescale_t = prepare_q_prescale(q_prescale, head_dim, fuse_q_rot, "tq_swa_splitk_batch_decode")
    if fuse_q_rot and oscar_q is not None:
        raise ValueError("fuse_q_rot and oscar_q are mutually exclusive")

    # Unified template-policy kernel under ``TQ_RANGE_POLICY=1``. The
    # call shape passes centroids + per-token offsets, plus the
    # ``aging_*``/``w_track`` aging hooks which we pass as no-ops here
    # (SWA layers don't emit aging scores). One .so per
    # (gqa, vec, K_BW, V_BW, emit_lse, fuse_q_rot, range=swa).
    #
    # Both this call and `tq_splitk_batch_decode`'s TkvDecodeLoader branch
    # build a UnifiedSplitKCompileArgs / UnifiedSplitKCodecLaunchArgs pair
    # for the SAME kernel entry point -- routing through the shared
    # dataclasses, rather than re-listing the compile kwargs and the long
    # positional launch tuple here by hand, is what keeps the two call
    # sites from drifting apart when an argument is added.
    _swa_sh, _swa_rc, _swa_pf = swa_decode_variant_flags()
    ring = decode_ring_build(loader)
    swa_direct = fmt.codec and swa_direct_served(
        num_kv_heads=loader.num_kv_heads,
        batch=q.shape[0],
        sliding_window=sliding_window,
        ring_window=int(loader.ring_w) if ring else 0,
        max_seq_len=max_seq_len,
        capability=_capability_cached(q.device) if q.is_cuda else None,
        gqa_ratio=gqa_ratio,
        vec_size=vec_size,
        k_bit_width=loader.k_bw,
        v_bit_width=loader.v_bw,
        vq_mode_k=bool(loader.vq_mode_k),
        vq_mode_v=bool(loader.vq_mode_v),
        ring=ring,
        fuse_q_rot=fuse_q_rot,
        fuse_oscar_q=oscar_q is not None,
        fuse_oscar_out=oscar_out is not None,
        tile_tokens=int(tile_tokens),
        hpw=hpw,
        softcap=softcap,
        alibi=alibi_t is not None,
        relbias=rel_bias_form(rb_t),
        logical_head_dim=head_dim,
    )
    compile_args = UnifiedSplitKCompileArgs(
        gqa_ratio=gqa_ratio,
        ring=ring,
        vec_size=vec_size,
        k_bit_width=loader.k_bw,
        v_bit_width=loader.v_bw,
        range_policy=_RANGE_SWA,
        emit_aging_scores=False,
        emit_lse=emit_lse,
        fuse_q_rot=fuse_q_rot,
        fuse_oscar_q=oscar_q is not None,
        fuse_oscar_out=oscar_out is not None,
        smem_half=_swa_sh,
        reduce_nchunk=_swa_rc,
        prefetch=_swa_pf,
        tile_tokens=int(tile_tokens),
        min_blocks_per_sm=min_blocks_per_sm,
        hpw=hpw,
        # The loader's centroids buffer IS the group-2 codebook on a vq2
        # side; a module compiled for the scalar table reads it as one.
        vq_mode_k=bool(loader.vq_mode_k),
        vq_mode_v=bool(loader.vq_mode_v),
        # An exact head runs at its lane width with this logical width.
        logical_head_dim=head_dim,
        softcap=softcap,
        alibi=alibi_t is not None,
        relbias=rel_bias_form(rb_t),
        swa_direct=swa_direct,
    )
    mod = _get_unified_splitk_module(
        *compile_args.positional(), **compile_args.as_get_module_kwargs()
    )
    launch_args = UnifiedSplitKCodecLaunchArgs(
        loader=loader,
        num_splits=num_splits,
        out=out,
        sliding_window=sliding_window,
        # SWA layers do not emit aging-window scores.
        aging_scores_out=None,
        aging_window_start=0,
        w_track=0,
        lse_out=lse_out,
        sink_t=sink_t,
        prescale_t=prescale_t,
        vec_dequant=_VEC_DEQUANT_ENABLED,
        oscar_q_t=oscar_q,
        oscar_out_t=oscar_out,
        reduce_groups=reduce_groups,
        alibi_t=alibi_t,
        rb_t=rb_t,
        **epilogue_operands(reduce_epilogue),
    )
    return finish_epilogue(
        mod, reduce_epilogue, mod.tq_decode_unified_splitk(*launch_args.call_args(q.contiguous()))
    )
