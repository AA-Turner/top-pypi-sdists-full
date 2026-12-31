# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Compile the prefill kernel variants reachable by a deployment at boot."""

from __future__ import annotations

import logging
import time
from collections.abc import Sequence
from dataclasses import dataclass, field

import torch

from tkv.core import padded_dim
from tkv.rel_bias import REL_BIAS_RANK, RelBias, from_logits, synthetic_rel_bias

logger = logging.getLogger(__name__)

#: Non-asym probe extent. Only has to exceed a couple of tiles so the
#: kernel's mask/tile code is exercised; the key does not carry it.
_PROBE_S = 512

#: Asym-long probe: must satisfy BOTH ``S_kv >= 4*S_q`` and
#: ``S_kv >= _ASYM_LONG_MIN_KV`` (16384) to flip ``_is_asym_long``, which
#: is a tile-selection axis of the kernel-cache key. Asym-long
#: (``S_kv >> S_q``) takes the zero-copy varlen path, so this probe warms
#: the VARLEN asym kernel.
_PROBE_ASYM_S_Q = 256
_PROBE_ASYM_S_KV = 16384


@dataclass
class PrewarmReport:
    """What :func:`prewarm_prefill_kernels` compiled, and what it cost."""

    #: Kernel-cache keys already present when the prewarm started.
    preexisting: list[tuple] = field(default_factory=list)
    #: Keys this prewarm added (i.e. kernels it actually compiled).
    compiled: list[tuple] = field(default_factory=list)
    #: ``(label, seconds)`` per driven variant, compile time included.
    variants: list[tuple[str, float]] = field(default_factory=list)
    #: Variants that raised, as ``(label, repr(exc))``. Non-fatal: a
    #: variant the deployment cannot actually reach (an unsupported
    #: width, a window the model does not use) must not break boot.
    skipped: list[tuple[str, str]] = field(default_factory=list)
    elapsed_s: float = 0.0

    @property
    def num_compiled(self) -> int:
        return len(self.compiled)


def _pages_for(s_kv: int, page_size: int) -> int:
    return (s_kv + page_size - 1) // page_size


def _codec_probe_tensors(
    *,
    device: torch.device,
    dtype: torch.dtype,
    head_dim: int,
    num_q_heads: int,
    num_kv_heads: int,
    page_size: int,
    k_bit_width: int,
    v_bit_width: int,
    s_q: int,
    s_kv: int,
    batch: int,
):
    "Create zero-filled synthetic paged-codec prefill inputs."
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    k_pd = (head_dim * k_bit_width + 7) // 8
    v_pd = (head_dim * v_bit_width + 7) // 8
    layout = fused_cs_layout(
        num_kv_heads=num_kv_heads, k_packed_dim=k_pd, v_packed_dim=v_pd, page_size=page_size
    )
    total_bytes = int(layout["total_bytes"])

    pages_per_seq = _pages_for(s_kv, page_size)
    num_pages = pages_per_seq * batch
    kv_cache = torch.zeros(num_pages, page_size, total_bytes, dtype=torch.uint8, device=device)
    block_table = (
        torch.arange(num_pages, dtype=torch.int32, device=device)
        .reshape(batch, pages_per_seq)
        .contiguous()
    )
    seq_lens = torch.full((batch,), s_kv, dtype=torch.int32, device=device)
    cu_seqlens_q = torch.arange(0, (batch + 1) * s_q, s_q, dtype=torch.int32, device=device)
    q = torch.zeros(s_q * batch, num_q_heads, head_dim, dtype=dtype, device=device)
    return dict(
        q=q,
        kv_cache=kv_cache,
        seq_lens=seq_lens,
        block_table=block_table,
        cu_seqlens_q=cu_seqlens_q,
        k_packed_dim=k_pd,
        v_packed_dim=v_pd,
        total_bytes=total_bytes,
    )


def _fresh_diagonal_args(
    *,
    device: torch.device,
    dtype: torch.dtype,
    head_dim: int,
    num_kv_heads: int,
    s_q: int,
    s_kv: int,
    batch: int,
):
    "Create fresh-input tensors for hybrid prefill."
    cached = max(0, s_kv - s_q)
    fresh_key = torch.zeros(s_q * batch, num_kv_heads, head_dim, dtype=dtype, device=device)
    fresh_value = torch.zeros_like(fresh_key)
    fresh_cached_len = torch.full((batch,), cached, dtype=torch.int32, device=device)
    fresh_off = (
        torch.arange(0, batch * s_q, s_q, dtype=torch.int32, device=device) - int(cached)
    ).to(torch.int32)
    return dict(
        fresh_key=fresh_key,
        fresh_value=fresh_value,
        fresh_cached_len=fresh_cached_len,
        fresh_off=fresh_off,
    )


def probe_codebook(bit_width: int, vq_mode: bool) -> torch.Tensor:
    "Return a codebook for one codec side's warmup."
    from tkv._codebooks import get_codebook

    scalar = get_codebook(bit_width).float()
    if not vq_mode:
        return scalar
    from tkv.core import check_vq2_bit_width

    check_vq2_bit_width(True, bit_width, "probe")
    n = scalar.numel()
    return torch.stack((scalar.repeat_interleave(n), scalar.repeat(n)), dim=1)


#: The name the existing kernel tests import (tests/data/private_import_allowlist.json).
_probe_codebook = probe_codebook


def prewarm_prefill_kernels(
    *,
    device: torch.device | str,
    head_dim: int,
    num_q_heads: int,
    num_kv_heads: int,
    page_size: int,
    dtype: torch.dtype = torch.bfloat16,
    k_bit_width: int | None = None,
    v_bit_width: int | None = None,
    k_centroids: torch.Tensor | None = None,
    v_centroids: torch.Tensor | None = None,
    sliding_windows: tuple[int | None, ...] = (None,),
    causal: bool = True,
    include_codec: bool = True,
    include_bypass: bool = False,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    mtp_block_m: int | None = None,
    mtp_num_seqs: Sequence[int] = (),
    ring=None,
    softcap: float = 0.0,
    alibi: bool = False,
    rel_bias_extent: int = 0,
) -> PrewarmReport:
    "Compile reachable prefill kernels for the served configuration.\n\nSpecify the attention windows and route options used in service. Set codec widths when including codec routes; set MTP parameters to warm verify variants. Variant failures are recorded rather than raised."
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import (
        kernel_cache_keys,
        refresh_env_cache,
    )

    device = torch.device(device)
    # The codec stores, and its kernels read, ``padded_dim(head_dim)`` lanes; the
    # bypass kernels read the model's exact width.
    codec_head_dim = padded_dim(head_dim)
    t_start = time.perf_counter()
    score_mods: dict = {}
    if softcap:
        score_mods["softcap"] = float(softcap)
    if alibi:
        score_mods["alibi_slopes"] = torch.ones(num_q_heads, dtype=torch.float32, device=device)
    if rel_bias_extent:
        # A one-token stand-in: every probe launch takes a bias of its own token count (_probe_mods).
        score_mods["rel_bias"] = RelBias(
            torch.zeros(1, num_q_heads, REL_BIAS_RANK, device=device),
            torch.zeros(REL_BIAS_RANK, int(rel_bias_extent), device=device),
            int(rel_bias_extent),
        )

    # The route a call takes is chosen inside the kernels, after the caller has filled the bias, so a
    # relative-bias deployment warms every variant with the factors form and with the per-distance logits
    # form (an int8 build of its own; the CuTe kernel serves both from one compile).
    logits_mods = (
        {
            **score_mods,
            "rel_bias": from_logits(
                score_mods["rel_bias"].factors.new_zeros(1, num_q_heads, rel_bias_extent)
            ),
        }
        if rel_bias_extent
        else None
    )

    def drive(report, label, fn, **kw):
        _drive(report, label, fn, **({"score_mods": score_mods} if score_mods else {}), **kw)
        if logits_mods is not None:
            _drive(report, f"{label}/rel-logits", fn, score_mods=logits_mods, **kw)

    # The dispatcher snapshots its TKV_* flags at import; re-read them
    # here so the variants below are keyed exactly as the serving process
    # (same ``tkv_flags()`` read) will key its own dispatches.
    refresh_env_cache()
    report = PrewarmReport(preexisting=kernel_cache_keys())
    before = set(report.preexisting)

    if include_codec:
        if k_bit_width is None or v_bit_width is None:
            raise ValueError(
                "prewarm_prefill_kernels: include_codec=True requires k_bit_width and "
                "v_bit_width (the served TKV codec widths). Pass include_codec=False for "
                "a bf16/fp16 (bypass) deployment."
            )
        if k_centroids is None:
            k_centroids = probe_codebook(k_bit_width, vq_mode_k)
        if v_centroids is None:
            v_centroids = probe_codebook(v_bit_width, vq_mode_v)
        k_centroids = k_centroids.to(device).contiguous().float()
        v_centroids = v_centroids.to(device).contiguous().float()

    if include_codec:
        warm_served_int8_builds(
            report,
            device=device,
            dtype=dtype,
            head_dim=codec_head_dim,
            k_bit_width=k_bit_width,
            v_bit_width=v_bit_width,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
            ring=ring is not None,
            verify=bool(mtp_block_m and int(mtp_block_m) > 1),
            softcap=bool(softcap),
            alibi=alibi,
            relbias=bool(rel_bias_extent),
        )

    for window in sliding_windows:
        wsl = (int(window) - 1) if window else None
        wsr = 0 if window else None
        wtag = "global" if not window else f"sw{int(window)}"

        if include_codec:
            # One route: the loader dispatches every codec prefill down
            # the varlen paged path, so there is no second route to warm.
            for route in ("varlen",):
                for hybrid in (False, True):
                    for asym in (False, True):
                        vtag = (
                            ""
                            if not (vq_mode_k or vq_mode_v)
                            else f"/vq{int(vq_mode_k)}{int(vq_mode_v)}"
                        )
                        base_label = (
                            f"codec/{wtag}/{route}/"
                            f"{'hybrid' if hybrid else 'unified'}/"
                            f"{'asym' if asym else 'sym'}{vtag}{_turbo_attn_int8_tag()}"
                        )
                        for label in (base_label,):
                            drive(
                                report,
                                label,
                                _run_codec_variant,
                                device=device,
                                dtype=dtype,
                                head_dim=codec_head_dim,
                                num_q_heads=num_q_heads,
                                num_kv_heads=num_kv_heads,
                                page_size=page_size,
                                k_bit_width=k_bit_width,
                                v_bit_width=v_bit_width,
                                k_centroids=k_centroids,
                                v_centroids=v_centroids,
                                hybrid=hybrid,
                                asym=asym,
                                causal=causal,
                                wsl=wsl,
                                wsr=wsr,
                                vq_mode_k=vq_mode_k,
                                vq_mode_v=vq_mode_v,
                            )

        # The CuTeDSL codec prefill's auto-split (``cute_prefill_split``):
        # each count it can return is a kernel constexpr, and it returns
        # only counts on its ladder, so those are what a sealed cache needs.
        # Full attention only (a windowed launch never splits), and only
        # where the CuTeDSL route serves the prefill at all.
        if include_codec and window is None:
            for splits in cute_prefill_split_counts(
                head_dim=codec_head_dim,
                k_bit_width=k_bit_width,
                v_bit_width=v_bit_width,
                vq_mode_k=vq_mode_k,
                vq_mode_v=vq_mode_v,
                dtype=dtype,
                device=device,
            ):
                drive(
                    report,
                    f"codec/{wtag}/prefill-split/splits{splits}",
                    _run_verify_variant,
                    device=device,
                    dtype=dtype,
                    head_dim=codec_head_dim,
                    num_q_heads=num_q_heads,
                    num_kv_heads=num_kv_heads,
                    page_size=page_size,
                    k_bit_width=k_bit_width,
                    v_bit_width=v_bit_width,
                    k_centroids=k_centroids,
                    v_centroids=v_centroids,
                    block_m=64,
                    num_seqs=1,
                    num_splits=splits,
                    vq_mode_k=vq_mode_k,
                    vq_mode_v=vq_mode_v,
                )

        # MTP verify band. Full attention only: the routers decline a
        # sliding-window layer back to the split-K decode kernel
        # (``TurboPrefillAttend._verify_num_splits``,
        # ``BypassBf16Attend.prefill_verify_enabled``), so a windowed
        # variant here would warm a kernel nothing dispatches.
        if include_codec and window is None and mtp_block_m and int(mtp_block_m) > 1:
            from tkv.kernels.cuda.prefill.verify_splits import PREFILL_VERIFY_TILE_M
            from tkv.runtime.attend.turbo_prefill_paged_loader import mtp_verify_num_splits
            from tkv.runtime.attend.verify_split_table import VerifyShape

            # One variant per distinct split count, not per batch: the
            # batch sizes it is derived from are not part of the key.
            # Resolved through the same shape the serving caller keys on,
            # so a measured table warms the count it will serve.
            shape = VerifyShape.for_codec(
                num_kv_heads=num_kv_heads,
                num_q_heads=num_q_heads,
                head_dim=codec_head_dim,
                block_m=int(mtp_block_m),
                k_bw=k_bit_width,
                v_bw=v_bit_width,
                vq_k=vq_mode_k,
                vq_v=vq_mode_v,
                sliding_window=0,
                tile_m=PREFILL_VERIFY_TILE_M,
                device=device,
                ring=ring,
            )
            seen_splits: set[int] = set()
            for num_seqs in mtp_num_seqs or (1,):
                splits = mtp_verify_num_splits(
                    num_seqs=int(num_seqs),
                    block_m=int(mtp_block_m),
                    gqa_ratio=max(1, num_q_heads // max(1, num_kv_heads)),
                    num_kv_heads=num_kv_heads,
                    tile_m=PREFILL_VERIFY_TILE_M,
                    device=device,
                    shape=shape,
                )
                if splits in seen_splits:
                    continue
                seen_splits.add(splits)
                drive(
                    report,
                    verify_variant_label(wtag, int(mtp_block_m), splits),
                    _run_verify_variant,
                    device=device,
                    dtype=dtype,
                    head_dim=codec_head_dim,
                    num_q_heads=num_q_heads,
                    num_kv_heads=num_kv_heads,
                    page_size=page_size,
                    k_bit_width=k_bit_width,
                    v_bit_width=v_bit_width,
                    k_centroids=k_centroids,
                    v_centroids=v_centroids,
                    block_m=int(mtp_block_m),
                    num_seqs=int(num_seqs),
                    num_splits=int(splits),
                    vq_mode_k=vq_mode_k,
                    vq_mode_v=vq_mode_v,
                    ring=ring,
                )

        if include_bypass and window is None and mtp_block_m and int(mtp_block_m) > 1:
            # The raw bf16 route has its own verify band
            # (``BypassBf16Attend.mtp_verify_prefill``), on the same split
            # grid and off the same flag, so it needs the same sweep —
            # the loader kind is part of the kernel key.
            from tkv.kernels.cuda.prefill.verify_splits import PREFILL_VERIFY_TILE_M
            from tkv.runtime.attend.turbo_prefill_paged_loader import mtp_verify_num_splits
            from tkv.runtime.attend.verify_split_table import VerifyShape

            bypass_shape = VerifyShape.for_bypass(
                num_kv_heads=num_kv_heads,
                num_q_heads=num_q_heads,
                head_dim=head_dim,
                block_m=int(mtp_block_m),
                sliding_window=0,
                tile_m=PREFILL_VERIFY_TILE_M,
                device=device,
            )
            seen_bypass_splits: set[int] = set()
            for num_seqs in mtp_num_seqs or (1,):
                splits = mtp_verify_num_splits(
                    num_seqs=int(num_seqs),
                    block_m=int(mtp_block_m),
                    gqa_ratio=max(1, num_q_heads // max(1, num_kv_heads)),
                    num_kv_heads=num_kv_heads,
                    tile_m=PREFILL_VERIFY_TILE_M,
                    device=device,
                    shape=bypass_shape,
                )
                if splits in seen_bypass_splits:
                    continue
                seen_bypass_splits.add(splits)
                drive(
                    report,
                    f"bypass/{wtag}/verify/block_m{int(mtp_block_m)}/splits{splits}",
                    _run_bypass_verify_variant,
                    device=device,
                    dtype=dtype,
                    head_dim=head_dim,
                    num_q_heads=num_q_heads,
                    num_kv_heads=num_kv_heads,
                    page_size=page_size,
                    block_m=int(mtp_block_m),
                    num_seqs=int(num_seqs),
                    num_splits=int(splits),
                )

        if include_bypass:
            for asym in (False, True):
                label = f"bypass/{wtag}/varlen/{'asym' if asym else 'sym'}"
                drive(
                    report,
                    label,
                    _run_bypass_variant,
                    device=device,
                    dtype=dtype,
                    head_dim=head_dim,
                    num_q_heads=num_q_heads,
                    num_kv_heads=num_kv_heads,
                    page_size=page_size,
                    asym=asym,
                    causal=causal,
                    wsl=wsl,
                    wsr=wsr,
                )

    after = kernel_cache_keys()
    report.compiled = [k for k in after if k not in before]
    report.elapsed_s = time.perf_counter() - t_start

    logger.info(
        "tkv prefill prewarm: compiled %d new kernel(s) in %.2f s "
        "(%d already warm, %d variant(s) skipped) — cache now holds %d",
        report.num_compiled,
        report.elapsed_s,
        len(report.preexisting),
        len(report.skipped),
        len(after),
    )
    for label, exc in report.skipped:
        logger.warning("tkv prefill prewarm: variant %s did not run: %s", label, exc)
    return report


def prewarm_served_widths(
    *,
    k_bits: int,
    v_bits: int,
    vq_override: tuple[bool, bool] | None = None,
    **kwargs,
) -> dict:
    "Prewarm kernels for each codec-width combination used by the deployment."
    from tkv.kernels._precompile_combos import resolve_bw_combos

    reports = {}
    for combo in resolve_bw_combos(int(k_bits), int(v_bits), vq_override):
        reports[combo] = prewarm_prefill_kernels(
            k_bit_width=combo.k_bits,
            v_bit_width=combo.v_bits,
            vq_mode_k=combo.vq_k,
            vq_mode_v=combo.vq_v,
            **kwargs,
        )
    return reports


def warm_served_int8_builds(
    report: PrewarmReport,
    *,
    device: torch.device,
    dtype: torch.dtype,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    vq_mode_k: bool,
    vq_mode_v: bool,
    ring: bool,
    verify: bool,
    softcap: bool = False,
    alibi: bool = False,
    relbias: bool = False,
) -> None:
    """Load every int8 prefill build a launch at these widths can select.

    Probe launches sample the choice of build and leave the shapes they do not present cold, so the
    set is taken from the choosers a launch itself asks (``launch_builds``), at any served width.
    """
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8

    if not ti8.launch_flags().prefill_int8:
        return
    why = ti8.turbo_attn_int8_unsupported_reason(
        head_dim=head_dim,
        k_packed_dim=head_dim * k_bit_width // 8,
        v_packed_dim=head_dim * v_bit_width // 8,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        causal=True,
        window_size_left=None,
        window_size_right=None,
        learnable_sink=None,
        ancestor_mask=None,
        num_splits=1,
        hybrid=False,
        q_dtype=dtype,
        device=device,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
    )
    if why is not None:
        return
    for tile, k_dec, v_dec in ti8.launch_builds(
        k_bit_width,
        v_bit_width,
        vq_mode_k,
        vq_mode_v,
        head_dim=head_dim,
        ring=ring,
        verify=verify,
        softcap=softcap,
        alibi=alibi,
        relbias=relbias,
    ):
        kind = "+".join(k for k in ("vref", "predec", "wide", "ring") if tile.get(k)) or "default"
        label = f"codec/int8-build/{kind}/g{tile['seqgrid']}/dec{k_dec}{v_dec}"
        t0 = time.perf_counter()
        try:
            ti8._module(head_dim, k_bit_width, v_bit_width, tile, k_dec=k_dec, v_dec=v_dec)
        except Exception as e:  # noqa: BLE001 - a warmup must never break boot
            report.skipped.append((label, repr(e)))
            continue
        report.variants.append((label, time.perf_counter() - t0))


def cute_prefill_split_counts(
    *, head_dim, k_bit_width, v_bit_width, vq_mode_k, vq_mode_v, dtype, device
) -> tuple[int, ...]:
    "Return reachable codec prefill split counts for the CuTeDSL route."
    from tkv.kernels.cuda.prefill.cute_prefill_split import SPLIT_LADDER
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
        launch_flags,
        turbo_attn_int8_unsupported_reason,
    )

    flags = launch_flags()
    if flags.prefill_int8:
        pd_k, pd_v = head_dim * k_bit_width // 8, head_dim * v_bit_width // 8
        why = turbo_attn_int8_unsupported_reason(
            head_dim=head_dim,
            k_packed_dim=pd_k,
            v_packed_dim=pd_v,
            k_bit_width=k_bit_width,
            v_bit_width=v_bit_width,
            causal=True,
            window_size_left=None,
            window_size_right=None,
            learnable_sink=None,
            ancestor_mask=None,
            num_splits=1,
            hybrid=False,
            q_dtype=dtype,
            device=torch.device(device),
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
        )
        if why is None:
            return ()
    pin = flags.prefill_cute_split
    if pin != "auto":
        return (int(pin),) if int(pin) > 1 else ()
    return () if flags.accept_invariant else tuple(SPLIT_LADDER)


def verify_variant_label(wtag: str, block_m: int, splits: int) -> str:
    "Return the label for a codec MTP-verify prewarm variant."
    return f"codec/{wtag}/verify/block_m{int(block_m)}/splits{int(splits)}{_turbo_attn_int8_tag()}"


def _turbo_attn_int8_tag() -> str:
    "Return the int8 route label suffix when enabled."
    from tkv.config import tkv_flags

    return "/turbo_attn_int8" if tkv_flags().prefill_int8 else ""


def _probe_mods(score_mods: dict | None, num_tokens: int) -> dict:
    "The probe's score modifiers; a relative bias is rebuilt for the probe's own token count."
    mods = dict(score_mods or {})
    if "rel_bias" in mods:
        mods["rel_bias"] = synthetic_rel_bias(mods["rel_bias"], int(num_tokens))
    return mods


def _drive(report: PrewarmReport, label: str, fn, **kwargs) -> None:
    """Run one warmup variant, recording its cost or its failure."""
    t0 = time.perf_counter()
    try:
        fn(**kwargs)
        torch.cuda.synchronize(kwargs["device"])
    except Exception as e:  # noqa: BLE001 — a warmup must never break boot
        report.skipped.append((label, repr(e)))
        logger.debug("tkv prefill prewarm variant %s raised", label, exc_info=True)
        return
    finally:
        # Transients are large (an asym probe stages ~16k KV tokens);
        # release them before the next variant so the prewarm's own peak
        # stays at one variant, not the whole enumeration.
        torch.cuda.empty_cache()
    report.variants.append((label, time.perf_counter() - t0))


def _run_codec_variant(
    *,
    device,
    dtype,
    head_dim,
    num_q_heads,
    num_kv_heads,
    page_size,
    k_bit_width,
    v_bit_width,
    k_centroids,
    v_centroids,
    hybrid: bool,
    asym: bool,
    causal: bool,
    wsl,
    wsr,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    score_mods: dict | None = None,
) -> None:
    s_q, s_kv = (_PROBE_ASYM_S_Q, _PROBE_ASYM_S_KV) if asym else (_PROBE_S, _PROBE_S)
    for batch, min_q in _probe_batches(k_bit_width, v_bit_width, vq_mode_k, vq_mode_v, head_dim):
        _run_codec_probe(
            device=device,
            dtype=dtype,
            head_dim=head_dim,
            num_q_heads=num_q_heads,
            num_kv_heads=num_kv_heads,
            page_size=page_size,
            k_bit_width=k_bit_width,
            v_bit_width=v_bit_width,
            k_centroids=k_centroids,
            v_centroids=v_centroids,
            hybrid=hybrid,
            causal=causal,
            wsl=wsl,
            wsr=wsr,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
            s_q=s_q,
            s_kv=s_kv,
            batch=batch,
            min_q=min_q,
            score_mods=score_mods,
        )


def _probe_batches(
    k_bits: int = 4, v_bits: int = 4, vq_k: bool = False, vq_v: bool = False, head_dim: int = 0
) -> tuple[tuple[int, int | None], ...]:
    "Return batch probes that select distinct prefill builds."
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import predec_batch_min_rows, requant_side
    from tkv.runtime.attend.turbo_prefill_paged_loader import _turbo_attn_int8_requested

    if not _turbo_attn_int8_requested():
        return ((1, None),)
    probes = ((1, None), (2, None))
    if requant_side(k_bits, vq_k) or requant_side(v_bits, vq_v):
        probes += ((2, predec_batch_min_rows(head_dim)),)
    return probes


def _run_codec_probe(
    *,
    device,
    dtype,
    head_dim,
    num_q_heads,
    num_kv_heads,
    page_size,
    k_bit_width,
    v_bit_width,
    k_centroids,
    v_centroids,
    hybrid: bool,
    causal: bool,
    wsl,
    wsr,
    vq_mode_k: bool,
    vq_mode_v: bool,
    s_q: int,
    s_kv: int,
    batch: int,
    min_q: int | None = None,
    score_mods: dict | None = None,
) -> None:
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        turbo_prefill_from_paged_cache_varlen,
    )

    probe = _codec_probe_tensors(
        device=device,
        dtype=dtype,
        head_dim=head_dim,
        num_q_heads=num_q_heads,
        num_kv_heads=num_kv_heads,
        page_size=page_size,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        s_q=s_q,
        s_kv=s_kv,
        batch=batch,
    )
    fresh = (
        _fresh_diagonal_args(
            device=device,
            dtype=dtype,
            head_dim=head_dim,
            num_kv_heads=num_kv_heads,
            s_q=s_q,
            s_kv=s_kv,
            batch=batch,
        )
        if hybrid
        else {}
    )
    turbo_prefill_from_paged_cache_varlen(
        q=probe["q"],
        kv_cache=probe["kv_cache"],
        seq_lens=probe["seq_lens"],
        block_table=probe["block_table"],
        cu_seqlens_q=probe["cu_seqlens_q"],
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        k_packed_dim=probe["k_packed_dim"],
        v_packed_dim=probe["v_packed_dim"],
        k_centroids=k_centroids,
        v_centroids=v_centroids,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        causal=causal,
        softmax_scale=float(head_dim) ** -0.5,
        window_size_left=wsl,
        window_size_right=wsr,
        s_kv_py=s_kv,
        min_q_py=min_q,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
        **_probe_mods(score_mods, probe["q"].shape[0]),
        **fresh,
    )


def _run_verify_variant(
    *,
    device,
    dtype,
    head_dim,
    num_q_heads,
    num_kv_heads,
    page_size,
    k_bit_width,
    v_bit_width,
    k_centroids,
    v_centroids,
    block_m: int,
    num_seqs: int,
    num_splits: int,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    ring=None,
    score_mods: dict | None = None,
) -> None:
    "Compile one MTP-verify mainloop variant."
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        turbo_prefill_from_paged_cache_varlen,
    )

    probe = _codec_probe_tensors(
        device=device,
        dtype=dtype,
        head_dim=head_dim,
        num_q_heads=num_q_heads,
        num_kv_heads=num_kv_heads,
        page_size=page_size,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        s_q=block_m,
        s_kv=_PROBE_S,
        batch=num_seqs,
    )
    turbo_prefill_from_paged_cache_varlen(
        q=probe["q"],
        kv_cache=probe["kv_cache"],
        seq_lens=probe["seq_lens"],
        block_table=probe["block_table"],
        cu_seqlens_q=probe["cu_seqlens_q"],
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        k_packed_dim=probe["k_packed_dim"],
        v_packed_dim=probe["v_packed_dim"],
        k_centroids=k_centroids,
        v_centroids=v_centroids,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        causal=True,
        softmax_scale=float(head_dim) ** -0.5,
        s_kv_py=_PROBE_S,
        num_splits=num_splits,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
        ring=ring,
        **_probe_mods(score_mods, probe["q"].shape[0]),
    )


def _run_bypass_verify_variant(
    *,
    device,
    dtype,
    head_dim,
    num_q_heads,
    num_kv_heads,
    page_size,
    block_m: int,
    num_seqs: int,
    num_splits: int,
    score_mods: dict | None = None,
) -> None:
    "Compile one MTP-verify variant using the raw bf16 loader."
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
    from tkv.kernels.loaders import BypassLoader

    pages_per_seq = _pages_for(_PROBE_S, page_size)
    pages = pages_per_seq * num_seqs
    k_paged = torch.zeros(pages, page_size, num_kv_heads, head_dim, dtype=dtype, device=device)
    v_paged = torch.zeros_like(k_paged)
    block_table = (
        torch.arange(pages, dtype=torch.int32, device=device)
        .reshape(num_seqs, pages_per_seq)
        .contiguous()
    )
    cu_seqlens_q = torch.arange(
        0, (num_seqs + 1) * block_m, block_m, dtype=torch.int32, device=device
    )
    cu_seqlens_k = torch.arange(
        0, (num_seqs + 1) * _PROBE_S, _PROBE_S, dtype=torch.int32, device=device
    )
    q = torch.zeros(num_seqs * block_m, num_q_heads, head_dim, dtype=dtype, device=device)
    loader = BypassLoader.from_bf16(
        k_paged,
        v_paged,
        is_paged=True,
        paged_block_size=page_size,
        page_table=block_table,
    )
    turbo_prefill(
        q.unsqueeze(0),
        loader=loader,
        causal=True,
        softmax_scale=float(head_dim) ** -0.5,
        cu_seqlens_q=cu_seqlens_q,
        cu_seqlens_k=cu_seqlens_k,
        num_splits=num_splits,
        **_probe_mods(score_mods, q.shape[0]),
    )


def _run_bypass_variant(
    *,
    device,
    dtype,
    head_dim,
    num_q_heads,
    num_kv_heads,
    page_size,
    asym: bool,
    causal: bool,
    wsl,
    wsr,
    score_mods: dict | None = None,
) -> None:
    "Warm the raw bf16/fp16 paged prefill route."
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
    from tkv.kernels.loaders import BypassLoader

    s_q, s_kv = (_PROBE_ASYM_S_Q, _PROBE_ASYM_S_KV) if asym else (_PROBE_S, _PROBE_S)
    pages = _pages_for(s_kv, page_size)
    k_paged = torch.zeros(pages, page_size, num_kv_heads, head_dim, dtype=dtype, device=device)
    v_paged = torch.zeros_like(k_paged)
    block_table = torch.arange(pages, dtype=torch.int32, device=device).reshape(1, pages)
    cu_seqlens_q = torch.tensor([0, s_q], dtype=torch.int32, device=device)
    cu_seqlens_k = torch.tensor([0, s_kv], dtype=torch.int32, device=device)
    q = torch.zeros(s_q, num_q_heads, head_dim, dtype=dtype, device=device)
    loader = BypassLoader.from_bf16(
        k_paged,
        v_paged,
        is_paged=True,
        paged_block_size=page_size,
        page_table=block_table,
    )
    turbo_prefill(
        q.unsqueeze(0),
        loader=loader,
        causal=causal,
        softmax_scale=float(head_dim) ** -0.5,
        window_size_left=wsl,
        window_size_right=wsr,
        cu_seqlens_q=cu_seqlens_q,
        cu_seqlens_k=cu_seqlens_k,
        **_probe_mods(score_mods, q.shape[0]),
    )
