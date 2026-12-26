# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Split-K decode and MTP verification kernels."

from __future__ import annotations

import logging
import operator
import os
from dataclasses import dataclass
from functools import lru_cache

import torch

from tkv.config import tkv_flags
from tkv.core import check_vq2_bit_width, packed_dim
from tkv.errors import TkvKernelError, UnsupportedFeatureError
from tkv.kernels._jit_common import (
    artifact_id,
    compile_kernel,
    ensure_cuda_home,
)
from tkv.kernels._splitk_call_args import (
    MtpUnifiedSplitKBypassLaunchArgs,
    MtpUnifiedSplitKCodecLaunchArgs,
    MtpUnifiedSplitKCompileArgs,
    UnifiedSplitKBypassLaunchArgs,
    UnifiedSplitKCodecLaunchArgs,
    UnifiedSplitKCompileArgs,
)

# Public here for the runtime and the bakes (the shape helper's own module is private).
from tkv.kernels._turbo_attn_decode_common import codec_decode_shape as codec_decode_shape
from tkv.kernels._turbo_attn_decode_common import (
    prepare_alibi_slopes,
    prepare_attn_sink,
    prepare_q_prescale,
    require_codec_load_alignment,
    resolve_bypass_vec_size,
    resolve_vec_size,
    score_mod_defines,
    score_mod_tag,
    validate_lse_out,
    validate_softcap,
    with_score_mod_params,
)
from tkv.kernels.loaders import (
    BypassDecodeLoader,
    DecodeLoader,
    TkvDecodeLoader,
)
from tkv.kernels.loaders.registry import (
    DecodeFormat,
    decode_format_for,
    register_decode_format,
)
from tkv.kernels.reduce_epilogue import ReduceEpilogue, epilogue_operands, finish_epilogue
from tkv.rel_bias import RelBias, prepare_rel_bias, rel_bias_form, require_rel_bias_alone
from tkv.route_spec import LayerRouteSpec

ensure_cuda_home()
_unified_splitk_cache: dict = {}
_unified_splitk_mtp_cache: dict = {}

_UNIFIED_SPLITK_CU = os.path.join(os.path.dirname(__file__), "_turbo_attn_decode.cu")
_KERNELS_DIR = os.path.dirname(_UNIFIED_SPLITK_CU)

#: The MTP split-K kernel's block_m ceiling: the widest verify block it is
#: built and exercised for (its per-row arrays are sized [block_m]).
_MTP_BLOCK_M_HARD_MAX = 12


logger = logging.getLogger(__name__)

# The bundled decode formats. The .cu includes each header and instantiates
# the kernel template on its struct; the launch code for both sits below, so
# neither carries a ``launch`` callable (see :class:`DecodeFormat`).
register_decode_format(
    DecodeFormat(
        loader_cls=TkvDecodeLoader,
        name="tkv",
        cuh="_turbo_attn_decode_loader_tkv.cuh",
        roles=frozenset({"decode", "mtp", "swa"}),
        codec=True,
        builtin=True,
    )
)
register_decode_format(
    DecodeFormat(
        loader_cls=BypassDecodeLoader,
        name="bypass",
        cuh="_turbo_attn_decode_loader_bypass.cuh",
        roles=frozenset({"decode", "mtp"}),
        codec=False,
        builtin=True,
    )
)


def mtp_block_m_ceiling() -> int:
    """The split-K MTP kernel's block_m (= K+1) ceiling, :data:`_MTP_BLOCK_M_HARD_MAX`."""
    return _MTP_BLOCK_M_HARD_MAX


# Cached SM count per device — torch.cuda.get_device_properties is not
# free in a hot decode loop.
_NUM_SMS_CACHE: dict[int, int] = {}


def _read_vec_dequant_flag() -> int:
    "Read and validate the vectorized-dequantization flag."
    raw = tkv_flags().vec_dequant
    if raw not in ("0", "1"):
        raise ValueError(
            f"TKV_VEC_DEQUANT must be '0' or '1' (got {raw!r}). "
            "The flag uniformly toggles vectorised vs scalar decode "
            "dequant; default is '1' (vec ON, production). Set '0' "
            "only for rollback / scalar-baseline benches."
        )
    return int(raw)


# Read once at module import — host-side constant, no per-launch
# os.environ.get() overhead. The flag is then passed by value into the
# kernel launch via TkvDecodeLoader::LoaderTensors.vec_dequant.
_VEC_DEQUANT_ENABLED = _read_vec_dequant_flag()


def _read_smem_half_flag() -> int:
    "Read and validate the decode SMEM tile dtype flag."
    raw = tkv_flags().decode_smem_half
    if raw not in ("0", "1"):
        raise ValueError(
            f"TKV_DECODE_SMEM_HALF must be '0' or '1' (got {raw!r}). "
            "1 = fp16 SMEM K/V tile (production default), 0 = legacy "
            "fp32 tile (rollback / A-B baseline)."
        )
    return int(raw)


_SMEM_HALF_ENABLED = _read_smem_half_flag()


def _read_reduce_nchunk_flag() -> int:
    "Read and validate the decode reduction chunk flag."
    raw = tkv_flags().decode_reduce_nchunk
    if raw not in ("1", "2", "4", "8"):
        raise ValueError(f"TKV_DECODE_REDUCE_NCHUNK must be one of 1/2/4/8 (got {raw!r}).")
    return int(raw)


_REDUCE_NCHUNK = _read_reduce_nchunk_flag()


def _read_prefetch_flag() -> int:
    "Read and validate the decode prefetch flag."
    raw = tkv_flags().decode_prefetch
    if raw not in ("0", "1"):
        raise ValueError(f"TKV_DECODE_PREFETCH must be '0' or '1' (got {raw!r}).")
    return int(raw)


_PREFETCH_ENABLED = _read_prefetch_flag()


def _warn_simt_flag(name: str, value: str) -> None:
    "Warn about a flag value selecting the SIMT body."
    logger.warning(
        "%s=%s is scheduled for removal: it keeps decode on the SIMT body, which "
        "is being retired in favour of the tensor-core body (#1904). It still "
        "works in this release; the next minor release refuses it.",
        name,
        value,
    )


def _read_hpw_flag() -> int:
    "Read and validate the decode heads-per-warp override."
    raw = tkv_flags().decode_hpw
    if raw not in ("", "1", "2", "4", "8"):
        raise ValueError(f"TKV_DECODE_HPW must be '1', '2', '4' or '8' (got {raw!r}).")
    if raw in ("1", "2", "4"):
        _warn_simt_flag("TKV_DECODE_HPW", raw)
    return int(raw) if raw else 0


_DECODE_HPW_OVERRIDE = _read_hpw_flag()

#: The heads-per-warp value that names the tensor-core body
#: (``_turbo_attn_decode_mma.cuh``, built with ``TQ_DECODE_MMA``): one warp
#: runs all eight query heads of a KV head through mma.sync, so it IS
#: eight heads per warp, and riding the hpw axis makes it an autotune,
#: bake and table axis without a new one. Unlike 2 and 4 it is not
#: bitwise inert against one head per warp (it is at least as precise),
#: which is why the invariance modes keep it out
#: (:func:`decode_mma_eligible`).
DECODE_HPW_MMA = 8
#: The ``__launch_bounds__`` hint every tensor-core decode build carries: the
#: autotune ladder and the boot warm build no other, so an unset hint that
#: resolves to the tensor-core body must name this one.
DECODE_MMA_MIN_BLOCKS_PER_SM = 0

#: Heads per warp the kernel can be built with (``tq_decode_hpw``'s
#: static_assert, plus :data:`DECODE_HPW_MMA`).
DECODE_HPW_VALUES = (1, 2, 4, DECODE_HPW_MMA)


def _read_mma_flag() -> str:
    "Read and validate the tensor-core decode mode flag."
    raw = tkv_flags().decode_mma
    if raw not in ("", "0", "1"):
        raise ValueError(f"TKV_DECODE_MMA must be '', '0' or '1' (got {raw!r}).")
    if raw == "0":
        _warn_simt_flag("TKV_DECODE_MMA", raw)
    return raw


_DECODE_MMA_MODE = _read_mma_flag()
#: The pin: ``TKV_DECODE_MMA=1``.
_DECODE_MMA = int(_DECODE_MMA_MODE == "1")


def decode_mma_allowed() -> bool:
    """Whether the tensor-core body may serve: everywhere unless
    ``TKV_DECODE_MMA=0``."""
    return _DECODE_MMA_MODE != "0"


def _read_mma_direct_flag() -> int:
    "Read and validate the direct-fragment flag."
    raw = tkv_flags().decode_mma_direct
    if raw not in ("0", "1"):
        raise ValueError(f"TKV_DECODE_MMA_DIRECT must be '0' or '1' (got {raw!r}).")
    return int(raw)


_DECODE_MMA_DIRECT = _read_mma_direct_flag()


def decode_hpw_override() -> int:
    """The ``TKV_DECODE_HPW`` pin (``TKV_DECODE_MMA=1`` pins
    :data:`DECODE_HPW_MMA`), or ``0`` when the axis is left to the tuner."""
    return _DECODE_HPW_OVERRIDE or (DECODE_HPW_MMA if _DECODE_MMA else 0)


_LAYOUT_DECLINE = "cache layout not 16-byte chunked"


class MmaCacheLayoutError(TkvKernelError, ValueError):
    "Error raised when a cache layout is unsupported by tensor-core bodies."


def mma_cache_layout_violations(loader, vec_size: int, head_dim: int | None = None) -> list[str]:
    "Return cache layout violations for tensor-core decode bodies."
    kv = loader.kv_cache
    es = kv.element_size()
    if not decode_format_for(loader, "decode", "mma_cache_layout_violations").codec:
        # Rows copy in the largest of 16, 8 or 4 bytes that divides the
        # logical row (tq_mma_bypass_chunk); everything a copy addresses
        # must sit on that chunk.
        hd = int(head_dim) if head_dim is not None else int(vec_size) * 32
        ch = bypass_mma_chunk(hd)
        bad = []
        if kv.data_ptr() % ch:
            bad.append(f"base address {kv.data_ptr():#x} not on {ch} bytes")
        for name, stride in (("page", kv.stride(0) * es), ("token", kv.stride(1) * es)):
            if stride % ch:
                bad.append(f"{name} stride {stride} B not a multiple of {ch}")
        for name in ("k_off", "v_off"):
            if getattr(loader, name) % ch:
                bad.append(f"{name}={getattr(loader, name)} not a multiple of {ch}")
        if (hd * 2) % ch:
            bad.append(f"head row {hd * 2} B not whole 4-byte words")
        return bad
    bad = []
    if kv.data_ptr() % 16:
        bad.append(f"base address {kv.data_ptr():#x} not on 16 bytes")
    code_stride = kv.stride(1) * es - int(getattr(loader, "norm_stride", 0))
    for name, stride in (("page", kv.stride(0) * es), ("token", code_stride)):
        if stride % 16:
            bad.append(f"{name} stride {stride} B not a multiple of 16")
    names = ("k_packed_off", "k_norm_off", "v_packed_off", "v_norm_off")
    names += ("k_packed_dim", "v_packed_dim", "k_bw", "v_bw")
    return bad + mma_slot_layout_violations(
        vec_size, head_dim=head_dim, **{n: getattr(loader, n) for n in names}
    )


def bypass_mma_chunk(head_dim: int) -> int:
    "Return the copy chunk size for a bypass head row."
    row = 2 * int(head_dim)
    return 16 if row % 16 == 0 else (8 if row % 8 == 0 else 4)


def mma_slot_layout_violations(
    vec_size: int,
    *,
    k_packed_off: int,
    k_norm_off: int,
    v_packed_off: int,
    v_norm_off: int,
    k_packed_dim: int,
    v_packed_dim: int,
    k_bw: int,
    v_bw: int,
    head_dim: int | None = None,
) -> list[str]:
    "Return codec slot layout violations for tensor-core copies."
    lanes = int(vec_size) * 32
    hd = lanes if head_dim is None else int(head_dim)
    rows = {
        side: lanes * int(bw) // 8 if hd == lanes else packed_dim(int(bw), hd)
        for side, bw in (("k", k_bw), ("v", v_bw))
    }
    # Code rows copy in 16-byte chunks, or 8 where a row is not whole 16-byte
    # chunks (head_dim 64 at an odd width), or 4 (an exact head's u32-word
    # rows; TkvDecodeLoader::async_chunk).
    ch = next(c for c in (16, 8, 4) if all(r % c == 0 for r in rows.values()))
    bad = []
    for name, off in (("k_packed_off", k_packed_off), ("v_packed_off", v_packed_off)):
        if int(off) % ch:
            bad.append(f"{name}={off} not a multiple of {ch}")
    for name, off in (("k_norm_off", k_norm_off), ("v_norm_off", v_norm_off)):
        if int(off) % 4:
            bad.append(f"{name}={off} not a multiple of 4")
    for side, pd in (("k", k_packed_dim), ("v", v_packed_dim)):
        row = rows[side]
        if int(pd) != row or row % ch:
            bad.append(
                f"{side}_packed_dim={pd}, the body splits {row}-byte rows in {ch}-byte chunks"
            )
    return bad


def mma_cache_layout_ok(loader, vec_size: int, head_dim: int | None = None) -> bool:
    "Whether the cache layout supports tensor-core decode copies."
    return not mma_cache_layout_violations(loader, vec_size, head_dim)


def _mma_layout_gate(which: str, loader, vec_size: int, head_dim, would_mma: bool) -> bool:
    "Check cache layout and record or reject tensor-core fallback."
    from tkv.kernels import mma_stats

    bad = mma_cache_layout_violations(loader, vec_size, head_dim)
    if not would_mma:
        return not bad
    if not bad:
        mma_stats.record(f"{which}_mma")
        return True
    head = (
        f"tkv mma {which}: {loader.loader_name} cache layout not 16-byte chunked ({'; '.join(bad)})"
    )
    fix = "Build the cache with tkv.kernels.cuda_compress_store.fused_cs_layout."
    raise MmaCacheLayoutError(f"{head} -- the tensor-core {which} body cannot copy it. {fix}")


class VerifyMmaTileError(TkvKernelError, RuntimeError):
    "Error when a tensor-core verify cannot run at the requested tile width."


def _verify_mma_tile_gate(
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    k_bit_width: int,
    v_bit_width: int,
    would_mma: bool,
) -> bool:
    "Check whether the tensor-core verify can run at the requested tile width."
    if not would_mma:
        return False
    why = verify_mma_tile_decline(gqa_ratio, vec_size, tile_tokens, k_bit_width, v_bit_width)
    if why is None:
        return True
    from tkv.kernels import mma_stats

    f = tkv_flags()
    head = f"tkv mma verify: {why}"
    if f.verify_route == "mma":
        raise VerifyMmaTileError(f"{head} -- TKV_VERIFY_ROUTE=mma; use a narrower tile_tokens")
    if f.accept_invariant or f.tile_width_invariant:
        # The decode runs this tile too and declines with it, so the pair stays
        # on one (SIMT) body. A well-considered fallback still trips the counter
        # (like the opt-in), but it is legitimate on an invariance lane, so it
        # is not held to zero there (arbi_serve.engine.tkv_mma_truth).
        mma_stats.record("verify_mma_tile_fallback")
        return False
    raise VerifyMmaTileError(
        f"{head} -- the tensor-core verify cannot run at tile_tokens "
        f"{tile_tokens}. Use a narrower tile_tokens."
    )


def verify_mma_wide_on(
    vec_size: int,
    gqa_ratio: int,
    *,
    loader_kind: str,
    emit_aging_scores: bool,
    ring: int = 0,
    layout_ok: bool = True,
) -> bool:
    "Whether an MTP verify build uses the wide tensor-core body."
    return (
        bool(_VERIFY_MMA)
        and bool(layout_ok)
        and int(vec_size) == 16
        and loader_kind in ("codec", "bypass")
        and not (emit_aging_scores and loader_kind != "codec")
        and not int(ring)
        and 1 <= int(gqa_ratio) <= _WIDE_MAX_GQA
    )


#: Query heads per KV head the wide (head_dim 512) body takes: two column
#: groups of eight, the mma's N.
_WIDE_MAX_GQA = 16


def wide_head_groups(gqa_ratio: int) -> int:
    return (int(gqa_ratio) + 7) // 8


def wide_token_groups(gqa_ratio: int, tile_tokens: int) -> int:
    "Return the wide body's token group count."
    return 2 if int(tile_tokens) >= 16 and wide_head_groups(gqa_ratio) == 1 else 1


def wide_verify_row_tile(block_m: int, gqa_ratio: int, tile_tokens: int) -> int:
    "Return the wide body's verify rows per CTA."
    per_cta = max(1, 2 // (wide_head_groups(gqa_ratio) * wide_token_groups(gqa_ratio, tile_tokens)))
    return max(r for r in range(1, per_cta + 1) if int(block_m) % r == 0)


def mtp_verify_row_tile(
    row_tile: int,
    block_m: int,
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    *,
    loader_kind: str,
    emit_aging_scores: bool,
    ring: int = 0,
    layout_ok: bool = True,
) -> int:
    "Return the verify rows per CTA used to key an MTP build."
    if verify_mma_wide_on(
        vec_size,
        gqa_ratio,
        loader_kind=loader_kind,
        emit_aging_scores=emit_aging_scores,
        ring=ring,
        layout_ok=layout_ok,
    ):
        return wide_verify_row_tile(block_m, gqa_ratio, tile_tokens)
    return int(row_tile)


def decode_mma_decline_reason(
    gqa_ratio: int,
    *,
    use_nsmem: bool,
    emit_aging_scores: bool,
    loader_kind: str,
    vec_size: int | None = None,
    k_bit_width: int | None = None,
    v_bit_width: int | None = None,
    smem_half: int | None = None,
    fuse_q_rot: bool = False,
    ring: int = 0,
    logical_head_dim: int | None = None,
    layout_ok: bool = True,
    tile_tokens: int | None = None,
) -> str | None:
    "Return why a single-token build cannot use the tensor-core body, or None if eligible."
    if not layout_ok:
        return _LAYOUT_DECLINE
    f = tkv_flags()
    invariant = f.accept_invariant or f.tile_width_invariant
    if vec_size is not None and int(vec_size) == 16:
        if invariant and not verify_mma_wide_on(
            vec_size,
            gqa_ratio,
            loader_kind=loader_kind,
            emit_aging_scores=emit_aging_scores,
            ring=ring,
        ):
            return "decode/verify invariance (this verify build runs the SIMT body)"
        if loader_kind not in ("codec", "bypass"):
            return f"loader={loader_kind} (only codec, bypass)"
        if use_nsmem:
            return "register-only walk requested"
        if int(ring):
            return "recent ring at head_dim 512"
        if not 1 <= int(gqa_ratio) <= _WIDE_MAX_GQA:
            return f"gqa={int(gqa_ratio)} (only 1..{_WIDE_MAX_GQA} at head_dim 512)"
        return None
    if invariant and not (
        _VERIFY_MMA
        and int(gqa_ratio) <= _VERIFY_MMA_MAX_GQA
        and (vec_size is None or int(vec_size) in _VERIFY_MMA_VECS)
        and loader_kind == "codec"
        and not emit_aging_scores
        and not fuse_q_rot
    ):
        return "decode/verify invariance (this verify build runs the SIMT body)"
    if invariant and smem_half is not None and not int(smem_half):
        return (
            "decode/verify invariance (the verify stages an fp16 tile; "
            "an fp32 tile keeps its SIMT body)"
        )
    if (
        invariant
        and None not in (tile_tokens, vec_size, k_bit_width, v_bit_width)
        and verify_mma_tile_decline(gqa_ratio, vec_size, tile_tokens, k_bit_width, v_bit_width)
    ):
        return (
            f"decode/verify invariance (the verify build runs the SIMT body at "
            f"tile_tokens={int(tile_tokens)})"
        )
    return _mma_shape_decline(
        gqa_ratio,
        use_nsmem=use_nsmem,
        emit_aging_scores=emit_aging_scores,
        loader_kind=loader_kind,
        vec_size=vec_size,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        smem_half=smem_half,
        fuse_q_rot=fuse_q_rot,
        logical_head_dim=logical_head_dim,
    )


#: ``TKV_VERIFY_MMA``: whether the MTP verify kernel runs the tensor-core
#: body where a build can (read once, like the decode flags).
_VERIFY_MMA = int(tkv_flags().verify_mma)
if not _VERIFY_MMA:
    _warn_simt_flag("TKV_VERIFY_MMA", "0")
#: ``TKV_MMA_PRECISION``: the tensor-core bodies' arithmetic (``TQ_MMA_FAST``),
#: read once, like the other build flags.
_MMA_FAST = tkv_flags().mma_precision == "fast"


#: vec_size of the wide tensor-core body (head_dim 512,
#: ``_turbo_attn_decode_mma_wide.cuh``), decode and verify alike.
_WIDE_MMA_VEC = 16


def mma_fast(wide: bool = False, bypass: bool = False) -> bool:
    "Whether the tensor-core build uses fast arithmetic."
    return bool(_MMA_FAST) and not wide and not bypass


def mma_precision_defines(wide: bool = False, bypass: bool = False) -> dict:
    "Return precision defines shared by decode and verify builds."
    return {"TQ_MMA_FAST": int(mma_fast(wide, bypass))}


#: Pins the stream-K GQA verify (``_turbo_attn_verify_packed.cuh``) on or off for a
#: bench or test that times or checks one body; None lets :func:`verify_streamk_gqa`
#: decide from the card's measured wins (:data:`_VERIFY_STREAMK_K_BY_CARD`).
_VERIFY_STREAMK_GQA: bool | None = None


@lru_cache(maxsize=1)
def build_capabilities() -> tuple[tuple[int, int], ...]:
    "The (major, minor) of every architecture this process's kernels are built for."
    from tkv.kernels._jit_common import resolve_archs

    try:
        archs = resolve_archs()
    except Exception:  # noqa: BLE001 -- no driver and no TORCH_CUDA_ARCH_LIST
        return ()
    return tuple((int(a[:-1]), int(a[-1])) for a in archs)


def _device_name_cached(device: torch.device) -> str:
    "``torch.cuda.get_device_name(device)``, once per device index."
    if torch.compiler.is_compiling():
        return str(torch.cuda.get_device_name(device))
    idx = device.index if device.index is not None else torch.cuda.current_device()
    name = _DEVICE_NAME_CACHE.get(idx)
    if name is None:
        name = _DEVICE_NAME_CACHE[idx] = str(torch.cuda.get_device_name(idx))
    return name


_DEVICE_NAME_CACHE: dict[int, str] = {}


def device_card(device=None) -> tuple[tuple[int, int], str] | None:
    """``(compute capability, device name)`` of ``device`` (default: the current CUDA
    device), the key of the per-card verify tables (as :class:`LayerRouteSpec`
    carries it); None off CUDA."""
    if not torch.cuda.is_available():
        return None
    dev = (
        torch.device("cuda", torch.cuda.current_device())
        if device is None
        else torch.device(device)
    )
    if dev.type != "cuda":
        return None
    if dev.index is None:
        dev = torch.device("cuda", torch.cuda.current_device())
    return _capability_cached(dev), _device_name_cached(dev)


#: The stream-K GQA verify's arithmetic (TQ_SKV_INT8, _turbo_attn_verify_arithmetic.cuh): the
#: int8 policy (s8 Q/K/V, u8 P, int32 tensor-core sums: the int8 prefill route's contract) on the
#: card models and head dims where it timed no slower than the fp16 policy in every cell, and
#: screened no worse in fidelity than the int8 route with the S8 ring; fp16 elsewhere. A listed
#: card's stream-K wins (:data:`_VERIFY_STREAMK_K_BY_CARD`) are timed with the int8 policy.
#:
#: Qwen3.8-27B K7 geometry, ring W128, L2-cold, no-JIT, int8/fp16 stream-K us (median of 3):
#: RTX 4090 (gqa-8588-i8sk-matrix5-rtx4090), 0.4% to 9.9% faster at B1-B8 x 4K-128K, e.g. B8:
#: 84.3/91.2 at 4K, 486/533 at 32K, 1893/2024 at 128K. Not the RTX 4000 Ada
#: (gqa-8588-i8sk-sweep3-rtx4000ada): median 3% faster but up to 6% slower (B8 8K, B6 8K).
#: Fidelity (qwen-8588-i8sk-fidelity-4090-r3, teacher-forced top-64 vs BYPASS): TVD 0.01822 /
#: KL 0.00228, vs 0.01873 / 0.00273 for the int8 route with the ring (paired CI95 below zero).
_VERIFY_STREAMK_INT8_CARDS: dict[str, frozenset[int]] = {
    "NVIDIA GeForce RTX 4090": frozenset({256}),
    # RTX 5090 (sm_120, gq-tkv-verify-routes-sweep-5090-v2-740564, L2-cold, ring off):
    # int8 stream-K beats both split MMA and int8 prefill at B8 8K for D=128 GQA=3
    # (k=1..7, e.g. k=7: 108.8 vs 140.5/136.5 us, -20.3%) and D=256 GQA=6
    # (k=1..3, e.g. k=1: 74.8 vs 107.3 us, -30.3%; k=3: 100.7 vs 108.3 us, -7.0%).
    "NVIDIA GeForce RTX 5090": frozenset({128, 256}),
}
#: Pins the arithmetic for a bench or test; None reads :data:`_VERIFY_STREAMK_INT8_CARDS`.
_VERIFY_STREAMK_INT8: bool | None = None


def verify_streamk_int8_on(
    vec_size: int, device_name: str | None, *, capability: tuple[int, int] | None = None
) -> bool:
    """Whether a stream-K GQA verify build for ``(capability, device_name)`` takes the int8
    arithmetic. On sm_90+ (Hopper, Blackwell sm_100/103/120/121) both D=128 and D=256 use int8
    arithmetic regardless of card marketing name; on sm_8x only explicitly timed cards in
    :data:`_VERIFY_STREAMK_INT8_CARDS` take it."""
    head_dim = 32 * int(vec_size)
    caps = build_capabilities()
    if head_dim not in (128, 256) or not caps or min(caps) < (8, 0):
        return False
    if _VERIFY_STREAMK_INT8 is not None:
        return bool(_VERIFY_STREAMK_INT8)
    if device_name in _VERIFY_STREAMK_INT8_CARDS:
        return head_dim in _VERIFY_STREAMK_INT8_CARDS[device_name]
    eff_cap = capability if capability is not None else min(caps)
    if eff_cap >= (9, 0):
        return True
    return False


def verify_streamk_int8(vec_size: int, device=None) -> bool:
    """:func:`verify_streamk_int8_on` for ``device`` (default: the current CUDA device)."""
    card = device_card(device)
    if card is None:
        return verify_streamk_int8_on(vec_size, None)
    return verify_streamk_int8_on(vec_size, card[1], capability=card[0])


def verify_streamk_wins(
    capability: tuple[int, int] | None,
    device_name: str | None,
    head_dim: int,
    gqa: int,
    ring: int,
) -> dict[int, frozenset[int] | None]:
    """The speculative-token counts at which the stream-K GQA verify serves on this card, each
    with the batch widths it serves (None: every batch; :data:`_VERIFY_STREAMK_K_BY_CARD`). A card
    of a timed architecture that was not timed itself gets only what every timed card of it won."""
    if capability is None:
        return {}
    rows = _VERIFY_STREAMK_K_BY_CARD.get((int(capability[0]), int(capability[1])), {})
    key = (int(head_dim), int(gqa), bool(ring))
    if device_name in rows:
        return dict(rows[device_name].get(key, {}))
    tables = [row.get(key, {}) for row in rows.values()]
    if not tables:
        return {}
    wins: dict[int, frozenset[int] | None] = {}
    for k in set.intersection(*(set(t) for t in tables)):
        sets = [t[k] for t in tables if t[k] is not None]
        wins[k] = frozenset.intersection(*sets) if sets else None
    return wins


def _streamk_shape_ok(vec_size: int, block_m: int) -> bool:
    # Invariance modes are bit contracts (a verify row equal to its decode, to its
    # uniform launch); the stream-K walk partitions the whole batch, so it holds
    # them only to rounding.
    f = tkv_flags()
    return (
        int(vec_size) < _WIDE_MMA_VEC
        and int(block_m) > 1
        and not (f.accept_invariant or f.tile_width_invariant)
    )


def verify_streamk_on(
    vec_size: int,
    block_m: int,
    *,
    gqa: int,
    ring: int,
    capability: tuple[int, int] | None,
    device_name: str | None,
    num_seqs: int | None = None,
) -> bool:
    """Whether a verify of ``block_m`` rows over ``num_seqs`` sequences at this head dim and gqa is
    the stream-K GQA body on the card ``(capability, device_name)``: ``k = block_m - 1`` is one it
    won there at that batch width (None: at some batch width, as a plan or bake asks)."""
    if _VERIFY_STREAMK_GQA is not None:
        return bool(_VERIFY_STREAMK_GQA)
    if not _streamk_shape_ok(vec_size, block_m):
        return False
    wins = verify_streamk_wins(capability, device_name, 32 * int(vec_size), gqa, ring)
    k = int(block_m) - 1
    if k not in wins:
        return False
    batches = wins[k]
    return batches is None or num_seqs is None or int(num_seqs) in batches


def verify_streamk_gqa(
    vec_size: int,
    block_m: int,
    *,
    gqa: int,
    ring: int = 0,
    device=None,
    num_seqs: int | None = None,
) -> bool:
    """:func:`verify_streamk_on` for ``device`` (default: the current CUDA device)."""
    card = device_card(device)
    cap, name = card if card is not None else (None, None)
    return verify_streamk_on(
        vec_size, block_m, gqa=gqa, ring=ring, capability=cap, device_name=name, num_seqs=num_seqs
    )


def timed_devices(capability: tuple[int, int] | None) -> tuple[str | None, ...]:
    """The names of this architecture's timed cards, then None for any other card of
    it: every card a bake for the architecture serves (:data:`_VERIFY_STREAMK_K_BY_CARD`)."""
    if capability is None:
        return (None,)
    return (*_VERIFY_STREAMK_K_BY_CARD.get((int(capability[0]), int(capability[1])), {}), None)


def verify_streamk_arith_builds(
    vec_size: int, block_m: int, *, gqa: int, ring: int, capability: tuple[int, int] | None
) -> tuple[tuple[bool, bool], ...]:
    """Every ``(stream-K, int8 arithmetic)`` choice (:func:`verify_streamk_on`,
    :func:`verify_streamk_int8_on`) a card of this architecture makes for the verify at any batch
    width, timed or not: what a bake for the architecture builds. Each card's own arithmetic, so a
    bake with no card names the build that card loads."""
    if _VERIFY_STREAMK_GQA is not None:
        if not _VERIFY_STREAMK_GQA:
            return ((False, False),)
        names = timed_devices(capability) if capability is not None else (None,)
        return tuple(
            sorted(
                {(True, verify_streamk_int8_on(vec_size, n, capability=capability)) for n in names}
            )
        )
    if capability is None or not _streamk_shape_ok(vec_size, block_m):
        return ((False, False),)
    choices = set()
    for name in timed_devices(capability):
        on = verify_streamk_on(
            vec_size, block_m, gqa=gqa, ring=ring, capability=capability, device_name=name
        )
        choices.add((on, on and verify_streamk_int8_on(vec_size, name, capability=capability)))
        # A win at some batch widths only: the other widths keep the split body.
        if (
            on
            and verify_streamk_wins(capability, name, 32 * int(vec_size), gqa, ring).get(
                int(block_m) - 1
            )
            is not None
        ):
            choices.add((False, False))
    return tuple(sorted(choices))


def verify_streamk_builds(
    vec_size: int, block_m: int, *, gqa: int, ring: int, capability: tuple[int, int] | None
) -> tuple[bool, ...]:
    """Every stream-K choice (:func:`verify_streamk_on`) a card of this architecture makes for
    the verify at any batch width, timed or not (:func:`verify_streamk_arith_builds`)."""
    return tuple(
        sorted(
            {
                sk
                for sk, _ in verify_streamk_arith_builds(
                    vec_size, block_m, gqa=gqa, ring=ring, capability=capability
                )
            }
        )
    )


def verify_streamk_spec(spec: LayerRouteSpec, block_m: int, num_seqs: int | None = None) -> bool:
    """Whether some card and ring the layer's spec leaves open (a bake's) takes the stream-K
    verify of ``block_m`` rows over ``num_seqs`` sequences (None: at some batch width); a boot's
    spec names both, so this is its route."""
    rings = (0, 1) if spec.ring_w is None else (int(bool(spec.ring_w)),)
    names = timed_devices(spec.capability) if spec.device_name is None else (spec.device_name,)
    return any(
        verify_streamk_on(
            spec.vec_size,
            block_m,
            gqa=spec.gqa,
            ring=rg,
            capability=spec.capability,
            device_name=name,
            num_seqs=num_seqs,
        )
        for rg in rings
        for name in names
    )


def mma_precision_tag(wide: bool = False, bypass: bool = False) -> str:
    """Name suffix of a tensor-core build in the non-default (exact) mode; a
    pinned build (``mma_fast``) has one mode, so no suffix."""
    return "" if wide or bypass or _MMA_FAST else "_mpe"


#: Speculative-token counts up to which the tensor-core verify beats the
#: Turbo prefill route, per GPU architecture and head_dim, as
#: benchmarks/bench_verify_routes.py times them on that architecture (each
#: layer of a column on its own cache, so the KV streams from DRAM as served;
#: batch 1/4/8 x context 4k/32k/131k, against whichever prefill route serves
#: the head dim: int8 at 128 and 256, CuTe at 64 and 512; an OSCAR layer's
#: entry with its rotation in both arms, ``--oscar``). The route is a
#: function of the launch shape and never of the live context, which a
#: captured graph cannot follow, so an entry is the widest ``k`` at which the
#: tensor-core verify wins on the geometric mean over those cells. A head_dim
#: or architecture not listed keeps every verify block on the prefill route
#: until it is timed.
_VERIFY_MMA_MAX_K_BY_ARCH: dict[tuple[int, int], dict[int, int]] = {
    (8, 0): {64: 1, 128: 2, 256: 3, 512: 0},
    (8, 9): {64: 0, 128: 3, 256: 0, 512: 3},
    # Hopper / datacenter Blackwell: conservative split-MMA crossover matching the
    # sm_120 strong-win band (D=128 k<=3 geomean 0.77-0.81, D=512 k=1 geomean 0.98).
    (9, 0): {64: 0, 128: 3, 256: 0, 512: 1},
    (10, 0): {64: 0, 128: 3, 256: 0, 512: 1},
    (10, 3): {64: 0, 128: 3, 256: 0, 512: 1},
    # RTX 5090 (sm_120, gq-tkv-verify-routes-sweep-5090-v2-740564, 1x4096/1x32768/8x8192):
    # D=128 GQA=3 wins geomean through k=7 (k=1: 0.780, k=3: 0.770, k=5: 0.931, k=7: 0.932);
    # D=512 GQA=4 wins k=1 (0.977) and loses k>=2 (1.41+); D=64/256 lose all k.
    # GB10 (sm_121) shares the sm_120 Blackwell tensor-core ISA and schedule.
    (12, 0): {64: 0, 128: 7, 256: 0, 512: 1},
    (12, 1): {64: 0, 128: 7, 256: 0, 512: 1},
}
_SM90_PLUS_STREAMK_WINS: dict[tuple[int, int, bool], dict[int, frozenset[int] | None]] = {
    (128, 3, False): {k: frozenset({8, 16}) for k in range(1, 8)},
    (128, 3, True): {k: frozenset({8, 16}) for k in range(1, 8)},
    (256, 6, False): {
        1: frozenset({8, 16}),
        2: frozenset({8, 16}),
        3: frozenset({8, 16}),
    },
    (256, 6, True): {k: frozenset({8, 16}) for k in range(1, 8)},
}
#: Where the stream-K GQA verify (the packed body at head_dim <= 256) serves, per card: GPU
#: architecture -> device name -> ``(head_dim, gqa, ring) -> {k: batch widths}`` (None: every
#: batch width). The route is a function of (card, head dim, gqa, ring, k, batch width) and never
#: of the live context: a captured graph has a fixed batch width but replays at every context.
#: So a ``k`` (or a batch width of it) is listed only where that body beat BOTH the split
#: tensor-core body and the int8 prefill route in every timed cell, at every context the card's
#: KV pool holds at that width in the served configuration, in two no-JIT passes (a margin within
#: the int8 route's job-to-job spread, ~7%, in five interleaved repeats). Timed with
#: ``benchmarks/bench_verify_routes.py`` (the ``benchmarks/gqa_gate`` verify matrix: Qwen3.8
#: 24/4/256, Flash-Next 24/2/256, Inkling 24/8/128, gpt-oss 64/8/64; k 1/3/7; 1x4096, 1x32768,
#: 1x131072, 8x8192, 64x2048; L2-cold columns; ring off and ``--ring 128`` as served), and for a
#: batch-width entry the Qwen3.8 K7 W128 crossover sweep (batch 1-16 x 128-128K tokens,
#: gqa-8588-ringop-sweep*, gqa-8588-thin-*). Everywhere else a verify keeps the split body and
#: :data:`_VERIFY_MMA_MAX_K_BY_ARCH`, so the body is chosen per launch shape and both builds
#: coexist (``streamk`` is a build key). A card of a listed architecture not listed itself takes
#: only what every listed card of it won (:func:`verify_streamk_wins`).
_VERIFY_STREAMK_K_BY_CARD: dict[
    tuple[int, int], dict[str, dict[tuple[int, int, bool], dict[int, frozenset[int] | None]]]
] = {
    (8, 9): {
        # RTX 4090: the split body or int8 wins a batch-1 4K cell at every (head dim,
        # ring, k), and int8 most k7 cells at head dim 256 (on the fp16 arithmetic).
        # Qwen3.8 K7 W128 (256, 6, ring) on the int8 arithmetic (:data:`_VERIFY_STREAMK_INT8_CARDS`),
        # gqa-8588-i8sk-sweep3-rtx4090, stream-K time over int8 time, three repeats all win:
        # B8 0.88 at 128 tokens to 0.94 at 64K (the ~54K a sequence the pool holds at 8),
        # 0.96 at 128K; B16 0.62 at 128 to 0.87 at 16K, 0.91 at 32K (the pool holds ~27K);
        # B1-B7 lose at short contexts.
        "NVIDIA GeForce RTX 4090": {(256, 6, True): {7: frozenset({8, 16})}},
        "NVIDIA RTX 4000 Ada Generation": {
            # Inkling's head dim 128 (k7 by 6-26% over int8 at ring 128).
            (128, 3, False): {1: None, 7: None},
            (128, 3, True): {7: None},
            # Qwen3.8-27B K7 W128 (stream-K/int8 us): B6 31.4/44.8 at 128 to 664/669 at 16K
            # (five repeats all win, -1.4%), the ~18K a sequence the pool holds at
            # --max-batch 6; B7, B8 and B16 win to 32K, 32K and 16K, past what the pool holds
            # at those widths; B1-B5 lose at some context.
            (256, 6, True): {7: frozenset({6, 7, 8, 16})},
        },
    },
    (8, 6): {
        # RTX A5000: int8 or the split body wins a cell at every (head dim, ring, k) but one;
        # Inkling's ring-128 k1 ties int8 at batch-1 4K. Qwen3.8's head dim 256 (gqa 6) at
        # ring 128, k1: 15-48% over the faster of int8 and the split body in every cell, B1 4K
        # to 128K, B8 8K, B64 2K (gqa-8520-xover-ampere24-b); Flash-Next (gqa 12) loses 4 of 5.
        "NVIDIA RTX A5000": {(256, 6, True): {1: None}},
        # RTX A5500: Inkling's head dim 128 at ring 128, k1 only (3-57% over the faster arm);
        # Qwen3.8's (256, 6) at ring 128, k1: 18-50% in every cell (gqa-8520-xover-ampere24-a).
        "NVIDIA RTX A5500": {(128, 3, True): {1: None}, (256, 6, True): {1: None}},
    },
    # Hopper / Blackwell (sm_90, sm_100, sm_103, sm_120, sm_121): capability-generalized
    # stream-K wins (any card of these architectures inherits the architecture's wins).
    (9, 0): {"*": _SM90_PLUS_STREAMK_WINS},
    (10, 0): {"*": _SM90_PLUS_STREAMK_WINS},
    (10, 3): {"*": _SM90_PLUS_STREAMK_WINS},
    (12, 0): {"NVIDIA GeForce RTX 5090": _SM90_PLUS_STREAMK_WINS},
    (12, 1): {"*": _SM90_PLUS_STREAMK_WINS},
}


class VerifyRouteError(TkvKernelError, RuntimeError):
    "Error when tensor-core verification is unavailable for a layer."


def _arch_name(capability: tuple[int, int] | None) -> str:
    return "no CUDA device" if capability is None else f"sm_{capability[0]}{capability[1]}"


def verify_mma_max_k(capability: tuple[int, int] | None, head_dim: int) -> int:
    "Return the tensor-core verify crossover for a device and head dimension."
    flag = tkv_flags().verify_mma_max_k
    if flag is not None:
        return max(0, int(flag))
    if capability is None:
        return 0
    cap = (int(capability[0]), int(capability[1]))
    table = _VERIFY_MMA_MAX_K_BY_ARCH.get(cap)
    if table is None and cap[0] >= 9:
        table = _VERIFY_MMA_MAX_K_BY_ARCH.get((cap[0], 0)) or _VERIFY_MMA_MAX_K_BY_ARCH[(10, 0)]
    return int((table or {}).get(int(head_dim), 0))


def verify_mma_body_decline(
    gqa_ratio: int,
    *,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    ring: int = 0,
) -> str | None:
    "Return why tensor-core verification cannot run for a codec layer, or None if eligible."
    if not _VERIFY_MMA:
        return "TKV_VERIFY_MMA=0"
    if int(vec_size) == 16:
        if int(ring):
            return "recent ring at head_dim 512 (the wide body has no ring zone)"
        if not 1 <= int(gqa_ratio) <= _WIDE_MAX_GQA:
            return f"gqa={int(gqa_ratio)} (the wide body takes 1..{_WIDE_MAX_GQA})"
        return None
    if int(vec_size) not in _VERIFY_MMA_VECS:
        return f"head_dim={32 * int(vec_size)} (the bodies take 64, 128, 256 and 512)"
    if int(gqa_ratio) > _VERIFY_MMA_MAX_GQA:
        return (
            f"gqa={int(gqa_ratio)} (at head_dim {32 * int(vec_size)} the verify body "
            f"takes up to {_VERIFY_MMA_MAX_GQA} heads, two 8-head mma column groups)"
        )
    if int(gqa_ratio) > _VERIFY_MMA_KEEP_MAX_GQA:
        return (
            f"gqa={int(gqa_ratio)} (two 8-head column groups: the crossover is timed on one "
            f"group, so a block keeps the prefill route until it is timed on two)"
        )
    if not mtp_smem_half():
        return "TKV_MTP_SMEM_HALF=0 (the verify body stages an fp16 tile)"
    return _mma_shape_decline(
        gqa_ratio,
        use_nsmem=False,
        emit_aging_scores=False,
        loader_kind="codec",
        vec_size=vec_size,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        smem_half=1,
        fuse_q_rot=False,
    )


def verify_mma_keep_decision(
    spec: LayerRouteSpec, block_m: int, num_seqs: int | None = None
) -> tuple[bool, str]:
    """Decide whether an MTP verify of ``block_m`` rows over ``num_seqs`` sequences (None: some
    batch width, as a plan or bake asks) uses tensor cores, and explain the decision."""
    f = tkv_flags()
    if int(f.mtp_prefill_split) == 0:
        return False, "TKV_MTP_PREFILL_SPLIT=0 (the split-K kernel keeps the whole band)"
    if f.accept_invariant or f.tile_width_invariant:
        return False, "a decode/verify invariance mode pins the verify's route"
    if int(block_m) < 2:
        return False, "not a verify block"
    vec_size = spec.vec_size
    k, head_dim = int(block_m) - 1, 32 * vec_size
    why_not = verify_mma_body_decline(
        spec.gqa,
        vec_size=vec_size,
        k_bit_width=spec.k_bits,
        v_bit_width=spec.v_bits,
        ring=int(bool(spec.ring_w)),
    )
    route = f.verify_route
    if route == "prefill":
        return False, "TKV_VERIFY_ROUTE=prefill"
    if route == "mma":
        if why_not is not None:
            raise VerifyRouteError(
                f"TKV_VERIFY_ROUTE=mma, but the tensor-core verify cannot run this layer "
                f"(head_dim {head_dim}, gqa {spec.gqa}, k={k}): {why_not}"
            )
        return True, "TKV_VERIFY_ROUTE=mma"
    if why_not is not None:
        return False, f"the tensor-core verify cannot run it: {why_not}"
    if f.verify_mma_max_k is None and verify_streamk_spec(spec, block_m, num_seqs):
        return True, (
            f"k={k} is a stream-K verify win timed for head_dim {head_dim} gqa {spec.gqa}"
            f"{'' if num_seqs is None else f' at batch {int(num_seqs)}'} on "
            f"{spec.device_name or 'a card of ' + _arch_name(spec.capability)}"
        )
    max_k = verify_mma_max_k(spec.capability, head_dim)
    source = (
        "TKV_VERIFY_MMA_MAX_K"
        if f.verify_mma_max_k is not None
        else f"timed for head_dim {head_dim} on {_arch_name(spec.capability)}"
    )
    if k > max_k:
        return False, f"k={k} is past the tensor-core crossover k<={max_k} ({source})"
    return True, f"k={k} is within the tensor-core crossover k<={max_k} ({source})"


#: The shapes the narrow tensor-core verify body covers: head_dim 64, 128 and
#: 256 (as vec sizes), the head dims of the single-token narrow body, and up
#: to 16 query heads per KV head, as the single-token body: 8-head column
#: groups (the mma's N), a warp per (row, head group). head_dim 512 is the
#: wide body's (:func:`verify_mma_wide_on`).
_VERIFY_MMA_VECS = (2, 4, 8)
_VERIFY_MMA_MAX_GQA = 16
#: Query heads per KV head the keep band's crossover table was timed at: one
#: 8-head column group. A wider group runs the body (under the invariance
#: modes and wherever the split-K kernel keeps a verify) but is not kept off
#: the prefill route on an untimed crossover.
_VERIFY_MMA_KEEP_MAX_GQA = 8
#: Margin under the build arch's opt-in SMEM per CTA (:func:`verify_mma_smem_budget`)
#: for the verify kernel's static SMEM, which the host does not see. The
#: launcher checks the real total against the device and names the axis to
#: narrow.
_VERIFY_MMA_STATIC_MARGIN = 1024


def verify_mma_smem_budget() -> int:
    "Return the verify body's available shared-memory budget per CTA."
    from tkv.kernels._smem_budget import build_smem_optin

    return build_smem_optin() - _VERIFY_MMA_STATIC_MARGIN


def verify_mma_head_groups(gqa_ratio: int) -> int:
    "Return the narrow verify body's head-group count."
    return (int(gqa_ratio) + 7) // 8


#: How a narrow tensor-core verify block lays its rows out, per (query heads per KV head, head_dim)
#: and row band (2-3, 4-5, 6 and up): "unpacked" (a unit of warps per row), "packed" (the rows fill
#: the mma's head columns, the units stage alone) or "staged" (packed, with as many staging warps as
#: the rows would be units unpacked). Each entry is the layout whose worse cell against "unpacked"
#: was the better one in benchmarks/bench_verify_routes.py (K4V4 vq2, 48 layers each on its own
#: cache, graph replay, best over splits x tile, contexts 640 and 4096) on an RTX 4000 Ada (sm_89);
#: an entry is never slower than "unpacked" in a measured cell. A layout or head_dim not listed keeps
#: "unpacked" until it is timed (``TKV_VERIFY_ROW_PACK=on`` packs it for that timing).
_VERIFY_BLOCK_LAYOUT: dict[tuple[int, int], dict[int, str]] = {
    (1, 128): {2: "staged", 4: "staged", 6: "packed"},
    (2, 256): {2: "staged", 4: "staged", 6: "staged"},
    (3, 128): {2: "staged", 4: "staged", 6: "packed"},
    (4, 128): {2: "staged", 4: "staged", 6: "packed"},
    (6, 256): {2: "unpacked", 4: "staged", 6: "staged"},
}


def verify_mma_block_layout(rows: int, gqa_ratio: int, vec_size: int) -> str:
    """ "unpacked", "packed" or "staged" for a narrow verify CTA of ``rows`` rows.

    ``TKV_VERIFY_ROW_PACK``: ``off`` is always "unpacked"; ``on`` packs wherever packing holds the
    rows in fewer units than a unit per row, staged as ``TKV_VERIFY_STAGE_WARPS`` says; ``auto`` (the
    default) reads :data:`_VERIFY_BLOCK_LAYOUT`. Packing that saves no unit (two rows of a six-head
    group are two units either way) only splits a row's heads across two warps, so it is never taken.
    """
    mode = str(tkv_flags().verify_row_pack)
    rows, gqa = int(rows), int(gqa_ratio)
    if mode == "off" or gqa >= 8 or (rows * gqa + 7) // 8 >= rows * verify_mma_head_groups(gqa):
        return "unpacked"
    stage = int(tkv_flags().verify_stage_warps)
    if mode == "on":
        return "staged" if stage else "packed"
    plan = _VERIFY_BLOCK_LAYOUT.get((gqa, 32 * int(vec_size)), {})
    layout = plan.get(max((b for b in plan if b <= rows), default=0), "unpacked")
    return "packed" if layout == "staged" and not stage else layout


def verify_mma_row_pack(rows: int, gqa_ratio: int, vec_size: int) -> bool:
    """Whether a narrow verify CTA of ``rows`` rows packs them into its head columns (the kernel's
    ``TQ_VERIFY_PACK``)."""
    return verify_mma_block_layout(rows, gqa_ratio, vec_size) != "unpacked"


def verify_mma_units(rows: int, gqa_ratio: int, vec_size: int) -> int:
    """Warps per token group that hold state in a narrow verify CTA of ``rows`` rows
    (``tq_verify_mma_groups``)."""
    if verify_mma_row_pack(rows, gqa_ratio, vec_size):
        return (int(rows) * int(gqa_ratio) + 7) // 8
    return int(rows) * verify_mma_head_groups(gqa_ratio)


def verify_mma_group_warps(rows: int, gqa_ratio: int, vec_size: int) -> int:
    """Warps per token group a narrow verify CTA of ``rows`` rows asks for before the 1024-thread cap:
    its units, or the staging warps a "staged" block keeps beside them. The tile width is picked on
    this count, so a staged block keeps the width its rows had unpacked."""
    units = verify_mma_units(rows, gqa_ratio, vec_size)
    if verify_mma_block_layout(rows, gqa_ratio, vec_size) != "staged":
        return units
    want = int(tkv_flags().verify_stage_warps)
    if want < 0:
        want = int(rows) * verify_mma_head_groups(gqa_ratio)
    return max(units, want)


def verify_mma_stage_warps(rows: int, gqa_ratio: int, vec_size: int, tile_tokens: int) -> int:
    """Staging warps per token group of a narrow verify CTA (``TQ_VERIFY_STAGE_WARPS``): 0 when the
    units stage alone. A "staged" block keeps as many as its rows would be units unpacked, or
    ``TKV_VERIFY_STAGE_WARPS`` when that names a count; either is held to the 1024-thread CTA."""
    if verify_mma_block_layout(rows, gqa_ratio, vec_size) != "staged":
        return 0
    want = int(tkv_flags().verify_stage_warps)
    if want < 0:
        want = int(rows) * verify_mma_head_groups(gqa_ratio)
    groups = min(8, max(1, int(tile_tokens) // 4))
    want = min(want, 32 // groups)
    return want if want > verify_mma_units(rows, gqa_ratio, vec_size) else 0


def verify_mma_smem_bytes(
    rows: int,
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    k_bit_width: int = 4,
    v_bit_width: int = 4,
    *,
    loader_kind: str = "codec",
) -> int:
    "Return shared-memory usage for a narrow verify CTA."
    d = 32 * int(vec_size)
    units = verify_mma_units(rows, gqa_ratio, vec_size)
    groups = min(8, max(1, int(tile_tokens) // 4))
    if loader_kind == "bypass":
        group = 3 * 16 * (d + 8) * 2
        fit = max(1, (verify_mma_smem_budget() - 3 * 1024) // group)
        groups = min(groups, fit)
        codec = 0
    else:
        row_bytes = (4 * int(vec_size) * (int(k_bit_width) + int(v_bit_width)) + 8 + 15) // 16 * 16
        group = 2 * 16 * (d + 8) * 2 + 2 * 16 * row_bytes
        cent = sum(4**bw if bw <= 4 else 2**bw for bw in (int(k_bit_width), int(v_bit_width)))
        codec = (4 * cent + 15) // 16 * 16
    qf = units * (d // 8) * 32 * 4
    scratch = groups * units * 8 * 20 * 4
    state = 2 * groups * units * 8 * 4
    return groups * group + codec + qf + scratch + state


def verify_mma_row_tile(
    block_m: int,
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    k_bit_width: int = 4,
    v_bit_width: int = 4,
    *,
    loader_kind: str = "codec",
) -> int:
    "Return the narrow tensor-core verify rows per CTA."
    groups = min(8, max(1, int(tile_tokens) // 4))
    if loader_kind == "bypass":
        d = 32 * int(vec_size)
        fit = max(1, (verify_mma_smem_budget() - 3 * 1024) // (3 * 16 * (d + 8) * 2))
        groups = min(groups, fit)
    budget = verify_mma_smem_budget()
    for r in range(int(block_m), 0, -1):
        if int(block_m) % r:
            continue
        if groups * verify_mma_units(r, gqa_ratio, vec_size) <= 32 and (
            verify_mma_smem_bytes(
                r,
                gqa_ratio,
                vec_size,
                tile_tokens,
                k_bit_width,
                v_bit_width,
                loader_kind=loader_kind,
            )
            <= budget
        ):
            return r
    # Not even one row fits this tile's token groups: verify_mma_on (given
    # the tile) builds the SIMT verify for it instead, one row per CTA
    # (verify_mma_tile_decline), so only a caller asking for the body by
    # hand reaches the launcher's SMEM check.
    return 1


def verify_packed_smem_bytes(
    block_m: int, gqa_ratio: int, vec_size: int, *, int8: bool = False
) -> int:
    """Return the packed stream-K verify CTA's dynamic shared memory (TqSkvShape at its
    defaults; ``int8``: the int8 arithmetic's). Every build of the body static_asserts this
    value against its own ``TqSkvShapeFor::kSmem`` (``TQ_SKV_SMEM_HOST``), so it cannot drift
    from the kernel."""
    d = 32 * int(vec_size)
    slice_ = d if d <= 128 else 128
    dw, nj = d // slice_, slice_ // 16
    nt = (int(block_m) * int(gqa_ratio) + 7) // 8
    reuse_nt = d == 256 and nt == 6
    hgl_max = max(1, (96 if reuse_nt else 64) // (4 * nj))
    ns = (nt + hgl_max - 1) // hgl_max
    gw = dw * ns
    groups = min(max(1, 12 // gw), 2 if reuse_nt else 4)
    row_b = (2 * 4 * int(vec_size) * 4 + 8 + 15) // 16 * 16
    xbuf = nt * dw * 8 * 20
    region = groups * (3 * 16 * row_b + 2 * xbuf * 4)
    # Q's words: one per (QK k-step, word, lane); the int8 arithmetic's k-step is 32 wide.
    k_steps = slice_ // (32 if int8 else 16)
    return 2 * 256 * 4 + nt * dw * 2 * k_steps * 32 * 4 + region


def verify_packed_block(
    block_m: int,
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    *,
    streamk: bool,
    logical_head_dim: int,
    score_mod: bool,
    oscar_out: bool,
    int8: bool = False,
) -> bool:
    """Whether the packed stream-K verify (_turbo_attn_verify_packed.cuh) takes
    a whole block of this codec shape, on a launch whose verify is the stream-K
    body (:func:`verify_streamk_on`): it keys rows by its own shared memory, not
    the split body's per-row tile."""
    d = 32 * int(vec_size)
    return (
        bool(streamk)
        and int(block_m) > 1
        and int(k_bit_width) == 4
        and int(v_bit_width) == 4
        and d % 64 == 0
        and d <= 256
        and int(logical_head_dim) == d
        and mma_fast()
        and not score_mod
        and verify_packed_smem_bytes(block_m, gqa_ratio, vec_size, int8=int8)
        <= verify_mma_smem_budget()
    )


def verify_bake_builds(
    row_tile: int,
    block_m: int,
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    *,
    ring: int,
    capabilities: tuple[tuple[int, int] | None, ...],
    logical_head_dim: int,
    score_mod: bool,
    oscar_out: bool,
) -> list[tuple[bool, bool, int]]:
    """``(streamk, streamk_int8, row_tile)`` of every codec verify build a card of the bake's
    architectures launches for the shape (:func:`verify_streamk_arith_builds`), the packed
    body's whole block where :func:`tq_splitk_batch_mtp_decode` takes it."""
    choices = sorted(
        {
            arith
            for cap in capabilities or (None,)
            for arith in verify_streamk_arith_builds(
                vec_size, block_m, gqa=gqa_ratio, ring=ring, capability=cap
            )
        }
    )
    builds = []
    for streamk, streamk_int8 in choices:
        rt = int(row_tile)
        if (
            streamk
            and rt < int(block_m)
            and _verify_mma_shape(gqa_ratio, vec_size)
            and verify_packed_block(
                block_m,
                gqa_ratio,
                vec_size,
                k_bit_width,
                v_bit_width,
                streamk=True,
                logical_head_dim=logical_head_dim,
                score_mod=score_mod,
                oscar_out=oscar_out,
                int8=streamk_int8,
            )
        ):
            rt = int(block_m)
        builds.append((streamk, streamk_int8, rt))
    return builds


def verify_mma_tile_decline(
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    k_bit_width: int,
    v_bit_width: int,
    *,
    loader_kind: str = "codec",
) -> str | None:
    "Return why the narrow tensor-core verify cannot run at this tile width, or None if eligible."
    need = verify_mma_smem_bytes(
        1,
        gqa_ratio,
        vec_size,
        tile_tokens,
        k_bit_width,
        v_bit_width,
        loader_kind=loader_kind,
    )
    budget = verify_mma_smem_budget()
    if need <= budget:
        return None
    groups = min(8, max(1, int(tile_tokens) // 4))
    return (
        f"tile_tokens={int(tile_tokens)} ({groups} token groups) at head_dim "
        f"{32 * int(vec_size)} K{int(k_bit_width)}V{int(v_bit_width)} gqa {int(gqa_ratio)} needs "
        f"{need} B of SMEM for one row, over the {budget} B verify budget"
    )


def verify_mma_on(
    gqa_ratio: int,
    *,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    smem_half: int,
    emit_aging_scores: bool,
    loader_kind: str,
    fuse_q_rot: bool = False,
    ring: int = 0,
    layout_ok: bool = True,
    tile_tokens: int | None = None,
) -> bool:
    "Whether an MTP verify build uses the narrow tensor-core body."
    is_bypass = loader_kind == "bypass"
    return (
        bool(_VERIFY_MMA)
        and bool(layout_ok)
        and (
            tile_tokens is None
            or verify_mma_tile_decline(
                gqa_ratio,
                vec_size,
                tile_tokens,
                k_bit_width,
                v_bit_width,
                loader_kind=loader_kind,
            )
            is None
        )
        and (is_bypass or bool(int(smem_half or 0)))
        and loader_kind in ("codec", "bypass")
        and not emit_aging_scores
        and not fuse_q_rot
        and int(vec_size) in _VERIFY_MMA_VECS
        and int(gqa_ratio) <= _VERIFY_MMA_MAX_GQA
        and _mma_shape_decline(
            gqa_ratio,
            use_nsmem=False,
            emit_aging_scores=emit_aging_scores,
            loader_kind=loader_kind,
            vec_size=vec_size,
            k_bit_width=k_bit_width,
            v_bit_width=v_bit_width,
            smem_half=smem_half,
            fuse_q_rot=fuse_q_rot,
        )
        is None
    )


def _mma_shape_decline(
    gqa_ratio: int,
    *,
    use_nsmem: bool,
    emit_aging_scores: bool,
    loader_kind: str,
    vec_size: int | None,
    k_bit_width: int | None,
    v_bit_width: int | None,
    smem_half: int | None,
    fuse_q_rot: bool,
    logical_head_dim: int | None = None,
) -> str | None:
    """The build conditions the tensor-core bodies share (``tq_decode_mma_on``)."""
    if loader_kind not in ("codec", "bypass"):
        return f"loader={loader_kind} (only codec, bypass)"
    if use_nsmem:
        return "register-only walk requested"
    if not 1 <= int(gqa_ratio) <= 16:
        return f"gqa={int(gqa_ratio)} (only 1..16)"
    if loader_kind == "bypass":
        # The raw slab at any physical width 32..256 (the codec's widths are
        # its own: 64, 128, 256); its rows copy in 16-, 8- or 4-byte chunks
        # (bypass_mma_chunk), so a logical head of whole 4-byte words.
        if vec_size is not None and not 1 <= int(vec_size) <= 8:
            return f"bypass head_dim={32 * int(vec_size)} (only 32..256)"
        if logical_head_dim is not None and int(logical_head_dim) % 2:
            return f"bypass logical head_dim={int(logical_head_dim)} (odd: rows not 4-byte words)"
        return None
    if vec_size is not None and int(vec_size) not in (2, 4, 8):
        return f"head_dim={32 * int(vec_size)} (only 64, 128, 256)"
    for bw in (k_bit_width, v_bit_width):
        if bw is None:
            continue
        if not 2 <= int(bw) <= 8 or (
            vec_size is not None and (32 * int(vec_size) * int(bw) // 8) % 8 != 0
        ):
            return f"bit_width={int(bw)} (code rows not 8-byte chunks)"
    return None


_MMA_DECLINES_REPORTED: set[str] = set()


def decode_mma_eligible(gqa_ratio: int, **kw) -> bool:
    "Whether a single-token build can use the tensor-core body."
    reason = decode_mma_decline_reason(gqa_ratio, **kw)
    if reason is not None and decode_hpw_override() == DECODE_HPW_MMA:
        if reason not in _MMA_DECLINES_REPORTED:
            _MMA_DECLINES_REPORTED.add(reason)
            logger.debug("[tkv decode] tensor-core body declined: %s -> SIMT body", reason)
    return reason is None


def decode_hpw_eligible(
    hpw: int,
    gqa_ratio: int,
    *,
    tile_tokens: int,
    use_nsmem: bool,
    emit_aging_scores: bool,
    loader_kind: str,
    **mma_axes,
) -> bool:
    "Whether a single-token build runs the requested heads per warp."
    h = int(hpw)
    tt = int(tile_tokens)
    if h == DECODE_HPW_MMA:
        return decode_mma_eligible(
            gqa_ratio,
            tile_tokens=tt,
            use_nsmem=use_nsmem,
            emit_aging_scores=emit_aging_scores,
            loader_kind=loader_kind,
            **mma_axes,
        )
    return (
        h > 1
        and loader_kind == "codec"
        and not use_nsmem
        and not emit_aging_scores
        and int(gqa_ratio) % h == 0
        and tt <= 32
        and (tt & (tt - 1)) == 0
    )


def resolve_decode_hpw(
    hpw: int | None,
    gqa_ratio: int,
    *,
    tile_tokens: int,
    use_nsmem: bool,
    emit_aging_scores: bool,
    loader_kind: str,
    **mma_axes,
) -> int:
    "Resolve the heads-per-warp setting for a single-token build."
    kw = dict(
        tile_tokens=tile_tokens,
        use_nsmem=use_nsmem,
        emit_aging_scores=emit_aging_scores,
        loader_kind=loader_kind,
        **mma_axes,
    )
    vec = mma_axes.get("vec_size")
    if vec is not None and int(vec) >= 16 and decode_hpw_eligible(DECODE_HPW_MMA, gqa_ratio, **kw):
        return DECODE_HPW_MMA
    h = decode_hpw_override() or (1 if hpw is None else int(hpw))
    if h not in DECODE_HPW_VALUES:
        raise ValueError(f"hpw must be one of {DECODE_HPW_VALUES} (got {hpw!r})")
    # TKV_DECODE_MMA=0 keeps the build on the SIMT body even when the caller's
    # hpw is a table pick: a table swept with the tensor-core body allowed
    # names it, and serving that pick would silently ignore the flag.
    if h == DECODE_HPW_MMA and not decode_mma_allowed():
        return 1
    return h if decode_hpw_eligible(h, gqa_ratio, **kw) else 1


def decode_hpw(
    gqa_ratio: int,
    *,
    tile_tokens: int,
    use_nsmem: bool,
    emit_aging_scores: bool,
    loader_kind: str,
    hpw: int | None = None,
    **mma_axes,
) -> int:
    "Return the heads per warp used by a single-token build."
    return resolve_decode_hpw(
        hpw,
        gqa_ratio,
        tile_tokens=tile_tokens,
        use_nsmem=use_nsmem,
        emit_aging_scores=emit_aging_scores,
        loader_kind=loader_kind,
        **mma_axes,
    )


def decode_mma_sliced(
    hpw: int,
    tile_tokens: int,
    *,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    smem_half: int,
    vq_mode_k: bool,
    vq_mode_v: bool,
    loader_kind: str,
    gqa_ratio: int,
    fuse_q_rot: bool,
    emit_aging_scores: bool,
    logical_head_dim: int | None = None,
) -> bool:
    "Whether the tensor-core decode uses the sliced path."
    return (
        int(hpw) == DECODE_HPW_MMA
        and int(tile_tokens) == 2
        and loader_kind == "codec"
        and not int(smem_half)
        and bool(_DECODE_MMA_DIRECT)
        and bool(vq_mode_k)
        and bool(vq_mode_v)
        and int(k_bit_width) == 4
        and int(v_bit_width) == 4
        and int(vec_size) in (2, 4, 8)
        and int(gqa_ratio) <= 8
        and not fuse_q_rot
        and not emit_aging_scores
        and (logical_head_dim is None or int(logical_head_dim) == 32 * int(vec_size))
    )


def decode_mma_live_splits(
    num_splits: int,
    scan_len: int,
    *,
    step_tokens: int,
    rows: int,
    num_sms: int,
    sliding_range: bool = False,
    wide: bool = False,
) -> int:
    "Return the number of launched splits walked by the tensor-core body."
    ns = max(1, int(num_splits))
    n = int(scan_len)
    if n <= 0:
        return 1
    step = int(step_tokens)
    if sliding_range:
        return max(1, min(ns, -(-n // step)))
    by4 = -(-n // (4 * step))
    by2 = -(-n // (2 * step))
    by1 = -(-n // step)
    fill = -(-2 * int(num_sms) // max(1, int(rows)))
    eff = by4 if by4 >= fill else min(by1 if (wide or by2 < fill) else by2, fill)
    return max(1, min(ns, eff))


def decode_cta_threads(
    gqa_ratio: int,
    hpw: int,
    tile_tokens: int,
    vec_size: int | None = None,
    *,
    sliced: bool = False,
) -> int:
    "Return the thread count for a single-token decode CTA."
    if int(hpw) == DECODE_HPW_MMA and sliced and vec_size is not None:
        return 32 * max(1, int(vec_size) // 2)
    if int(hpw) == DECODE_HPW_MMA and vec_size is not None and int(vec_size) >= 16:
        # The wide body (tq_decode_mma_warps): four 128-dim slices per token
        # group and head group.
        return 32 * 4 * wide_token_groups(gqa_ratio, tile_tokens) * wide_head_groups(gqa_ratio)
    if int(hpw) == DECODE_HPW_MMA:
        return 32 * min(8, max(1, int(tile_tokens) // 4))
    return 32 * int(gqa_ratio) // int(hpw)


def _read_headpack_flag() -> int:
    "Read and validate the decode headpack flag."
    raw = tkv_flags().decode_headpack
    if raw not in ("0", "1"):
        raise ValueError(f"TKV_DECODE_HEADPACK must be '0' or '1' (got {raw!r}).")
    if raw == "1":
        _warn_simt_flag("TKV_DECODE_HEADPACK", raw)
    return int(raw)


_HEADPACK_ENABLED = _read_headpack_flag()


def resolve_headpack(eligible: bool, override: bool | None) -> bool:
    "Resolve whether an eligible build uses head packing."
    if not eligible:
        return False
    return bool(_HEADPACK_ENABLED if override is None else override)


def headpack_eligible(
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    *,
    tile_tokens: int,
    use_nsmem: bool,
    emit_aging_scores: bool,
    smem_half: int,
    logical_head_dim: int,
    fuse_oscar_q: bool,
    loader_kind: str,
    ring: int,
    score_mod: bool = False,
) -> bool:
    "Whether a single-token build can use head-packed phase one."
    g = int(gqa_ratio)
    if loader_kind != "codec" or use_nsmem or emit_aging_scores or int(ring) or score_mod:
        return False
    if int(smem_half) != 1:
        return False
    if g < 1 or g > 32 or (g & (g - 1)):
        return False
    if int(tile_tokens) % (32 // g) or int(tile_tokens) > 32:
        return False
    v = int(vec_size)
    if v % 2 or v > 8 or (v * int(k_bit_width)) % 8 or (v * int(v_bit_width)) % 8:
        return False
    return int(logical_head_dim) == v * 32 or bool(fuse_oscar_q)


#: ``device index -> capability``, read from torch once per device.
_CAPABILITY_CACHE: dict[int, tuple[int, int]] = {}


def _capability_cached(device: torch.device) -> tuple[int, int]:
    """``torch.cuda.get_device_capability(device)``, once per device index; a traced call asks torch."""
    if torch.compiler.is_compiling():
        return tuple(torch.cuda.get_device_capability(device))
    idx = device.index if device.index is not None else torch.cuda.current_device()
    cap = _CAPABILITY_CACHE.get(idx)
    if cap is None:
        cap = _CAPABILITY_CACHE[idx] = tuple(torch.cuda.get_device_capability(idx))
    return cap


def _num_sms_cached(device: torch.device) -> int:
    idx = device.index if device.index is not None else 0
    n = _NUM_SMS_CACHE.get(idx)
    if n is None:
        n = int(torch.cuda.get_device_properties(idx).multi_processor_count)
        _NUM_SMS_CACHE[idx] = n
    return n


# TQ-codec num_splits fallback heuristic: closed-form occupancy target
# with an Sk-conditional floor, keyed on (batch, num_kv_heads,
# max_seq_len, num_sms). The form is bit-width-agnostic; the constants are
# a packed-codec calibration, so a slab with a different per-token byte
# cost gets the ``occupancy_only`` arm instead.
#
# This fires whenever a caller passes num_splits=None. The TKV-codec
# decode path never does — it resolves picks from the table-driven
# autotune, keyed on the full codec config. The raw-bf16 bypass decode
# path DOES reach here in production; see ``tkv/runtime/bypass_bf16.py``.
#
# The ceiling matches the production ladders
# (`tkv/runtime/autotune.py::_AUTOTUNE_SPLITS` and `_LENGTH_AWARE_LADDER`),
# which ``test_ceiling_matches_production_ladders`` in
# tests/test_decode_static_splits_ceiling.py pins; the rest of that file
# pins the pick each regime must land in, and is what a change to these
# constants has to be re-run against.
#
# Occupancy target for the auto split pick: waves of CTAs the grid should
# cover. Too few and the grid does not fill the device at low batch, where
# the codec arm is latency-bound rather than bandwidth-bound; too many and
# the phase-2 reduce dominates for SHORT contexts (see the
# ``_tq_pick_num_splits`` docstring for why LONG contexts differ).
_TQ_AUTO_TARGET_WAVES = 4
_TQ_AUTO_CEIL = 256
_TQ_AUTO_TOKENS_PER_SPLIT_SHORT = 32  # Sk <= 1024
_TQ_AUTO_TOKENS_PER_SPLIT_LONG = 64  # Sk > 1024
_TQ_AUTO_SHORT_SK_THRESHOLD = 1024
_TQ_AUTO_FLOOR_LO = 8  # Sk <= _TQ_AUTO_FLOOR_LO_SK
_TQ_AUTO_FLOOR_HI = 16  # otherwise
_TQ_AUTO_FLOOR_LO_SK = 512

# Loaders whose KV slot is raw bf16 at full head_dim rather than a packed
# codec payload, and whose split pick therefore takes the ``occupancy_only``
# calibration on :func:`_tq_pick_num_splits`. Full-attention only: a sliding
# window bounds the K-walk below ``max_seq_len``, which neither calibration
# models.
_TQ_OCCUPANCY_ONLY_LOADERS = frozenset({"bypass"})

# Closed form for the bypass loader on the tensor-core body, which sizes its
# splits from the live length in-kernel and reads ``num_splits`` as a
# ceiling. The pick is two waves of CTAs: one CTA per SM leaves the walk
# latency-bound below that. Measured on a 4090 (MiniCPM D=128, GQA 8, tile 8,
# length-balanced work list, one layer): two waves is the best split count or
# within 0.6% of it at batch 1-256 (Matrix A c64/c256 lengths) and at
# 1x16384, 1x32768 and 1x131072, where one wave cost 34%, 52% and 0%, and
# 20-54% at batch 8-16, 3% at batch 32. The SIMT calibration's four waves at
# tile 4 cost more again.
_TQ_BYPASS_MMA_TILE_TOKENS = 8


def _bypass_mma_closed_form(loader, sliding_window: int, hpw: int | None) -> bool:
    """True when a bypass decode with no measured pick asks for the
    tensor-core body (the caller's ``hpw`` or the ``TKV_DECODE_HPW`` pin)."""
    if sliding_window > 0 or loader.loader_name not in _TQ_OCCUPANCY_ONLY_LOADERS:
        return False
    return (decode_hpw_override() or int(hpw or 0)) == DECODE_HPW_MMA


class SplitUnitsExceeded(RuntimeError):
    """A decode pick would allocate more split-K partials than were reserved."""


def check_split_units(batch: int, num_splits: int, max_split_units: int) -> None:
    "Raise if a decode launch exceeds its reserved partial-row limit."
    units = int(batch) * (int(num_splits) + 1)
    if units > int(max_split_units):
        raise SplitUnitsExceeded(
            f"split-K decode at batch {batch} x {num_splits} split(s) needs {units} partial "
            f"row(s), above the {max_split_units} the caller reserved scratch for. The "
            "reserve was sized from the decode table's picks; a pick outside them means the "
            "table or the dispatch changed after the reserve was taken."
        )


_TQ_BYPASS_MMA_WAVES = 2


def _tq_pick_num_splits_bypass_mma(batch: int, num_kv_heads: int, num_sms: int) -> int:
    "Return the power-of-two split count targeting two CTA waves."
    ctas = _TQ_BYPASS_MMA_WAVES * int(num_sms)
    target = max(1, -(-ctas // max(1, int(batch) * int(num_kv_heads))))
    p = 1
    while p < target:
        p <<= 1
    return min(p, _TQ_AUTO_CEIL)


# Diagnostic: see ``TKV_LOG_RESOLVED_SPLITS`` in ``tkv/config.py``.
_LOG_RESOLVED_SPLITS = bool(tkv_flags().log_resolved_splits)
_RESOLVED_SPLITS_SEEN: set[tuple] = set()


def _tq_pick_num_splits(
    batch: int,
    num_kv_heads: int,
    max_seq_len: int,
    num_sms: int,
    *,
    occupancy_only: bool = False,
) -> int:
    "Choose the split count for a decode launch."
    if batch <= 0 or num_kv_heads <= 0 or num_sms <= 0:
        return 1
    grid_per_split = batch * num_kv_heads
    target = (_TQ_AUTO_TARGET_WAVES * num_sms + grid_per_split - 1) // grid_per_split
    p = 1
    while p < target:
        p <<= 1
    if occupancy_only:
        occ = p
    else:
        floor = _TQ_AUTO_FLOOR_LO if max_seq_len <= _TQ_AUTO_FLOOR_LO_SK else _TQ_AUTO_FLOOR_HI
        occ = max(floor, p)
    if max_seq_len <= _TQ_AUTO_SHORT_SK_THRESHOLD:
        cap_by_tokens = max(2, max_seq_len // _TQ_AUTO_TOKENS_PER_SPLIT_SHORT)
        splits = min(occ, cap_by_tokens, _TQ_AUTO_CEIL)
    elif occupancy_only:
        splits = min(occ, _TQ_AUTO_CEIL)
    else:
        cap_by_tokens = max(2, max_seq_len // _TQ_AUTO_TOKENS_PER_SPLIT_LONG)
        splits = min(_TQ_AUTO_CEIL, max(occ, cap_by_tokens))
    return max(1, splits)


# ────────────────────────────────────────────────────────────────────
# Unified template-policy kernel — production single-token + MTP decode.
# Provides BLOCK_M=1 (FullAttention | SWA) for both Loaders, AND
# BLOCK_M=2..12 (FullAttention | SWA, TkvDecodeLoader only) for MTP
# verification, all from the same .cu source via OutputPolicy_MTP<M>.
# MLA mapping is a future fold-in (different head-dim, RoPE-on-K-only).
# ────────────────────────────────────────────────────────────────────
_UNIFIED_CPP_HEADER = r"""
#include <torch/extension.h>
torch::Tensor tq_decode_unified_splitk(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int v_packed_off, int v_norm_off,
    int k_packed_dim, int v_packed_dim,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> aging_scores_out_opt,
    int aging_window_start,
    int w_track,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt,
    c10::optional<torch::Tensor> oscar_q_opt,
    c10::optional<torch::Tensor> oscar_out_opt,
    int vec_dequant,
    int reduce_groups,
    c10::optional<torch::Tensor> ring_q_opt,
    c10::optional<torch::Tensor> ring_s_opt,
    c10::optional<torch::Tensor> ring_tag_opt,
    int ring_w,
    int ring_entries,
    bool q_prerotated,
    int norm_stride,
    c10::optional<torch::Tensor> plan_opt);

torch::Tensor tq_decode_unified_splitk_bypass(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_off, int v_off,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt,
    int reduce_groups,
    c10::optional<torch::Tensor> plan_opt,
    float q_scale);
""".strip()


# Header for the MTP wrapper. Compiled separately because TQ_BLOCK_M is
# baked at compile time (one .so per M from 2 to _MTP_BLOCK_M_HARD_MAX); the
# single-token wrappers above are M=1-only and live in their own .so.
_UNIFIED_MTP_CPP_HEADER = r"""
#include <torch/extension.h>
torch::Tensor tq_decode_splitk_mtp(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids, torch::Tensor v_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int v_packed_off, int v_norm_off,
    int k_packed_dim, int v_packed_dim,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> aging_scores_out_opt,
    int aging_window_start,
    int w_track,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt,
    c10::optional<torch::Tensor> oscar_q_opt,
    c10::optional<torch::Tensor> oscar_out_opt,
    int vec_dequant,
    c10::optional<torch::Tensor> ring_q_opt,
    c10::optional<torch::Tensor> ring_s_opt,
    c10::optional<torch::Tensor> ring_tag_opt,
    int ring_w,
    int ring_entries,
    int norm_stride,
    int reduce_nwarps,
    c10::optional<torch::Tensor> page_token_mask_opt);

torch::Tensor tq_decode_splitk_mtp_bypass(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_off, int v_off,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> q_prescale_opt,
    float q_scale,
    int reduce_nwarps);
""".strip()


# Range-policy enum mirrored to the .cu file's TQ_RANGE_POLICY define.
_RANGE_FULL = 0
_RANGE_SWA = 1


# Cold-start TILE_TOKENS default, used when an ad-hoc caller (tests, NCU
# drivers) doesn't supply tile_tokens. The production hot path threads
# the autotune-table pick explicitly so this default never fires in
# serve. See `tkv/runtime/autotune.py::_AUTOTUNE_TILE_TOKENS` for the
# candidate set.
DEFAULT_TILE_TOKENS = 4

#: Per compiled-variant key: the ring build's minimum-blocks hint, measured once.
_RING_MINB: dict[tuple, int] = {}


def ring_build(loader) -> int:
    """``TQ_RING`` for ``loader``: 1 when it carries ring tensors, else 0."""
    return int(getattr(loader, "ring_q", None) is not None)


# MTP per-row ``s[block_m][TILE_TOKENS]`` register array. This budget bounds
# the shape-aware TILE_TOKENS pick on the shape of that array alone: per-row
# state grows with ``block_m * TT``, so the product is what the closed form is
# allowed to spend.
#
# It is NOT a spill predictor and must not be read as one. ptxas is the only
# authority on spill, and what it reports does not order by this product —
# pairs the budget refuses can be spill-free while pairs it allows spill,
# because block_m drives the footprint far harder than TT does and the
# register count is already pinned by ``__launch_bounds__``. The per-shape
# register ceilings and spill budgets live in
# ``tests/test_decode_codegen_fingerprint.py`` (``_MTP_SHAPES`` /
# ``_MTP_SPILL_BUDGETS``, plus ``test_mtp_spill_frontier_sm89`` for the
# clean/spill frontier); that gate, not this constant, is what reports what a
# given shape actually costs.
#
# Spilling is also not the same question as being slow: a wider tile that
# spills can still beat a narrower one that does not, and the width that wins
# moves with block_m — so no single relaxation of this bound lands on the
# optimum, and no closed form can. That is what the boot sweep is for:
# ``mtp_tile_tokens_candidates`` offers the wider widths at every block_m, and
# this closed form is only reached on the UNSWEPT fallback. Widening the
# candidate set the sweep draws from is the lever here; retuning this number
# is not.
_MTP_SPILL_BUDGET = 48  # NOT a spill predictor; see above
_MTP_TT_CAP = 16  # never exceed the single-token TILE_TOKENS cap

#: THE tile widths a decode launch and an MTP-verify launch may BOTH be
#: handed. One ladder, so the c=1 decode of a token and the verify row that
#: proposed it can name the same width.
#:
#: ``tile_tokens`` sets the width of the tile phase-1 folds into
#: ``(m, d, o)`` with a SINGLE rescale, so it fixes the grouping of a
#: non-associative fp32 reduction: unequal widths break decode/verify
#: bit-identity — and so speculative decoding's losslessness guarantee —
#: while still producing plausible output. A verify resolver returning whole
#: multiples of ``gqa_ratio`` and a single-token ladder of ``(4, 8, 16)`` need
#: not intersect at all — at ``gqa_ratio=6`` they do not, at any ``block_m``,
#: so no pick reconciles them and the only remedy left is the
#: ``TKV_ACCEPT_INVARIANT`` pin, which is default-off and also discards the
#: split-K and SMEM-dtype tuning. One shared ladder is what removes that
#: failure mode.
#:
#: Whole multiples of ``gqa_ratio`` are an OPTIMISATION, not a requirement.
#: ``gqa_ratio`` IS the kernel's warp count (``BDY``) and the tile fill
#: strides ``ty`` by ``BDY`` (``for (tit = ty; tit < TILE_TOKENS; tit +=
#: BDY)``), which is correct at ANY width — a width that is not a whole
#: multiple just costs the fill rounds of the multiple above. The only hard
#: bound in the kernel is the ``unsigned int`` per-row tile mask's 32 bits,
#: and :data:`_MTP_TT_CAP` is stricter.
#:
#: The spill budget is deliberately NOT a filter here. It bounds what the
#: closed form PREFERS, not what the kernel can run: the resolver already
#: returns ``block_m * TT > _MTP_SPILL_BUDGET`` whenever ``gqa_ratio``
#: demands it. A domain that narrowed with ``block_m`` would
#: put the two sides back in disjoint sets at large K.
SHARED_TILE_TOKENS = (4, 8, 16)


def tile_width_invariant() -> bool:
    "Whether decode and MTP verify use a shared tile width."
    return bool(tkv_flags().tile_width_invariant)


# Register-file geometry the row-tile pick reasons against, and the MTP
# kernel's ROW-INDEPENDENT register footprint (page walk, SMEM tile and
# codec pointers, loader state) — what is left of the launch-bounds cap
# after it is the budget for the per-row state.
_SM_REGS_PER_SM = 65536
_REG_ALLOC_GRANULARITY = 8
_MAX_REGS_PER_THREAD = 255
_MTP_NONROW_REGS = 32
# Each row group rescans the whole KV range, so a tile is only worth its
# extra passes while the group count stays small.
_MTP_MAX_ROW_GROUPS = 4


@lru_cache(maxsize=1)
def mtp_occupancy_axes() -> tuple[int, int]:
    "Return the MTP launch occupancy settings."
    f = tkv_flags()
    return int(f.mtp_min_blocks_per_sm), int(f.mtp_target_blocks)


@lru_cache(maxsize=1)
def mtp_smem_half() -> int:
    "Return the MTP codec tile dtype setting."
    return shared_smem_half()


def shared_smem_half() -> int:
    "Resolve the shared SMEM K/V tile dtype for decode and MTP verification."
    shared = int(_SMEM_HALF_ENABLED)
    override = int(tkv_flags().mtp_smem_half)
    if override < 0:
        return shared
    if override != shared:
        raise ValueError(
            f"TKV_MTP_SMEM_HALF={override} disagrees with "
            f"TKV_DECODE_SMEM_HALF={shared}. The two kernels stage the SAME "
            f"K/V tile dtype or a verify row cannot be bit-identical to the "
            f"c=1 decode of its own token — fp16 staging changes the values "
            f"attended to, not just the order they are summed in. Set both, "
            f"or leave TKV_MTP_SMEM_HALF at -1 to follow the decode flag."
        )
    return override


@lru_cache(maxsize=1)
def mtp_row_tile_flag() -> int:
    "Return the raw MTP row-tile setting."
    return int(tkv_flags().mtp_row_tile)


def mtp_reg_cap(block_size: int, min_blocks_per_sm: int) -> int:
    "Return the per-thread register limit under launch bounds."
    if int(min_blocks_per_sm) <= 0:
        return _MAX_REGS_PER_THREAD
    cap = _SM_REGS_PER_SM // (int(block_size) * int(min_blocks_per_sm))
    cap -= cap % _REG_ALLOC_GRANULARITY
    return min(_MAX_REGS_PER_THREAD, cap)


def mtp_row_state_regs(rows: int, vec_size: int, tile_tokens: int) -> int:
    "Return the per-thread register cost of MTP row state."
    return int(rows) * (2 * int(vec_size) + int(tile_tokens) + 2)


def mtp_row_tile_for_shape(
    block_m: int,
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    k_bit_width: int = 4,
    v_bit_width: int = 4,
) -> int:
    "Return the verify rows per CTA for an MTP shape."
    block_m = int(block_m)
    raw = mtp_row_tile_flag()
    # A tile the tensor-core body cannot fit builds the SIMT verify
    # (verify_mma_on given the tile) and keeps the body's "no row fits" tile
    # of 1 here: a valid SIMT build (fewest row registers), and the answer
    # the MTP autotune fingerprint (_mtp_row_tile_behaviour_id) was taken on.
    if raw <= 0 and _verify_mma_shape(gqa_ratio, vec_size):
        return verify_mma_row_tile(
            block_m, gqa_ratio, vec_size, tile_tokens, k_bit_width, v_bit_width
        )
    if raw == 0:
        return block_m
    divisors = [t for t in range(1, block_m + 1) if block_m % t == 0]
    if raw > 0:
        return max(t for t in divisors if t <= raw)
    min_blocks, _ = mtp_occupancy_axes()
    budget = mtp_reg_cap(32 * int(gqa_ratio), min_blocks) - _MTP_NONROW_REGS
    fits = [
        t
        for t in divisors
        if block_m // t <= _MTP_MAX_ROW_GROUPS
        and mtp_row_state_regs(t, vec_size, tile_tokens) <= budget
    ]
    return max(fits) if fits else block_m


def mtp_tile_tokens_for_shape(block_m: int, gqa_ratio: int, vec_size: int) -> int:
    "Return the closed-form tile width for an MTP verify shape."
    pref = _mtp_preferred_tile_tokens(block_m, gqa_ratio, vec_size)
    return _snap_to_shared(pref) if tile_width_invariant() else pref


def mtp_tile_tokens_domain_key(block_m: int, gqa_ratio: int, vec_size: int) -> str:
    "Return the tile-width resolver values used in the kernel-domain key."
    served = int(mtp_tile_tokens_for_shape(block_m, gqa_ratio, vec_size))
    simt = int(_mtp_simt_preferred_tile_tokens(block_m, gqa_ratio, vec_size))
    return f"{served},{simt}"


def _verify_mma_shape(gqa_ratio: int, vec_size: int) -> bool:
    "Whether a verify shape uses the tensor-core body."
    return (
        bool(_VERIFY_MMA)
        and int(vec_size) in _VERIFY_MMA_VECS
        and 1 <= int(gqa_ratio) <= _VERIFY_MMA_MAX_GQA
    )


def _mtp_preferred_tile_tokens(block_m: int, gqa_ratio: int, vec_size: int) -> int:
    "Return the preferred tile width for an MTP verify shape."
    if _verify_mma_shape(gqa_ratio, vec_size):
        # Warps per token group: the block's units, or its staging warps where it keeps more.
        units = verify_mma_group_warps(block_m, gqa_ratio, vec_size)
        if int(vec_size) >= 8:
            return 8 if units <= 8 else 4
        if units <= 4:
            return 16
        return 12 if units <= 10 else (8 if units <= 16 else 4)
    return _mtp_simt_preferred_tile_tokens(block_m, gqa_ratio, vec_size)


def _mtp_simt_preferred_tile_tokens(block_m: int, gqa_ratio: int, vec_size: int) -> int:
    "Return the SIMT verify's preferred tile width."
    base = int(gqa_ratio)
    if int(vec_size) < 8:
        return base
    ceiling = min(_MTP_TT_CAP, 2 * base)
    lifted = min(ceiling, max(base, _MTP_SPILL_BUDGET // int(block_m)))
    if int(block_m) * ceiling < _MTP_SPILL_BUDGET:
        return lifted
    snapped = base * (lifted // base)
    return snapped or lifted


def _snap_to_shared(preferred: int) -> int:
    "Return the nearest shared tile-width rung, preferring the wider rung on ties."
    pref = int(preferred)
    return min(SHARED_TILE_TOKENS, key=lambda t: (abs(t - pref), -t))


def mtp_reduce_nwarps_candidates() -> tuple[int, ...]:
    "Return the reduction warp counts available to MTP dispatch."
    wide = int(tkv_flags().mtp_reduce_nwarps)
    base = {1, wide}
    return tuple(sorted(base | _artifact_reduce_nwarps()))


def _artifact_reduce_nwarps() -> set[int]:
    "Return reduction warp counts declared by the offline artifact."
    try:
        from tkv.kernels.decode_tune import load_artifact

        return {v for v in load_artifact().declared_reduce_nwarps() if v > 0}
    except Exception:
        return set()


def mtp_tile_tokens_candidates(block_m: int, gqa_ratio: int, vec_size: int) -> tuple[int, ...]:
    "Return the selectable tile widths for an MTP shape."
    if not tile_width_invariant():
        return _mtp_own_tile_tokens_candidates(block_m, gqa_ratio, vec_size)
    return SHARED_TILE_TOKENS


def _mtp_own_tile_tokens_candidates(block_m: int, gqa_ratio: int, vec_size: int) -> tuple[int, ...]:
    "Return tile widths the MTP verify would tune independently."
    if _verify_mma_shape(gqa_ratio, vec_size):
        pref = _mtp_preferred_tile_tokens(block_m, gqa_ratio, vec_size)
        return tuple(sorted({pref, *_verify_mma_opened_widths(gqa_ratio, vec_size)}))
    base = int(gqa_ratio)
    if int(vec_size) < 8:
        return (base,)
    ceiling = min(_MTP_TT_CAP, 2 * base)
    cands = set(range(base, ceiling + 1, base))
    cands.add(ceiling)
    cands.add(int(_mtp_preferred_tile_tokens(block_m, gqa_ratio, vec_size)))
    return tuple(sorted(c for c in cands if 1 <= c <= _MTP_TT_CAP))


def _verify_mma_opened_widths(gqa_ratio: int, vec_size: int) -> tuple[int, ...]:
    "Return verify tile widths supported by the device's available shared memory."
    from tkv.kernels._smem_budget import SMEM_OPTIN_DEFAULT

    budget = verify_mma_smem_budget()
    narrow = SMEM_OPTIN_DEFAULT - _VERIFY_MMA_STATIC_MARGIN
    if budget <= narrow:
        return ()
    out = []
    for tt in range(4, _MTP_TT_CAP + 1, 4):
        need = verify_mma_smem_bytes(1, gqa_ratio, vec_size, tt, 8, 8)
        if narrow < need <= budget:
            out.append(tt)
    return tuple(out)


def mtp_tile_tokens_probe_widths(block_m: int, gqa_ratio: int, vec_size: int) -> tuple[int, ...]:
    "Return the tile widths timed by the MTP sweep."
    selectable = mtp_tile_tokens_candidates(block_m, gqa_ratio, vec_size)
    if not tile_width_invariant():
        return selectable
    pref = int(_mtp_preferred_tile_tokens(block_m, gqa_ratio, vec_size))
    widths = set(selectable)
    if 1 <= pref <= _MTP_TT_CAP:
        widths.add(pref)
    return tuple(sorted(widths))


def mtp_reduce_nwarps_for_shape(
    num_seqs: int, block_m: int, num_qo_heads: int, num_sms: int
) -> int:
    "Return the reduction warp count requested for an MTP shape."
    flags = tkv_flags()
    grid = int(num_seqs) * int(block_m) * int(num_qo_heads)
    if int(num_sms) and grid < int(flags.mtp_reduce_wave_threshold) * int(num_sms):
        return int(flags.mtp_reduce_nwarps)
    return 1


def accept_invariant_num_splits(flags) -> int:
    "Return the split count required by accept-invariant mode."
    s = int(flags.accept_invariant_splits)
    if s != 1:
        raise ValueError(
            f"TKV_ACCEPT_INVARIANT_SPLITS must be 1 when TKV_ACCEPT_INVARIANT "
            f"is set (got {s}). More than one split-K partition is not batch/"
            "tile invariant: the per-split boundaries shift with the verify "
            "block_m (per-row causal length + the sliding-window scan range), "
            "so the K+1 verify output stops being bit-identical to the M=1 "
            "decode. A single partition is the provably invariant configuration."
        )
    return 1


#: ``TQ_USE_NSMEM`` pin for the accept-invariant mode. The kernel folds a
#: whole tile into (m, d, o) with one rescale, so the float reduction
#: order now depends on the tile grouping. The MTP kernel has no
#: register-only variant (per-row pressure forbids it), so the M=1 decode
#: must take the cooperative-tile walk at EVERY head_dim for the two to
#: group tokens the same way — at D >= 512 the shape rule would otherwise
#: route decode to the per-token register walk and verify to the tiled
#: one. Costs the register-only path's speed at D >= 512, which is the
#: same class of trade the single-partition pin already makes.
ACCEPT_INVARIANT_USE_NSMEM = False

#: ``TILE_TOKENS`` pin for the accept-invariant mode — ONE value, read by
#: BOTH the single-token decode wrapper and the MTP-verify wrapper. It is
#: accept-critical, not a perf knob: the kernel folds a whole tile into
#: (m, d, o) with a single rescale, so the float reduction order is a
#: function of the tile width. Both tiled walks anchor ``loop_start`` at a
#: multiple of TILE_TOKENS, so equal widths give the two paths the same
#: token grouping — and unequal widths silently break bit-identity while
#: still producing plausible output. Sharing one constant is what keeps
#: the two pins from drifting apart.
ACCEPT_INVARIANT_TILE_TOKENS = DEFAULT_TILE_TOKENS


@dataclass(frozen=True)
class AcceptInvariantPins:
    "The launch settings fixed by accept-invariant mode."

    #: Split-K partitions. See :func:`accept_invariant_num_splits`.
    num_splits: int
    #: Tile width both tiled walks anchor on (:data:`ACCEPT_INVARIANT_TILE_TOKENS`).
    tile_tokens: int
    #: ``TQ_USE_NSMEM`` for the single-token walk (:data:`ACCEPT_INVARIANT_USE_NSMEM`).
    decode_use_nsmem: bool
    #: Phase-2 reduce warps the MTP-verify launch uses.
    mtp_reduce_nwarps: int
    #: MTP verify keeps the whole block on one CTA (no row tiling), so the
    #: compiled arithmetic is the instantiation the pin was verified against.
    mtp_row_tile_full_block: bool


def accept_invariant_pins(flags=None) -> AcceptInvariantPins | None:
    "Return the settings imposed by accept-invariant mode, or None when disabled."
    f = tkv_flags() if flags is None else flags
    if not f.accept_invariant:
        return None
    return AcceptInvariantPins(
        num_splits=accept_invariant_num_splits(f),
        tile_tokens=ACCEPT_INVARIANT_TILE_TOKENS,
        decode_use_nsmem=ACCEPT_INVARIANT_USE_NSMEM,
        mtp_reduce_nwarps=1,
        mtp_row_tile_full_block=True,
    )


def sm120_bypass_mma_spill_cell(
    arch: tuple[int, int],
    *,
    is_bypass: bool,
    head_dim: int,
    gqa_ratio: int,
    tile_tokens: int,
    hpw: int,
) -> bool:
    "Whether a decode configuration matches the known SM120 spill case."
    return (
        tuple(arch) >= (12, 0)
        and is_bypass
        and int(head_dim) == 256
        and int(gqa_ratio) in (4, 6, 8)
        and int(tile_tokens) == 4
        and int(hpw) == DECODE_HPW_MMA
    )


def validate_accept_invariant_decode_cell(
    arch: tuple[int, int],
    *,
    is_bypass: bool,
    head_dim: int,
    gqa_ratio: int,
    tile_tokens: int,
    hpw: int,
) -> None:
    """Refuse an accept-invariant pin that forces the known spilling cell."""
    if sm120_bypass_mma_spill_cell(
        arch,
        is_bypass=is_bypass,
        head_dim=head_dim,
        gqa_ratio=gqa_ratio,
        tile_tokens=tile_tokens,
        hpw=hpw,
    ):
        raise RuntimeError(
            "TKV_ACCEPT_INVARIANT pins the known-spilling SM120 D=256 "
            "bypass MMA tile_tokens=4 cell (8-byte local-memory spill); "
            "disable the invariant pin or use a spill-free tile"
        )


def _resolve_use_nsmem(vec_size: int, override: bool | None) -> bool:
    "Resolve the register-only decode setting, which is disabled."
    if override:
        raise ValueError(
            f"use_nsmem=True: the register-only decode walk was removed "
            f"(vec_size={vec_size}); head_dim 512 runs the tensor-core body"
        )
    return False


# Default __launch_bounds__ minBlocks hint for D <= 128 and the SWA range
# policy; production dispatch overrides per shape via the autotune table.
LEGACY_MIN_BLOCKS_PER_SM = 3

#: The ``__launch_bounds__`` minBlocks hints the decode autotuner sweeps: a
#: register-pressure cliff whose sign flips with head_dim, so per-shape. It lives
#: here because the register-spill gate must cover every hint the tuner can bake
#: into a build, and the kernels package may not import the tuner.
SWEPT_MIN_BLOCKS_PER_SM = (0, 3)

# Batch floor above which the D>=256 (vec_size>=8) untuned/cold-start default
# switches to the :data:`LEGACY_MIN_BLOCKS_PER_SM` hint. The hint caps ptxas
# registers so a second CTA can co-reside, which pays only once the grid is
# wide enough to supply that second block -- at a fixed (num_splits,
# tile_tokens) that is a function of BATCH, not of head_dim / gqa_ratio /
# seq_len / bit-width. So the line has to be scored against the SAME (splits,
# tile_tokens) pairing this default is actually used with:
# ``benchmarks/autotune_lbmb_followup.py`` times both hints per (B, ctx) on
# that cell's measured-best pairing, and is what a move to this floor has to
# be re-run against.
_MB_BATCH_FLOOR = 4


def default_decode_min_blocks_per_sm(vec_size: int, *, batch: int | None = None) -> int:
    "Return the default launch-bounds hint for a decode shape."
    if vec_size < 8:
        return LEGACY_MIN_BLOCKS_PER_SM
    if batch is None:
        return 0
    return LEGACY_MIN_BLOCKS_PER_SM if batch >= _MB_BATCH_FLOOR else 0


def resolve_decode_variant_flags(vec_size: int) -> tuple[int, int, int]:
    "Return the decode SMEM, reduction-chunk, and prefetch settings."
    reduce_nchunk = next(n for n in (8, 4, 2, 1) if n <= _REDUCE_NCHUNK and vec_size % n == 0)
    return shared_smem_half(), reduce_nchunk, _PREFETCH_ENABLED


def swa_decode_variant_flags() -> tuple[int, int, int]:
    "Return the compile-time settings for sliding-window decode."
    f = tkv_flags()
    smem_half = shared_smem_half() if f.accept_invariant or f.tile_width_invariant else 0
    return smem_half, 1, 0


def accept_invariant_decode_hpw() -> int:
    "Return heads per warp for decode under invariant modes."
    return DECODE_HPW_MMA if _VERIFY_MMA else 1


def unified_splitk_cache_name(
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    *,
    range_policy: int = _RANGE_FULL,
    emit_aging_scores: bool = False,
    fuse_q_rot: bool = False,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    tile_tokens: int = DEFAULT_TILE_TOKENS,
    decode_min_blocks_per_sm: int = 0,
    smem_half: int = 0,
    reduce_nchunk: int = 1,
    prefetch: int = 0,
    use_nsmem: bool | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    logical_head_dim: int | None = None,
    loader_kind: str = "codec",
    io_fp16: bool = False,
    ring: int = 0,
    headpack: bool | None = None,
    hpw: int | None = None,
    mma_layout_ok: bool = True,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
) -> str:
    "Return the on-disk name for a unified split-K kernel variant."
    use_nsmem = _resolve_use_nsmem(vec_size, use_nsmem)
    hpw = resolve_decode_hpw(
        hpw,
        gqa_ratio,
        tile_tokens=tile_tokens,
        use_nsmem=use_nsmem,
        emit_aging_scores=emit_aging_scores,
        loader_kind=loader_kind,
        vec_size=vec_size,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        smem_half=smem_half,
        fuse_q_rot=fuse_q_rot,
        ring=ring,
        logical_head_dim=logical_head_dim,
        layout_ok=mma_layout_ok,
    )
    # RangePolicy is unified (meta ABI 9): scan_lo and row_lo_for hoist
    # sliding_window > 0 at runtime with zero per-iter mask in either regime.
    # Power-of-two codec builds also serve OSCAR Q/out at runtime via the
    # already-resident kTqOscarRows/Wide kernels, so _oq1/_oo1 only distinguish
    # non-power-of-two exact heads (logical_head_dim != vec_size * 32).
    eff_logical = vec_size * 32 if logical_head_dim is None else int(logical_head_dim)
    if eff_logical == vec_size * 32:
        fuse_oscar_q = False
        fuse_oscar_out = False
    rng_tag = "full"
    nm_tag = "_smem"
    sh_tag = "_sh1" if smem_half else ""
    rc_tag = f"_rc{int(reduce_nchunk)}" if int(reduce_nchunk) != 1 else ""
    pf_tag = "_pf1" if prefetch else ""
    pf_tag += f"_hpw{hpw}" if hpw != 1 else ""
    pf_tag += "_mdf0" if hpw == DECODE_HPW_MMA and not _DECODE_MMA_DIRECT else ""
    pf_tag += (
        mma_precision_tag(wide=int(vec_size) >= _WIDE_MMA_VEC, bypass=loader_kind == "bypass")
        if hpw == DECODE_HPW_MMA
        else ""
    )
    ag_tag = "_ag1" if emit_aging_scores else ""
    fq_suffix = "_fq1" if fuse_q_rot else ""
    oscar_suffix = ("_oq1" if fuse_oscar_q else "") + ("_oo1" if fuse_oscar_out else "")
    lb_suffix = f"_lbmb{decode_min_blocks_per_sm}" if decode_min_blocks_per_sm > 0 else ""
    tt_tag = f"_tt{int(tile_tokens)}"
    # Per-side group-2 VQ tag: distinct .so per (vq_mode_k, vq_mode_v) combo
    # so an asymmetric K=vq/V=scalar variant never aliases the all-VQ or
    # scalar cache entry on disk.
    vq_tag = ("_vqk1" if vq_mode_k else "") + ("_vqv1" if vq_mode_v else "")
    logical_tag = (
        f"_d{int(logical_head_dim)}"
        if logical_head_dim is not None and int(logical_head_dim) != vec_size * 32
        else ""
    )
    loader_tag = f"_ld{loader_kind}"
    # The I/O element type is an ABI axis: the two arms take the same
    # POINTERS and differ only in the convert instruction, so a name that
    # did not carry it would let one arm load the other's .so and
    # reinterpret every Q / K / V / O element. Absent on the bf16 arm so
    # every name that exists today is unchanged.
    io_tag = "_fp16" if io_fp16 else ""
    # The head-packed phase 1 is opt-in, so the name marks the build that
    # runs it; every default build keeps the name it had.
    eligible = headpack_eligible(
        gqa_ratio,
        vec_size,
        k_bit_width,
        v_bit_width,
        tile_tokens=tile_tokens,
        use_nsmem=use_nsmem,
        emit_aging_scores=emit_aging_scores,
        smem_half=smem_half,
        logical_head_dim=vec_size * 32 if logical_head_dim is None else logical_head_dim,
        fuse_oscar_q=fuse_oscar_q,
        loader_kind=loader_kind,
        ring=ring,
        score_mod=bool(softcap or alibi or relbias),
    )
    hp_tag = "_hp1" if resolve_headpack(eligible, headpack) else ""
    return (
        f"tkv_unified_splitk_g{gqa_ratio}_v{vec_size}"
        f"_k{k_bit_width}_v{v_bit_width}_m1"
        f"_v1{nm_tag}_rng{rng_tag}{ag_tag}{fq_suffix}{oscar_suffix}{lb_suffix}"
        f"_gms1_mw8{tt_tag}{sh_tag}{rc_tag}{pf_tag}{vq_tag}{logical_tag}{loader_tag}{io_tag}"
        f"{f'_rg{int(ring)}' if ring else ''}{hp_tag}{score_mod_tag(softcap, alibi, relbias)}"
    )


def decode_artifact_id(
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    *,
    range_policy: int = _RANGE_FULL,
    fuse_q_rot: bool = False,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
    logical_head_dim: int | None = None,
) -> str | None:
    "Return the machine-code identity for a decode kernel variant."
    smem_half, reduce_nchunk, prefetch = resolve_decode_variant_flags(vec_size)
    return artifact_id(
        unified_splitk_cache_name(
            gqa_ratio,
            vec_size,
            k_bit_width,
            v_bit_width,
            range_policy=range_policy,
            fuse_q_rot=fuse_q_rot,
            fuse_oscar_q=fuse_oscar_q,
            fuse_oscar_out=fuse_oscar_out,
            tile_tokens=DEFAULT_TILE_TOKENS,
            decode_min_blocks_per_sm=default_decode_min_blocks_per_sm(vec_size),
            smem_half=smem_half,
            reduce_nchunk=reduce_nchunk,
            prefetch=prefetch,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
            softcap=softcap,
            alibi=alibi,
            relbias=relbias,
            logical_head_dim=logical_head_dim,
        )
    )


def decode_variant_id(
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    *,
    range_policy: int = _RANGE_FULL,
    fuse_q_rot: bool = False,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
    logical_head_dim: int | None = None,
) -> str | None:
    "Return the identity of a decode kernel variant from its compile inputs."
    try:
        import hashlib

        import torch

        smem_half, reduce_nchunk, prefetch = resolve_decode_variant_flags(vec_size)
        name = unified_splitk_cache_name(
            gqa_ratio,
            vec_size,
            k_bit_width,
            v_bit_width,
            range_policy=range_policy,
            fuse_q_rot=fuse_q_rot,
            fuse_oscar_q=fuse_oscar_q,
            fuse_oscar_out=fuse_oscar_out,
            tile_tokens=DEFAULT_TILE_TOKENS,
            decode_min_blocks_per_sm=default_decode_min_blocks_per_sm(vec_size),
            smem_half=smem_half,
            reduce_nchunk=reduce_nchunk,
            prefetch=prefetch,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
            softcap=softcap,
            alibi=alibi,
            relbias=relbias,
            logical_head_dim=logical_head_dim,
        )
        cuda = torch.version.cuda
        if cuda is None:
            return None
        cap = torch.cuda.get_device_capability() if torch.cuda.is_available() else None
        if cap is None:
            return None
        h = hashlib.sha256()
        h.update(name.encode())
        h.update(b"\0cuda\0")
        h.update(str(cuda).encode())
        h.update(b"\0torch\0")
        h.update(torch.__version__.encode())
        h.update(b"\0sm\0")
        h.update(f"{cap[0]}.{cap[1]}".encode())
        return h.hexdigest()[:16]
    except Exception:
        return None


def _compile_unified_splitk(
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    *,
    range_policy: int = _RANGE_FULL,
    emit_aging_scores: bool = False,
    emit_lse: bool = False,
    fuse_q_rot: bool = False,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    decode_min_blocks_per_sm: int = 3,
    tile_tokens: int = DEFAULT_TILE_TOKENS,
    smem_half: int = 0,
    reduce_nchunk: int = 1,
    prefetch: int = 0,
    use_nsmem: bool | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    logical_head_dim: int | None = None,
    loader_kind: str = "codec",
    io_fp16: bool = False,
    ring: int = 0,
    headpack: bool | None = None,
    hpw: int | None = None,
    mma_layout_ok: bool = True,
    device_only: bool = False,
    in_process: bool = False,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
):
    "Compile or retrieve a unified split-K decode kernel variant."
    # Not a build axis: from meta ABI 5 every build carries each split-K reduce both with and
    # without the LSE write, and the launch takes the form the caller's lse_out asks for
    # (tq_host::reduce_role). One module serves both, so one name and one key.
    emit_lse = False
    # Same per-side vq2 width guard the compress-store side applies, raised
    # from the shared helper so both entry points reject the identical set.
    check_vq2_bit_width(vq_mode_k, k_bit_width, "k")
    check_vq2_bit_width(vq_mode_v, v_bit_width, "v")
    logical_head_dim = vec_size * 32 if logical_head_dim is None else int(logical_head_dim)
    softcap = validate_softcap(softcap, "_compile_unified_splitk")
    alibi = bool(alibi)
    relbias = int(relbias)
    if loader_kind not in ("codec", "bypass"):
        raise ValueError(f"loader_kind must be 'codec' or 'bypass', got {loader_kind!r}")
    if fuse_q_rot and fuse_oscar_q:
        raise ValueError("Hadamard and OSCAR Q fusion are mutually exclusive")
    if (fuse_oscar_q or fuse_oscar_out) and loader_kind != "codec":
        raise ValueError("OSCAR fusion requires the codec loader")
    # Only the bypass arm carries the model's own bytes through to the
    # kernel; every codec path reconstructs through fp32 centroids and its
    # I/O is bf16 by construction (OSCAR's rotation matrices are bf16
    # tensors the wrapper type-checks, not something the element axis can
    # move).
    if io_fp16 and loader_kind != "bypass":
        raise ValueError(
            f"io_fp16 is a bypass-only axis (the codec reconstructs through "
            f"fp32 centroids), got loader_kind={loader_kind!r}"
        )
    # Meta ABI 9 collapses range_policy (unified scan_lo/row_lo_for hoist) and,
    # on power-of-two heads, OSCAR Q/out (runtime kTqOscarRows/Wide launches).
    range_policy = _RANGE_FULL
    if logical_head_dim == vec_size * 32:
        fuse_oscar_q = False
        fuse_oscar_out = False

    rng_tag = "full"
    use_nsmem = _resolve_use_nsmem(vec_size, use_nsmem)
    hpw_axes = dict(
        tile_tokens=tile_tokens,
        use_nsmem=use_nsmem,
        emit_aging_scores=emit_aging_scores,
        loader_kind=loader_kind,
        vec_size=vec_size,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        smem_half=smem_half,
        fuse_q_rot=fuse_q_rot,
        logical_head_dim=logical_head_dim,
    )
    hpw = resolve_decode_hpw(hpw, gqa_ratio, **hpw_axes, ring=ring, layout_ok=mma_layout_ok)
    if int(tile_tokens) < 4 and hpw != DECODE_HPW_MMA:
        # Tile widths below 4 are the tensor-core body's (width 2: its
        # head-dim-sliced walk); the SIMT tile loop is not built for them.
        raise ValueError(
            f"tile_tokens={int(tile_tokens)} runs only on the tensor-core body "
            f"(this build resolves to hpw={hpw})"
        )
    headpack = resolve_headpack(
        headpack_eligible(
            gqa_ratio,
            vec_size,
            k_bit_width,
            v_bit_width,
            tile_tokens=tile_tokens,
            use_nsmem=use_nsmem,
            emit_aging_scores=emit_aging_scores,
            smem_half=smem_half,
            logical_head_dim=logical_head_dim,
            fuse_oscar_q=fuse_oscar_q,
            loader_kind=loader_kind,
            ring=ring,
            score_mod=bool(softcap or alibi or relbias),
        ),
        headpack,
    )
    key = (
        gqa_ratio,
        vec_size,
        k_bit_width,
        v_bit_width,
        bool(use_nsmem),
        bool(emit_aging_scores),
        bool(emit_lse),
        bool(fuse_q_rot),
        bool(fuse_oscar_q),
        bool(fuse_oscar_out),
        int(decode_min_blocks_per_sm),
        rng_tag,
        int(tile_tokens),
        int(smem_half),
        int(reduce_nchunk),
        int(prefetch),
        bool(vq_mode_k),
        bool(vq_mode_v),
        logical_head_dim,
        loader_kind,
        bool(io_fp16),
        int(ring),
        bool(headpack),
        int(hpw),
        int(_DECODE_MMA_DIRECT) if hpw == DECODE_HPW_MMA else 1,
        (
            mma_fast(wide=int(vec_size) >= _WIDE_MMA_VEC, bypass=loader_kind == "bypass")
            if int(hpw) == DECODE_HPW_MMA
            else None
        ),
        *((("softcap", softcap),) if softcap else ()),
        *((("alibi",),) if alibi else ()),
        *((("relbias",) if relbias == 1 else ("relbias", "logits"),) if relbias else ()),
    )

    # A ring build keeps the ring-free build's occupancy: its minimum-blocks
    # hint is read off that build's register count (tkv.kernels._ring_occupancy).
    # The module is keyed on how the hint is set, never on its value: a value
    # is only known once the ring-free build exists in this process, and a
    # stubbed bake plan, a sharded bake and a boot that loads the baked
    # sibling must all name the same module. The sibling is the same
    # heads-per-warp build, and its CTA is ``decode_cta_threads`` threads:
    # registers from a different hpw, or the one-head CTA size, would derive a
    # hint for a kernel that is not the one being held.
    ring_hint = None
    if ring and not use_nsmem and loader_kind == "codec":
        from tkv.kernels._ring_occupancy import ring_min_blocks

        # The ring-free default takes a body the ring declines (head_dim 512),
        # so the sibling is pinned to the ring build's body: its own rule, so
        # these modules never share a key with one hinted off the other body.
        body_pinned = (
            mma_layout_ok
            and hpw != DECODE_HPW_MMA
            and resolve_decode_hpw(hpw, gqa_ratio, **hpw_axes, ring=0, layout_ok=True)
            == DECODE_HPW_MMA
        )
        ring_minb = _RING_MINB.get(key)
        if ring_minb is None:
            ring_free = _compile_unified_splitk(
                gqa_ratio,
                vec_size,
                k_bit_width,
                v_bit_width,
                range_policy=range_policy,
                emit_aging_scores=emit_aging_scores,
                emit_lse=emit_lse,
                fuse_q_rot=fuse_q_rot,
                fuse_oscar_q=fuse_oscar_q,
                fuse_oscar_out=fuse_oscar_out,
                decode_min_blocks_per_sm=decode_min_blocks_per_sm,
                tile_tokens=tile_tokens,
                smem_half=smem_half,
                reduce_nchunk=reduce_nchunk,
                prefetch=prefetch,
                use_nsmem=use_nsmem,
                vq_mode_k=vq_mode_k,
                vq_mode_v=vq_mode_v,
                logical_head_dim=logical_head_dim,
                loader_kind=loader_kind,
                io_fp16=io_fp16,
                ring=0,
                hpw=hpw,
                mma_layout_ok=mma_layout_ok and not body_pinned,
                softcap=softcap,
                alibi=alibi,
                relbias=relbias,
            )
            read = ring_min_blocks(
                ring_free,
                decode_cta_threads(
                    gqa_ratio,
                    hpw,
                    tile_tokens,
                    vec_size,
                    sliced=decode_mma_sliced(
                        hpw,
                        tile_tokens,
                        vec_size=vec_size,
                        k_bit_width=k_bit_width,
                        v_bit_width=v_bit_width,
                        smem_half=smem_half,
                        vq_mode_k=vq_mode_k,
                        vq_mode_v=vq_mode_v,
                        loader_kind=loader_kind,
                        gqa_ratio=gqa_ratio,
                        fuse_q_rot=fuse_q_rot,
                        emit_aging_scores=emit_aging_scores,
                        logical_head_dim=logical_head_dim,
                    ),
                ),
            )
            # An unhinted build is a module no bake produced (bakes read the
            # hint): a serving boot would compile it inside a request. Refused
            # here, where the warm builds it.
            if read == 0 and getattr(ring_free, "__file__", None):
                raise RuntimeError(
                    "s8 ring decode build: the ring-free build "
                    f"{getattr(ring_free, '__file__', '')} gave no register count "
                    "(no decode kernel in its machine code, or a compressed cubin "
                    "and no cuobjdump); refusing to build the hinted ring module "
                    "unhinted."
                )
            # No sibling binary (a plan's or another shard's stand-in): the hint
            # is unknown here, not zero. The module is still named, but it is
            # never compiled without the hint (_jit_common.refuse_unresolved),
            # so one key names one binary.
            ring_minb = max(int(decode_min_blocks_per_sm), read) if read else None
            if ring_minb is not None:
                _RING_MINB[key] = ring_minb
        ring_hint = ("rfb" if body_pinned else "rf", ring_minb)

    # VQ codebook (256-entry group-2) reinterprets the same centroids
    # buffer under a distinct N_K_CENT/N_V_CENT compile-time constant --
    # must never alias the scalar variant's cache entry or .so on disk.
    # ``vq_mode`` is threaded INTO unified_splitk_cache_name (not
    # appended to its result afterward) so decode_artifact_id /
    # decode_variant_id -- which must name this exact variant for
    # autotune lookup -- derive the identical string from the same
    # function instead of a second, independently-maintained mirror.
    cache_name = unified_splitk_cache_name(
        gqa_ratio,
        vec_size,
        k_bit_width,
        v_bit_width,
        range_policy=range_policy,
        emit_aging_scores=emit_aging_scores,
        fuse_q_rot=fuse_q_rot,
        fuse_oscar_q=fuse_oscar_q,
        fuse_oscar_out=fuse_oscar_out,
        tile_tokens=tile_tokens,
        decode_min_blocks_per_sm=decode_min_blocks_per_sm,
        smem_half=smem_half,
        reduce_nchunk=reduce_nchunk,
        prefetch=prefetch,
        use_nsmem=use_nsmem,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
        logical_head_dim=logical_head_dim,
        loader_kind=loader_kind,
        io_fp16=io_fp16,
        ring=ring,
        headpack=headpack,
        hpw=hpw,
        mma_layout_ok=mma_layout_ok,
        softcap=softcap,
        alibi=alibi,
        relbias=relbias,
    )
    entries = [
        "tq_decode_unified_splitk" if loader_kind == "codec" else "tq_decode_unified_splitk_bypass"
    ]
    builder, device = _decode_builder(
        alibi, relbias, entries, device_only=device_only, in_process=in_process
    )
    return builder(
        **device,
        cu_path=_UNIFIED_SPLITK_CU,
        cpp_header=with_score_mod_params(_UNIFIED_CPP_HEADER, alibi, relbias),
        exported_functions=entries,
        cache_name=cache_name,
        defines={
            "TQ_GQA_RATIO": gqa_ratio,
            "TQ_VEC_SIZE": vec_size,
            "TQ_K_BIT_WIDTH": k_bit_width,
            "TQ_V_BIT_WIDTH": v_bit_width,
            "TQ_BLOCK_M": 1,
            "TQ_EMIT_AGING_SCORES": emit_aging_scores,
            "TQ_EMIT_LSE": emit_lse,
            "TQ_FUSE_Q_ROT": fuse_q_rot,
            "TQ_FUSE_OSCAR_Q": fuse_oscar_q,
            "TQ_FUSE_OSCAR_OUT": fuse_oscar_out,
            "TQ_DECODE_MIN_BLOCKS_PER_SM": int(decode_min_blocks_per_sm),
            "TQ_RANGE_POLICY": int(range_policy),
            "TQ_TILE_TOKENS": int(tile_tokens),
            "TQ_SMEM_HALF": int(smem_half),
            "TQ_REDUCE_NCHUNK": int(reduce_nchunk),
            "TQ_PREFETCH": int(prefetch),
            "TQ_DECODE_HPW": 1 if hpw == DECODE_HPW_MMA else int(hpw),
            **(
                {
                    "TQ_DECODE_MMA": 1,
                    "TQ_DECODE_MMA_DIRECT": _DECODE_MMA_DIRECT,
                    **mma_precision_defines(
                        wide=int(vec_size) >= _WIDE_MMA_VEC, bypass=loader_kind == "bypass"
                    ),
                }
                if hpw == DECODE_HPW_MMA
                else {}
            ),
            "VQ_MODE_K": int(bool(vq_mode_k)),
            "VQ_MODE_V": int(bool(vq_mode_v)),
            "TQ_LOGICAL_HEAD_DIM": logical_head_dim,
            "TQ_COMPILE_CODEC": int(loader_kind == "codec"),
            "TQ_COMPILE_BYPASS": int(loader_kind == "bypass"),
            "TQ_IO_FP16": int(bool(io_fp16)),
            "TQ_RING": int(ring),
            "TQ_HEADPACK": int(headpack),
            **score_mod_defines(softcap, alibi, relbias),
        },
        derived_defines={"TQ_RING_MINB": ring_hint} if ring_hint else None,
        cache_dict=_unified_splitk_cache,
        key=key,
        kernel_label="unified split-K kernel",
        params_repr=(
            f"gqa_ratio={gqa_ratio} vec_size={vec_size} "
            f"k_bw={k_bit_width} v_bw={v_bit_width} block_m=1 "
            f"use_nsmem={use_nsmem} range={rng_tag} "
            f"emit_aging_scores={emit_aging_scores} "
            f"emit_lse={emit_lse} fuse_q_rot={fuse_q_rot} "
            f"fuse_oscar_q={fuse_oscar_q} fuse_oscar_out={fuse_oscar_out} "
            f"tile_tokens={int(tile_tokens)} io_fp16={bool(io_fp16)} hpw={int(hpw)}"
            f"{f' softcap={softcap}' if softcap else ''}{' alibi' if alibi else ''}{' relbias' if relbias else ''}"
        ),
    )


def _decode_builder(
    alibi: bool, relbias: int, entries: list[str], *, device_only: bool, in_process: bool
):
    "Return the builder and options for a decode variant."
    if device_only:
        from tkv.kernels._devmod import compile_device_kernel

        return compile_device_kernel, {}
    if in_process:
        return compile_kernel, {}

    def bind(path: str):
        from tkv.kernels import _devmod

        return _devmod.decode_variant(path, alibi=alibi, relbias=relbias, entries=entries)

    return compile_kernel, {"device_variant": bind}


def _get_unified_splitk_module(
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    *,
    range_policy: int = _RANGE_FULL,
    emit_aging_scores: bool = False,
    emit_lse: bool = False,
    fuse_q_rot: bool = False,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    tile_tokens: int = DEFAULT_TILE_TOKENS,
    min_blocks_per_sm: int | None = None,
    batch: int | None = None,
    smem_half: int = 0,
    reduce_nchunk: int = 1,
    prefetch: int = 0,
    use_nsmem: bool | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    logical_head_dim: int | None = None,
    loader_kind: str = "codec",
    io_fp16: bool = False,
    ring: int = 0,
    headpack: bool | None = None,
    hpw: int | None = None,
    mma_layout_ok: bool = True,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
):
    "Retrieve a single-token unified split-K module."
    if min_blocks_per_sm is None:
        # The tensor-core body's hint on either range (the sliding-window
        # ladder builds no other); else the SIMT defaults.
        if (
            resolve_decode_hpw(
                hpw,
                gqa_ratio,
                tile_tokens=tile_tokens,
                use_nsmem=_resolve_use_nsmem(vec_size, use_nsmem),
                emit_aging_scores=emit_aging_scores,
                loader_kind=loader_kind,
                vec_size=vec_size,
                k_bit_width=k_bit_width,
                v_bit_width=v_bit_width,
                smem_half=smem_half,
                fuse_q_rot=fuse_q_rot,
                ring=ring,
                logical_head_dim=logical_head_dim,
                layout_ok=mma_layout_ok,
            )
            == DECODE_HPW_MMA
        ):
            min_blocks_per_sm = DECODE_MMA_MIN_BLOCKS_PER_SM
        elif range_policy == _RANGE_SWA:
            min_blocks_per_sm = LEGACY_MIN_BLOCKS_PER_SM
        else:
            min_blocks_per_sm = default_decode_min_blocks_per_sm(vec_size, batch=batch)
    return _compile_unified_splitk(
        gqa_ratio,
        vec_size,
        k_bit_width,
        v_bit_width,
        range_policy=range_policy,
        emit_aging_scores=emit_aging_scores,
        emit_lse=emit_lse,
        fuse_q_rot=fuse_q_rot,
        fuse_oscar_q=fuse_oscar_q,
        fuse_oscar_out=fuse_oscar_out,
        tile_tokens=tile_tokens,
        decode_min_blocks_per_sm=int(min_blocks_per_sm),
        smem_half=int(smem_half),
        reduce_nchunk=int(reduce_nchunk),
        prefetch=int(prefetch),
        use_nsmem=use_nsmem,
        vq_mode_k=bool(vq_mode_k),
        vq_mode_v=bool(vq_mode_v),
        logical_head_dim=logical_head_dim,
        loader_kind=loader_kind,
        io_fp16=io_fp16,
        ring=ring,
        headpack=headpack,
        hpw=hpw,
        mma_layout_ok=mma_layout_ok,
        softcap=softcap,
        alibi=alibi,
        relbias=relbias,
    )


# ────────────────────────────────────────────────────────────────────
# MTP unified split-K (BLOCK_M=2..12). Same .cu source as the
# single-token kernel; OutputPolicy_MTP<M> is selected at compile time
# via the TQ_BLOCK_M define. One .so per M (cache-keyed on M).
# See the _turbo_attn_decode.cu header for the architectural
# notes, including the RangePolicy::scan_lo widening that lets MTP × SWA
# compose without losing the leftmost (M-1) tokens of row 0's window.
# ────────────────────────────────────────────────────────────────────
def _compile_unified_splitk_mtp(
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    block_m: int,
    *,
    tile_tokens: int | None = None,
    range_policy: int = _RANGE_FULL,
    emit_aging_scores: bool = False,
    emit_lse: bool = False,
    fuse_q_rot: bool = False,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    reduce_nwarps: int = 1,
    row_tile: int | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    logical_head_dim: int | None = None,
    loader_kind: str = "codec",
    io_fp16: bool = False,
    ring: int = 0,
    mma_layout_ok: bool = True,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
    streamk: bool | None = None,
    streamk_int8: bool | None = None,
    device_only: bool = False,
    in_process: bool = False,
):
    """Compile or retrieve a unified MTP split-K kernel variant. ``streamk`` is the
    launch's :func:`verify_streamk_on` and ``streamk_int8`` its card's
    :func:`verify_streamk_int8_on` (None: the current device's); a bake with no card names both
    for the card it builds for."""
    # Not a build axis: from meta ABI 5 every build carries each split-K reduce both with and
    # without the LSE write, and the launch takes the form the caller's lse_out asks for
    # (tq_host::reduce_role). One module serves both, so one name and one key.
    emit_lse = False
    softcap = validate_softcap(softcap, "_compile_unified_splitk_mtp")
    alibi = bool(alibi)
    relbias = int(relbias)
    # Same per-side vq2 width guard the single-token compile and the
    # compress-store side apply, from the one shared helper.
    check_vq2_bit_width(vq_mode_k, k_bit_width, "k")
    check_vq2_bit_width(vq_mode_v, v_bit_width, "v")
    _bm_ceil = mtp_block_m_ceiling()
    assert 2 <= block_m <= _bm_ceil, (
        f"unified MTP split-K requires block_m in {{2..{_bm_ceil}}} "
        f"(the split-K kernel's ceiling), got {block_m}"
    )
    # Phase-2 reduce warp count — runtime launch axis {1, 4, 8} from meta ABI 9:
    # every MTP build instantiates all three warp counts (with and without LSE)
    # in the same .so, so reduce_nwarps is no longer a compile-time build axis.
    assert reduce_nwarps in (1, 4, 8), f"reduce_nwarps must be in {{1, 4, 8}}, got {reduce_nwarps}"
    reduce_nwarps = 1
    # MTP path always uses the cooperative SMEM tile (NSMEM is for
    # D >= 512 single-token; MTP register pressure makes the SMEM
    # path unconditionally preferable), so TQ_USE_NSMEM is pinned to 0
    # in the kernel defines below.
    range_policy = _RANGE_FULL
    rng_tag = "full"
    # TILE_TOKENS: None (ad-hoc callers) keeps the GQA_RATIO pin;
    # the serve path threads the shape-aware spill-bounded
    # pick (mtp_tile_tokens_for_shape). Part of the cache key so distinct
    # TT values compile to distinct .so and never alias.
    mtp_tile_tokens = int(gqa_ratio) if tile_tokens is None else int(tile_tokens)
    # The aging emit sums Q.K over ALL rows of the block into one gmem slot
    # per key; the kernel pins the tile to the full block there, so the
    # cache key has to agree or two names would map to one binary. The wide
    # verify sums per-row buffers in a second step and keeps its tile.
    mtp_row_tile = int(block_m) if row_tile is None else int(row_tile)
    if emit_aging_scores and not verify_mma_wide_on(
        vec_size,
        gqa_ratio,
        loader_kind=loader_kind,
        emit_aging_scores=True,
        ring=ring,
        layout_ok=mma_layout_ok,
    ):
        mtp_row_tile = int(block_m)
    assert 1 <= mtp_row_tile <= int(block_m) and int(block_m) % mtp_row_tile == 0, (
        f"row_tile must divide block_m={block_m}, got {mtp_row_tile}"
    )
    logical_head_dim = vec_size * 32 if logical_head_dim is None else int(logical_head_dim)
    if loader_kind not in ("codec", "bypass"):
        raise ValueError(f"loader_kind must be 'codec' or 'bypass', got {loader_kind!r}")
    if fuse_q_rot and fuse_oscar_q:
        raise ValueError("Hadamard and OSCAR Q fusion are mutually exclusive")
    if (fuse_oscar_q or fuse_oscar_out) and loader_kind != "codec":
        raise ValueError("OSCAR fusion requires the codec loader")
    if logical_head_dim == vec_size * 32:
        fuse_oscar_q = False
        fuse_oscar_out = False
    if io_fp16 and loader_kind != "bypass":
        raise ValueError(
            f"io_fp16 is a bypass-only axis (the codec reconstructs through "
            f"fp32 centroids), got loader_kind={loader_kind!r}"
        )
    _mtp_mb, _mtp_tb = mtp_occupancy_axes()
    _mtp_sh = mtp_smem_half()
    mma = verify_mma_on(
        gqa_ratio,
        vec_size=vec_size,
        k_bit_width=k_bit_width,
        v_bit_width=v_bit_width,
        smem_half=_mtp_sh,
        emit_aging_scores=emit_aging_scores,
        loader_kind=loader_kind,
        fuse_q_rot=fuse_q_rot,
        ring=ring,
        layout_ok=mma_layout_ok,
        tile_tokens=mtp_tile_tokens,
    )
    wide_mma = verify_mma_wide_on(
        vec_size,
        gqa_ratio,
        loader_kind=loader_kind,
        emit_aging_scores=emit_aging_scores,
        ring=ring,
        layout_ok=mma_layout_ok,
    )
    if wide_mma:
        # Its CTA is sized to take the whole register file; an occupancy hint
        # would cap that and spill.
        _mtp_mb = 0
    # The stream-K verify: the narrow tensor-core verify, a whole block a piece.
    if streamk is None:
        streamk = verify_streamk_gqa(vec_size, block_m, gqa=gqa_ratio, ring=ring)
    streamk = (
        bool(streamk)
        and bool(mma)
        and not wide_mma
        and loader_kind == "codec"
        and mtp_row_tile == int(block_m)
    )
    streamk_int8 = streamk and (
        verify_streamk_int8(vec_size) if streamk_int8 is None else bool(streamk_int8)
    )
    key = (
        gqa_ratio,
        vec_size,
        k_bit_width,
        v_bit_width,
        int(block_m),
        bool(emit_aging_scores),
        bool(emit_lse),
        bool(fuse_q_rot),
        bool(fuse_oscar_q),
        bool(fuse_oscar_out),
        rng_tag,
        int(reduce_nwarps),
        mtp_tile_tokens,
        mtp_row_tile,
        _mtp_mb,
        _mtp_tb,
        _mtp_sh,
        bool(vq_mode_k),
        bool(vq_mode_v),
        logical_head_dim,
        loader_kind,
        bool(io_fp16),
        int(ring),
        bool(mma),
        bool(mma) and verify_mma_row_pack(mtp_row_tile, gqa_ratio, vec_size),
        verify_mma_stage_warps(mtp_row_tile, gqa_ratio, vec_size, mtp_tile_tokens) if mma else 0,
        bool(wide_mma),
        streamk,
        streamk_int8,
        mma_fast(wide=bool(wide_mma)),
        *((("softcap", softcap),) if softcap else ()),
        *((("alibi",),) if alibi else ()),
        *((("relbias",) if relbias == 1 else ("relbias", "logits"),) if relbias else ()),
    )

    nm_tag = "_smem"  # MTP is always SMEM
    ag_tag = "_ag1" if emit_aging_scores else ""
    fq_suffix = "_fq1" if fuse_q_rot else ""
    oscar_suffix = ("_oq1" if fuse_oscar_q else "") + ("_oo1" if fuse_oscar_out else "")
    rng_suffix = f"_rng{rng_tag}"
    # The cache-name suffixes encode ABI-affecting compile axes — `_gms1`
    # the split-buffer layout, `_tt{N}` the TILE_TOKENS value, and
    # `_ld{loader}` the instantiated Loader policy — so binary-incompatible
    # variants never alias on disk. reduce_nwarps is a runtime launch axis
    # from meta ABI 9 and no longer keys the .so name.
    rw_tag = ""
    rt_tag = "" if mtp_row_tile == int(block_m) else f"_rt{mtp_row_tile}"
    occ_tag = ""
    if _mtp_mb or _mtp_tb > 1:
        occ_tag = f"_mb{_mtp_mb}tb{_mtp_tb}"
    if _mtp_sh:
        occ_tag += "_sh1"
    # Per-side group-2 VQ tag — same `_vqk1`/`_vqv1` spelling
    # :func:`unified_splitk_cache_name` uses for the single-token variant, so
    # the two families' .so names stay readable against each other. A VQ side
    # reinterprets the SAME centroids buffer under a different table size, so
    # it must never alias the scalar entry on disk.
    vq_tag = ("_vqk1" if vq_mode_k else "") + ("_vqv1" if vq_mode_v else "")
    logical_tag = f"_d{logical_head_dim}" if logical_head_dim != vec_size * 32 else ""
    loader_tag = f"_ld{loader_kind}"
    # `_fp16` — see the single-token name's io_tag: same ABI axis, same
    # spelling, and absent on the bf16 arm.
    io_tag = "_fp16" if io_fp16 else ""
    # The tensor-core verify body (and its rows per warp / ring depth) is an
    # opt-in build; default builds keep the name they had.
    pack = bool(mma) and verify_mma_row_pack(mtp_row_tile, gqa_ratio, vec_size)
    stage = verify_mma_stage_warps(mtp_row_tile, gqa_ratio, vec_size, mtp_tile_tokens) if mma else 0
    if mma:
        io_tag += "_mma2" + mma_precision_tag() + ("_pk1" if pack else "")
        io_tag += f"_sw{stage}" if stage else ""
    io_tag += ("_skg" + ("i8" if streamk_int8 else "")) if streamk else ""
    io_tag += "_mma1" + mma_precision_tag(wide=True) if wide_mma else ""
    cache_name = (
        f"tkv_unified_splitk_mtp_g{gqa_ratio}_v{vec_size}"
        f"_k{k_bit_width}_v{v_bit_width}_m{block_m}"
        f"_v1{nm_tag}{rng_suffix}{ag_tag}{fq_suffix}{oscar_suffix}_gms1"
        f"_tt{mtp_tile_tokens}{rw_tag}{rt_tag}{occ_tag}{vq_tag}"
        f"{logical_tag}{loader_tag}{io_tag}{f'_rg{int(ring)}' if ring else ''}"
        f"{score_mod_tag(softcap, alibi, relbias)}"
    )
    entries = ["tq_decode_splitk_mtp" if loader_kind == "codec" else "tq_decode_splitk_mtp_bypass"]
    builder, device = _decode_builder(
        alibi, relbias, entries, device_only=device_only, in_process=in_process
    )
    return builder(
        **device,
        cu_path=_UNIFIED_SPLITK_CU,
        cpp_header=with_score_mod_params(_UNIFIED_MTP_CPP_HEADER, alibi, relbias),
        exported_functions=entries,
        cache_name=cache_name,
        defines={
            "TQ_GQA_RATIO": gqa_ratio,
            "TQ_VEC_SIZE": vec_size,
            "TQ_K_BIT_WIDTH": k_bit_width,
            "TQ_V_BIT_WIDTH": v_bit_width,
            "TQ_BLOCK_M": int(block_m),
            "TQ_EMIT_AGING_SCORES": emit_aging_scores,
            "TQ_EMIT_LSE": emit_lse,
            "TQ_FUSE_Q_ROT": fuse_q_rot,
            "TQ_FUSE_OSCAR_Q": fuse_oscar_q,
            "TQ_FUSE_OSCAR_OUT": fuse_oscar_out,
            "TQ_DECODE_MIN_BLOCKS_PER_SM": 0,
            "TQ_MTP_MIN_BLOCKS_PER_SM": _mtp_mb,
            "TQ_MTP_TARGET_BLOCKS": _mtp_tb,
            "TQ_SMEM_HALF": _mtp_sh,
            "TQ_RANGE_POLICY": int(range_policy),
            # MTP TT pinned — see comment above.
            "TQ_TILE_TOKENS": mtp_tile_tokens,
            # Phase-2 reduce warp count {1, 4, 8}; 1 = one warp per row.
            "TQ_REDUCE_NWARPS": int(reduce_nwarps),
            # 0 == the whole block in one CTA (the kernel's own default).
            "TQ_MTP_ROW_TILE": 0 if mtp_row_tile == int(block_m) else mtp_row_tile,
            "VQ_MODE_K": int(bool(vq_mode_k)),
            "VQ_MODE_V": int(bool(vq_mode_v)),
            "TQ_LOGICAL_HEAD_DIM": logical_head_dim,
            "TQ_COMPILE_CODEC": int(loader_kind == "codec"),
            "TQ_COMPILE_BYPASS": int(loader_kind == "bypass"),
            "TQ_IO_FP16": int(bool(io_fp16)),
            "TQ_RING": int(ring),
            **({"TQ_DECODE_MMA": 1, **mma_precision_defines()} if mma else {}),
            **({"TQ_VERIFY_PACK": 1} if pack else {}),
            **({"TQ_VERIFY_STAGE_WARPS": stage} if stage else {}),
            "TQ_DECODE_STREAMK": int(streamk),
            **({"TQ_SKV_INT8": 1} if streamk_int8 else {}),
            # The routing's packed-body SMEM, which the build static_asserts against
            # the kernel's own layout (TqSkvShapeFor::kSmem).
            **(
                {
                    "TQ_SKV_SMEM_HOST": verify_packed_smem_bytes(
                        block_m, gqa_ratio, vec_size, int8=streamk_int8
                    )
                }
                if streamk
                else {}
            ),
            **({"TQ_DECODE_MMA": 1, **mma_precision_defines(wide=True)} if wide_mma else {}),
            **score_mod_defines(softcap, alibi, relbias),
        },
        cache_dict=_unified_splitk_mtp_cache,
        key=key,
        kernel_label="unified split-K MTP kernel",
        params_repr=(
            f"gqa_ratio={gqa_ratio} vec_size={vec_size} "
            f"k_bw={k_bit_width} v_bw={v_bit_width} block_m={block_m} "
            f"range={rng_tag} "
            f"emit_aging_scores={emit_aging_scores} "
            f"emit_lse={emit_lse} fuse_q_rot={fuse_q_rot} "
            f"fuse_oscar_q={fuse_oscar_q} fuse_oscar_out={fuse_oscar_out} "
            f"reduce_nwarps={int(reduce_nwarps)} row_tile={mtp_row_tile} "
            f"vq_mode_k={bool(vq_mode_k)} vq_mode_v={bool(vq_mode_v)} "
            f"io_fp16={bool(io_fp16)}"
            f"{f' softcap={softcap}' if softcap else ''}{' alibi' if alibi else ''}{' relbias' if relbias else ''}"
        ),
    )


def _get_unified_splitk_mtp_module(
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    block_m: int,
    *,
    tile_tokens: int | None = None,
    range_policy: int = _RANGE_FULL,
    emit_aging_scores: bool = False,
    emit_lse: bool = False,
    fuse_q_rot: bool = False,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    reduce_nwarps: int = 1,
    row_tile: int | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    logical_head_dim: int | None = None,
    loader_kind: str = "codec",
    io_fp16: bool = False,
    ring: int = 0,
    mma_layout_ok: bool = True,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
    streamk: bool | None = None,
    streamk_int8: bool | None = None,
):
    """MTP unified split-K module accessor — block_m in [2, mtp_block_m_ceiling()]."""
    return _compile_unified_splitk_mtp(
        gqa_ratio,
        vec_size,
        k_bit_width,
        v_bit_width,
        block_m=block_m,
        tile_tokens=tile_tokens,
        range_policy=range_policy,
        emit_aging_scores=emit_aging_scores,
        emit_lse=emit_lse,
        fuse_q_rot=fuse_q_rot,
        fuse_oscar_q=fuse_oscar_q,
        fuse_oscar_out=fuse_oscar_out,
        reduce_nwarps=reduce_nwarps,
        row_tile=row_tile,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
        logical_head_dim=logical_head_dim,
        loader_kind=loader_kind,
        io_fp16=io_fp16,
        ring=ring,
        mma_layout_ok=mma_layout_ok,
        softcap=softcap,
        alibi=alibi,
        relbias=relbias,
        streamk=streamk,
        streamk_int8=streamk_int8,
    )


#: Layouts already checked by :func:`_require_tkv_load_alignment`.
_ALIGN_LAYOUTS_OK: set[tuple] = set()


def _require_tkv_load_alignment(loader, vec_size: int, fn: str) -> None:
    "Check codec slot alignment for typed dequantization loads."
    key = (
        loader.k_bw,
        loader.v_bw,
        loader.k_packed_off,
        loader.v_packed_off,
        loader.k_packed_dim,
        loader.v_packed_dim,
        vec_size,
    )
    if key in _ALIGN_LAYOUTS_OK:
        return
    cache = loader.kv_cache
    esz = cache.element_size()
    ptr = cache.data_ptr()
    page_stride = int(cache.stride(0)) * esz
    # A page-tail slot's code rows sit at the token stride less its norms.
    token_stride = int(cache.stride(1)) * esz - int(getattr(loader, "norm_stride", 0))
    for side, off, pdim, bw in (
        ("K", loader.k_packed_off, loader.k_packed_dim, loader.k_bw),
        ("V", loader.v_packed_off, loader.v_packed_dim, loader.v_bw),
    ):
        require_codec_load_alignment(
            cache_ptr=ptr,
            page_stride=page_stride,
            token_stride=token_stride,
            packed_off=int(off),
            packed_dim=int(pdim),
            bit_width=int(bw),
            vec_size=vec_size,
            side=side,
            fn_name=fn,
        )
    _ALIGN_LAYOUTS_OK.add(key)


def _require_device_resident_codec_tables(loader, device: torch.device, fn: str) -> None:
    "Raise if codec centroid tables are not resident on the target device."
    if not decode_format_for(loader, "decode", fn).codec:
        return
    for name, table in (("k_centroids", loader.k_centroids), ("v_centroids", loader.v_centroids)):
        if not table.is_cuda or table.device != device:
            raise ValueError(
                f"{fn}: loader.{name} must be a CUDA tensor on q.device={device}, "
                f"got device={table.device}. The decode kernel dereferences "
                "centroid tables as device pointers and does not migrate; pass "
                "the device-resident codec tables (e.g. "
                "decode_attend._k_centroids_dev / MTPFusedAttend._centroid_tables)."
            )


#: ``tq_splitk_batch_decode``'s codec build per distinct call key: the module
#: and the tensor-core layout verdict, with the flags snapshot they were
#: resolved under (a ``TKV_*`` write re-parses the flags, and a stale entry
#: then misses). The checks that ran to admit the key (load alignment, the
#: codec tables on the device, the layout) are facts of the key's cache
#: layout and tables, so a hit has passed them.
_SPLITK_BUILD_MEMO: dict = {}
_SPLITK_BUILD_MEMO_MAX = 4096

#: What the codec build reads of this module besides the call and the flags
#: snapshot: the one-shot ``TKV_*`` reads taken at import, and the resolution
#: seams the build goes through. Rebinding one (a parity test pinning a body
#: or a precision, a tool pointing a seam elsewhere) is a different build, so
#: a memo entry holds the objects it resolved under and a hit requires the
#: same ones (:func:`_splitk_build_state`).
_SPLITK_BUILD_STATE_NAMES = (
    "_VEC_DEQUANT_ENABLED", "_SMEM_HALF_ENABLED", "_REDUCE_NCHUNK", "_PREFETCH_ENABLED",
    "_DECODE_HPW_OVERRIDE", "_DECODE_MMA_MODE", "_DECODE_MMA", "_DECODE_MMA_DIRECT",
    "_VERIFY_MMA", "_MMA_FAST", "_VERIFY_STREAMK_GQA", "_VERIFY_STREAMK_INT8", "_HEADPACK_ENABLED",
    "_unified_splitk_cache",
    "compile_kernel", "_compile_unified_splitk", "_get_unified_splitk_module",
    "resolve_decode_hpw", "decode_hpw_override", "_mma_layout_gate",
    "_require_tkv_load_alignment", "_require_device_resident_codec_tables",
)  # fmt: skip


def _splitk_build_state() -> tuple:
    """The current objects behind :data:`_SPLITK_BUILD_STATE_NAMES`."""
    return tuple(map(globals().__getitem__, _SPLITK_BUILD_STATE_NAMES))


def _codec_layout_key(loader) -> tuple:
    """What the codec build's checks read of ``loader``: the cache's base
    address, strides and slot layout, and where its codec tables live."""
    kv = loader.kv_cache
    return (
        kv.data_ptr(), kv.stride(0), kv.stride(1), kv.element_size(), loader.norm_stride,
        loader.k_packed_off, loader.k_norm_off, loader.v_packed_off, loader.v_norm_off,
        loader.k_packed_dim, loader.v_packed_dim, loader.k_bw, loader.v_bw,
        bool(loader.vq_mode_k), bool(loader.vq_mode_v), loader.k_centroids.data_ptr(),
        loader.v_centroids.data_ptr(), loader.k_centroids.device, loader.v_centroids.device,
    )  # fmt: skip


def tq_splitk_batch_decode(
    q: torch.Tensor,
    *,
    loader: DecodeLoader,
    num_splits: int | None = None,
    max_seq_len: int | None = None,
    out: torch.Tensor | None = None,
    sliding_window: int = 0,
    # Cold-tier aging-score emit; None => EMIT_AGING_SCORES=0 (no-op).
    # TKV-loader only — bypass kernel does not implement aging.
    aging_scores_out: torch.Tensor | None = None,
    aging_window_start: int = 0,
    w_track: int = 0,
    # Cold-tier softmax-LSE emit; None => EMIT_LSE=0 (no-op).
    # Shape (batch, num_qo_heads) fp32 when provided.
    lse_out: torch.Tensor | None = None,
    # gpt-oss attention-sink per-head fp32 bias; None => no-sink path.
    attn_sink: torch.Tensor | None = None,
    # Fused Q-rotation prologue variant.
    fuse_q_rot: bool = False,
    # Per-layer fp32 prescale (scale * s_k); REQUIRED when
    # fuse_q_rot=True. Length must equal head_dim.
    q_prescale: torch.Tensor | None = None,
    oscar_q: torch.Tensor | None = None,
    oscar_out: torch.Tensor | None = None,
    # Autotuned cooperative-tile token count (4 / 8 / 16). Production
    # callers pass the value from
    # ``tkv/runtime/autotune.py::_select_picks``; ad-hoc callers
    # default to :data:`DEFAULT_TILE_TOKENS` (= 4). Applies to both the
    # TKV-codec and bypass loaders.
    tile_tokens: int = DEFAULT_TILE_TOKENS,
    # Autotuned __launch_bounds__ minBlocks hint (0 = unhinted, 3 =
    # :data:`LEGACY_MIN_BLOCKS_PER_SM`). Same kernel math either way — the
    # hint only moves the
    # ptxas register budget (occupancy), never numerics. Production
    # callers pass the table pick; ``None`` resolves to the shape- AND
    # batch-conditional :func:`default_decode_min_blocks_per_sm`, fed
    # this call's own ``q.shape[0]`` (see the TkvDecodeLoader branch).
    # Applies to both the TKV-codec and bypass loaders.
    min_blocks_per_sm: int | None = None,
    # Vectorised-dequant runtime toggle override. None => the module
    # default :data:`_VEC_DEQUANT_ENABLED` (env ``TKV_VEC_DEQUANT``,
    # production). Pass 0/1 to force the scalar/vec dequant path for
    # THIS call only — the value is a plain runtime kernel argument
    # (``LoaderTensors.vec_dequant``, an ``if (vec_dequant)`` branch in
    # ``_turbo_attn_decode_core.cuh``), so both paths are reachable in one process
    # without re-importing. Lets parity tests cover vec ON vs OFF in a
    # single process instead of spawning a subprocess per cell.
    vec_dequant: int | None = None,
    # SMEM K/V tile dtype override (compile-time axis, TKV-loader
    # only). None => module default (env ``TKV_DECODE_SMEM_HALF``).
    # 1 = fp16 tile, 0 = fp32 tile. See ``_read_smem_half_flag``.
    smem_half: int | None = None,
    # Phase-2 reduce head-dim chunk parallelism override (compile-time
    # axis). None => module default
    # (env ``TKV_DECODE_REDUCE_NCHUNK``). See ``_read_reduce_nchunk_flag``.
    reduce_nchunk: int | None = None,
    # Register-prefetch pipeline override (compile-time axis). None =>
    # module default (env ``TKV_DECODE_PREFETCH``). Gated per loader by
    # ``Loader::has_raw_prefetch`` in the kernel.
    prefetch: int | None = None,
    # Phase-2 reduce hierarchy fan-out (runtime axis, no recompile). 1 (the
    # default) is the single-level reduce: one
    # block per (batch, qo_head[, head-dim chunk]) walks the WHOLE
    # `num_splits` axis. >1 first collapses `num_splits` into this many
    # group partials (one extra kernel launch, `reduce_groups` blocks
    # sharing the split walk), then reduces those with the same
    # single-level kernel — trading one more launch for a per-block split
    # walk shorter by ~`reduce_groups`x at large `num_splits`. Numerically
    # a reordering of the same online-softmax merge (bit-exact at 1,
    # float-associativity-level agreement above it).
    # Nothing in the runtime sets it: the single-token dispatch always
    # launches the single-level reduce. Its callers are tests, benchmarks and
    # the MLA / latent-MQA launchers.
    reduce_groups: int = 1,
    # Head-packed phase-1 override (compile-time axis, codec loader). None
    # => ``TKV_DECODE_HEADPACK``; an ineligible build ignores it. Lets the
    # parity tests build both arms in one process.
    headpack: bool | None = None,
    # Autotuned query heads per warp (compile-time axis, codec loader).
    # Production callers pass the table pick; None runs one head per warp.
    # Numerics are identical at every value; ``TKV_DECODE_HPW`` overrides
    # (see :func:`resolve_decode_hpw`).
    hpw: int | None = None,
    # ``q`` already carries ``oscar_q``'s rotation (the compress-store's
    # pre-transform launch did it): the build still takes the OSCAR
    # arguments, but skips its own rotation launch.
    q_prerotated: bool = False,
    # Length-balanced work list (tkv.runtime.decode_plan): ``plan`` is the
    # step's list for this ``num_splits``, or ``balance=True`` builds one for
    # this call alone. Served by the tensor-core bodies (codec and bypass
    # loaders); any other build ignores it.
    plan: torch.Tensor | None = None,
    balance: bool = False,
    # Attention logit soft-cap (``cap * tanh(s / cap)`` on every score, 0 = off)
    # and per-query-head ALiBi slopes (fp32, ``(num_qo_heads,)``; ``slope *
    # (k_pos - q_pos)`` added to every score). Build parameters of the kernel;
    # neither moves a plain call's module.
    softcap: float = 0.0,
    alibi_slopes: torch.Tensor | None = None,
    # Additive low-rank relative bias (tkv.rel_bias.RelBias): added to every score after the
    # softmax scale. A build parameter of the kernel, exclusive with soft-capping and ALiBi.
    rel_bias: RelBias | None = None,
    # The value rotation and gate to fold into the split reduce (tkv.kernels.reduce_epilogue); the call sets
    # ``.fused``.
    reduce_epilogue: ReduceEpilogue | None = None,
    # Ceiling on the phase-1 partial rows this launch may allocate, counted
    # as ``batch * (num_splits + 1)`` (a work-list launch's form, the larger
    # one). An engine that reserved its decode scratch for that many rows
    # passes it; a resolved pick above it raises instead of allocating past
    # the reserve. None: no ceiling.
    max_split_units: int | None = None,
) -> torch.Tensor:
    """Split-K single-token batched decode, parameterised by a DecodeLoader.

    Routes to the unified template-policy kernel
    (``_turbo_attn_decode.cu``) under
    ``RangePolicy_FullAttention`` for both the TKV-codec loader and
    the bypass-bf16 loader. SWA layers go through
    ``tq_swa_splitk_batch_decode`` (``RangePolicy_SWA``).
    """
    # Hot path: every layer's decode call goes through here. The
    # DecodeLoader is a frozen dataclass with typed fields populated at
    # construction in `from_compressed` / `from_bf16` — no dict lookups,
    # no per-launch int() casts, no runtime tensor casting. Field types
    # are guaranteed by the factory; if a caller hand-rolls a loader they
    # take responsibility for matching the contract.
    fmt = decode_format_for(loader, "decode", "tq_splitk_batch_decode")
    if not fmt.builtin:
        if softcap or alibi_slopes is not None or rel_bias is not None:
            raise UnsupportedFeatureError(
                f"TKV: the {loader.loader_name!r} decode format's kernel applies no attention "
                "logit soft-capping, ALiBi or relative bias, and takes no per-token sink; "
                "only the built-in tkv and bypass decode loaders do."
            )
        return fmt.launch["decode"](
            q,
            loader=loader,
            num_splits=num_splits,
            max_seq_len=max_seq_len,
            out=out,
            sliding_window=sliding_window,
            lse_out=lse_out,
            attn_sink=attn_sink,
            fuse_q_rot=fuse_q_rot,
            q_prescale=q_prescale,
            tile_tokens=tile_tokens,
            min_blocks_per_sm=min_blocks_per_sm,
        )
    num_qo_heads = q.shape[1]
    head_dim = q.shape[2]
    num_kv_heads = loader.num_kv_heads
    page_size = loader.page_size
    gqa_ratio = num_qo_heads // num_kv_heads
    # TKV_ACCEPT_INVARIANT: pin num_splits to a single partition so the {c=1
    # decode, K+1 MTP verify} shape family derives identical split boundaries
    # and phase-2 reduce order. A single partition is the only M-invariant
    # count (see accept_invariant_num_splits). Overrides autotune and
    # caller-provided splits.
    _flags = tkv_flags()
    nsmem_override: bool | None = None
    _pins = accept_invariant_pins(_flags)
    if _pins is not None:
        num_splits = _pins.num_splits
        tile_tokens = _pins.tile_tokens
        nsmem_override = _pins.decode_use_nsmem
        hpw = accept_invariant_decode_hpw()
        # NO SMEM-dtype pin. An unequal staged dtype changes the VALUES
        # attended to, and both kernels read one resolver
        # (:func:`shared_smem_half`), so they agree at whatever it answers;
        # pinning one side here would be the only thing left that could
        # make them disagree. (reduce_nchunk / prefetch are bit-exact axes
        # and need no pin either.)
    elif _flags.tile_width_invariant:
        # The verify's body, as under the accept-invariant pins: a table's
        # heads-per-warp is timed as an occupancy axis, but the tensor-core
        # and SIMT bodies are not bitwise alike, and a verify row must equal
        # the decode of its own token.
        hpw = accept_invariant_decode_hpw()
    # Resolve the vec-dequant toggle: caller override (parity tests) or
    # the production module default. Validated 0/1 once at import for the
    # default; an explicit override is validated here.
    vec_flag = _VEC_DEQUANT_ENABLED if vec_dequant is None else int(vec_dequant)
    if vec_flag not in (0, 1):
        raise ValueError(f"vec_dequant override must be 0 or 1 (got {vec_dequant!r})")
    is_bypass = not fmt.codec
    vec_size = (
        resolve_bypass_vec_size(head_dim, "tq_splitk_batch_decode")
        if is_bypass
        else resolve_vec_size(head_dim, "tq_splitk_batch_decode")
    )
    if _pins is not None and is_bypass and q.is_cuda:
        arch = _capability_cached(q.device)
        validate_accept_invariant_decode_cell(
            arch,
            is_bypass=is_bypass,
            head_dim=head_dim,
            gqa_ratio=gqa_ratio,
            tile_tokens=tile_tokens,
            hpw=hpw,
        )
    if is_bypass and head_dim != vec_size * 32 and fuse_q_rot:
        raise ValueError(
            "tq_splitk_batch_decode: fused codec Q rotation requires a "
            "power-of-two padded codec head; raw bypass tails use pre-scaled Q"
        )
    sh_default, rc_default, pf_default = resolve_decode_variant_flags(vec_size)
    sh_flag = sh_default if smem_half is None else int(smem_half)
    if sh_flag not in (0, 1):
        raise ValueError(f"smem_half override must be 0 or 1 (got {smem_half!r})")
    rc_flag = rc_default if reduce_nchunk is None else int(reduce_nchunk)
    if rc_flag not in (1, 2, 4, 8):
        raise ValueError(f"reduce_nchunk override must be 1/2/4/8 (got {reduce_nchunk!r})")
    pf_flag = pf_default if prefetch is None else int(prefetch)
    if pf_flag not in (0, 1):
        raise ValueError(f"prefetch override must be 0 or 1 (got {prefetch!r})")
    # NCHUNK must divide head_dim/32 (compile-time static_assert in the
    # reduce kernel). Clamp for small heads: D=64 (vec 2) -> at most 2.
    if rc_flag > vec_size:
        rc_flag = vec_size
    if vec_size % rc_flag:
        if reduce_nchunk is not None:
            raise ValueError(
                f"reduce_nchunk={rc_flag} must divide the physical lane width "
                f"ceil(head_dim/32)={vec_size}"
            )
        rc_flag = 1
    # Only paged_kv_indices is needed directly (max_seq_len estimate below);
    # the rest of the loader's paged-KV fields flow through
    # UnifiedSplitKCodecLaunchArgs/UnifiedSplitKBypassLaunchArgs off
    # `loader` itself.
    paged_kv_indices = loader.paged_kv_indices

    if num_splits is None and _bypass_mma_closed_form(loader, sliding_window, hpw):
        num_splits = _tq_pick_num_splits_bypass_mma(
            q.shape[0], num_kv_heads, _num_sms_cached(q.device)
        )
        if int(tile_tokens) == DEFAULT_TILE_TOKENS:
            tile_tokens = _TQ_BYPASS_MMA_TILE_TOKENS
    if num_splits is None:
        if max_seq_len is None:
            n_pages_total = paged_kv_indices.shape[0]
            est_max = max(1, (n_pages_total // max(1, q.shape[0])) * page_size)
            max_seq_len = est_max
        num_splits = _tq_pick_num_splits(
            q.shape[0],
            num_kv_heads,
            int(max_seq_len),
            _num_sms_cached(q.device),
            occupancy_only=(
                sliding_window <= 0 and loader.loader_name in _TQ_OCCUPANCY_ONLY_LOADERS
            ),
        )

    if max_split_units is not None:
        check_split_units(int(q.shape[0]), int(num_splits), int(max_split_units))

    if _LOG_RESOLVED_SPLITS:
        _key = (loader.loader_name, int(q.shape[0]), int(max_seq_len or 0))
        if _key not in _RESOLVED_SPLITS_SEEN:
            _RESOLVED_SPLITS_SEEN.add(_key)
            print(
                f"[tkv decode geometry] loader={loader.loader_name} "
                f"batch={q.shape[0]} H_kv={num_kv_heads} max_seq_len={max_seq_len} "
                f"num_splits={num_splits} tile_tokens={tile_tokens} "
                f"min_blocks_per_sm={min_blocks_per_sm} hpw={hpw} reduce_nchunk={rc_flag} "
                f"prefetch={pf_flag} grid_ctas={int(q.shape[0]) * num_kv_heads * int(num_splits)}",
                flush=True,
            )

    emit_lse = validate_lse_out(lse_out, (q.shape[0], num_qo_heads))
    sink_t = prepare_attn_sink(attn_sink, num_qo_heads, q, num_tokens=q.shape[0])
    softcap = validate_softcap(softcap, "tq_splitk_batch_decode")
    alibi_t = prepare_alibi_slopes(alibi_slopes, num_qo_heads, q)
    rb_t = prepare_rel_bias(
        rel_bias,
        num_tokens=q.shape[0],
        num_qo_heads=num_qo_heads,
        device=q.device,
        fn_name="tq_splitk_batch_decode",
        allow_logits=True,
    )
    require_rel_bias_alone(rb_t, softcap, alibi_t, "tq_splitk_batch_decode")
    prescale_t = prepare_q_prescale(q_prescale, head_dim, fuse_q_rot, "tq_splitk_batch_decode")
    if fuse_q_rot and oscar_q is not None:
        raise ValueError("fuse_q_rot and oscar_q are mutually exclusive")
    if fmt.codec:
        emit_aging = aging_scores_out is not None
        if emit_aging:
            assert w_track > 0
            assert aging_scores_out.dtype == torch.float32
            assert aging_scores_out.shape[-1] == w_track
        would_mma = (decode_hpw_override() or hpw or 1) == DECODE_HPW_MMA
        # The build is a pure function of the call's scalars, the cache's
        # layout and the process flags, so it is resolved once per distinct
        # key, not per call: every layer of a step, and every step of a
        # shape, asks the same question (_SPLITK_BUILD_MEMO).
        memo_key = (
            q.device.index, gqa_ratio, vec_size, head_dim, ring_build(loader), emit_aging,
            emit_lse, fuse_q_rot, oscar_q is not None, oscar_out is not None, int(tile_tokens),
            min_blocks_per_sm, int(q.shape[0]), sh_flag, rc_flag, pf_flag, nsmem_override,
            headpack, hpw, softcap, alibi_t is not None, rel_bias_form(rb_t), would_mma, _codec_layout_key(loader),
        )  # fmt: skip
        hit = _SPLITK_BUILD_MEMO.get(memo_key)
        state = _splitk_build_state()
        if hit is not None and hit[0] is _flags and all(map(operator.is_, hit[3], state)):
            mod, layout_ok = hit[1], hit[2]
            if would_mma:
                from tkv.kernels import mma_stats

                mma_stats.record("decode_mma" if layout_ok else "decode_mma_layout_fallback")
        else:
            _require_tkv_load_alignment(loader, vec_size, "tq_splitk_batch_decode")
            _require_device_resident_codec_tables(loader, q.device, "tq_splitk_batch_decode")
            layout_ok = _mma_layout_gate("decode", loader, vec_size, head_dim, would_mma)
            compile_args = UnifiedSplitKCompileArgs(
                gqa_ratio=gqa_ratio,
                ring=ring_build(loader),
                vec_size=vec_size,
                k_bit_width=loader.k_bw,
                v_bit_width=loader.v_bw,
                range_policy=_RANGE_FULL,
                emit_aging_scores=emit_aging,
                emit_lse=emit_lse,
                fuse_q_rot=fuse_q_rot,
                fuse_oscar_q=oscar_q is not None,
                fuse_oscar_out=oscar_out is not None,
                tile_tokens=int(tile_tokens),
                min_blocks_per_sm=min_blocks_per_sm,
                batch=int(q.shape[0]),
                vq_mode_k=bool(loader.vq_mode_k),
                vq_mode_v=bool(loader.vq_mode_v),
                smem_half=sh_flag,
                reduce_nchunk=rc_flag,
                prefetch=pf_flag,
                use_nsmem=nsmem_override,
                logical_head_dim=head_dim,
                headpack=headpack,
                hpw=hpw,
                mma_layout_ok=layout_ok,
                softcap=softcap,
                alibi=alibi_t is not None,
                relbias=rel_bias_form(rb_t),
            )
            mod = _get_unified_splitk_module(
                *compile_args.positional(), **compile_args.as_get_module_kwargs()
            )
            if len(_SPLITK_BUILD_MEMO) >= _SPLITK_BUILD_MEMO_MAX:
                _SPLITK_BUILD_MEMO.clear()
            _SPLITK_BUILD_MEMO[memo_key] = (_flags, mod, layout_ok, state)
        if balance and plan is None and _pins is None and q.shape[0] > 1:
            from tkv.kernels.page_metadata import build_decode_plan_cuda

            plan = build_decode_plan_cuda(
                loader.paged_kv_indptr,
                loader.paged_kv_last_page_len,
                int(q.shape[0]),
                page_size,
                int(num_splits),
            )
        launch_args = UnifiedSplitKCodecLaunchArgs(
            loader=loader,
            num_splits=num_splits,
            out=out,
            sliding_window=sliding_window,
            aging_scores_out=aging_scores_out,
            aging_window_start=aging_window_start,
            w_track=w_track,
            lse_out=lse_out,
            sink_t=sink_t,
            prescale_t=prescale_t,
            oscar_q_t=oscar_q,
            oscar_out_t=oscar_out,
            vec_dequant=vec_flag,
            reduce_groups=reduce_groups,
            q_prerotated=bool(q_prerotated),
            plan=None if _pins is not None else plan,
            alibi_t=alibi_t,
            rb_t=rb_t,
            **epilogue_operands(reduce_epilogue),
        )
        return finish_epilogue(
            mod,
            reduce_epilogue,
            mod.tq_decode_unified_splitk(*launch_args.call_args(q.contiguous())),
        )
    else:
        if aging_scores_out is not None:
            raise NotImplementedError(
                "tq_splitk_batch_decode + BypassDecodeLoader does not "
                "implement aging-score emit (TKV-codec only)."
            )
        # k/v bit width axis is moot for bypass (no codec) but the kernel
        # template still keys on K_BIT_WIDTH/V_BIT_WIDTH for SMEM-allocation
        # math; pin to 4 to keep the bypass compile-cache entry single-rowed.
        # ``smem_half`` cannot move bypass numerics
        # (``BypassDecodeLoader::SmemDtype`` IS the slab's element type — the
        # tile is already 16-bit) but stays in the shared template's
        # compile-cache identity.
        # ``prefetch`` is threaded but gated in the kernel by
        # ``Loader::has_raw_prefetch``.
        #
        # An UNTUNED bypass call keeps :data:`LEGACY_MIN_BLOCKS_PER_SM`
        # rather than resolving to the shape-conditional default, which is
        # calibrated on the packed-codec arm and does not describe a
        # raw-bf16 slab's per-CTA work. A tuned pick from the autotune
        # table overrides this.
        byp_lbmb = LEGACY_MIN_BLOCKS_PER_SM if min_blocks_per_sm is None else min_blocks_per_sm
        layout_ok = _mma_layout_gate(
            "decode",
            loader,
            vec_size,
            head_dim,
            (decode_hpw_override() or hpw or 1) == DECODE_HPW_MMA,
        )
        compile_args = UnifiedSplitKCompileArgs(
            gqa_ratio=gqa_ratio,
            ring=ring_build(loader),
            vec_size=vec_size,
            k_bit_width=4,
            v_bit_width=4,
            range_policy=_RANGE_FULL,
            emit_aging_scores=False,
            emit_lse=emit_lse,
            fuse_q_rot=fuse_q_rot,
            tile_tokens=int(tile_tokens),
            min_blocks_per_sm=byp_lbmb,
            smem_half=sh_flag,
            reduce_nchunk=rc_flag,
            prefetch=pf_flag,
            use_nsmem=nsmem_override,
            logical_head_dim=head_dim,
            loader_kind="bypass",
            io_fp16=loader.elem_dtype is torch.float16,
            hpw=hpw,
            mma_layout_ok=layout_ok,
            softcap=softcap,
            alibi=alibi_t is not None,
            relbias=rel_bias_form(rb_t),
        )
        mod = _get_unified_splitk_module(
            *compile_args.positional(), **compile_args.as_get_module_kwargs()
        )
        if balance and plan is None and _pins is None and q.shape[0] > 1:
            from tkv.kernels.page_metadata import build_decode_plan_cuda

            plan = build_decode_plan_cuda(
                loader.paged_kv_indptr,
                loader.paged_kv_last_page_len,
                int(q.shape[0]),
                page_size,
                int(num_splits),
            )
        launch_args = UnifiedSplitKBypassLaunchArgs(
            loader=loader,
            num_splits=num_splits,
            out=out,
            sliding_window=sliding_window,
            lse_out=lse_out,
            sink_t=sink_t,
            prescale_t=prescale_t,
            reduce_groups=reduce_groups,
            plan=None if _pins is not None else plan,
            alibi_t=alibi_t,
            rb_t=rb_t,
            **epilogue_operands(reduce_epilogue),
        )
        return finish_epilogue(
            mod,
            reduce_epilogue,
            mod.tq_decode_unified_splitk_bypass(*launch_args.call_args(q.contiguous())),
        )


def bypass_mtp_compile_args(
    gqa_ratio: int,
    vec_size: int,
    head_dim: int,
    block_m: int,
    *,
    sliding_window: int,
    tile_tokens: int | None = None,
    row_tile: int | None = None,
    reduce_nwarps: int = 1,
    emit_lse: bool = False,
    fuse_q_rot: bool = False,
    io_fp16: bool = False,
    mma_layout_ok: bool = True,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
) -> MtpUnifiedSplitKCompileArgs:
    "Build compile arguments for a bypass MTP verification kernel."
    if tile_tokens is None:
        tile_tokens = mtp_tile_tokens_for_shape(block_m, gqa_ratio, vec_size)
    if row_tile is None:
        row_tile = mtp_verify_row_tile(
            mtp_row_tile_for_shape(block_m, gqa_ratio, vec_size, tile_tokens),
            block_m,
            gqa_ratio,
            vec_size,
            tile_tokens,
            loader_kind="bypass",
            emit_aging_scores=False,
            layout_ok=mma_layout_ok,
        )
    return MtpUnifiedSplitKCompileArgs(
        gqa_ratio=gqa_ratio,
        vec_size=vec_size,
        k_bit_width=4,
        v_bit_width=4,
        block_m=block_m,
        tile_tokens=tile_tokens,
        range_policy=_RANGE_SWA if int(sliding_window) > 0 else _RANGE_FULL,
        emit_aging_scores=False,
        emit_lse=emit_lse,
        fuse_q_rot=fuse_q_rot,
        reduce_nwarps=reduce_nwarps,
        row_tile=row_tile,
        logical_head_dim=head_dim,
        loader_kind="bypass",
        io_fp16=io_fp16,
        mma_layout_ok=mma_layout_ok,
        softcap=softcap,
        alibi=alibi,
        relbias=relbias,
    )


def tq_splitk_batch_mtp_decode(
    q: torch.Tensor,
    *,
    loader: DecodeLoader,
    num_splits: int = 4,
    tile_tokens: int | None = None,
    out: torch.Tensor | None = None,
    sliding_window: int = 0,
    aging_scores_out: torch.Tensor | None = None,
    aging_window_start: int = 0,
    w_track: int = 0,
    lse_out: torch.Tensor | None = None,
    attn_sink: torch.Tensor | None = None,
    fuse_q_rot: bool = False,
    # Per-layer fp32 prescale (scale * s_k); REQUIRED when
    # fuse_q_rot=True. Length must equal head_dim. Passed by pointer to
    # the kernel — each layer's launch reads its OWN prescale (no shared
    # ``__constant__`` bank).
    q_prescale: torch.Tensor | None = None,
    oscar_q: torch.Tensor | None = None,
    oscar_out: torch.Tensor | None = None,
    # Phase-2 reduce warp count {1, 4, 8} — compile-time tuning axis.
    # 1 (default) is one warp per row; 4/8 enable the multi-warp
    # latency-hiding reduce, whose warps each fold a strided subset of the
    # splits before the inter-warp merge: a re-association of the fp32 sum,
    # so NOT bit-identical to 1. ``TKV_ACCEPT_INVARIANT`` pins it to 1.
    reduce_nwarps: int = 1,
    # Attention logit soft-cap (``cap * tanh(s / cap)`` on every score, 0 = off)
    # and per-query-head ALiBi slopes (fp32, ``(num_qo_heads,)``; ``slope *
    # (k_pos - q_pos)`` added to every score). Build parameters of the kernel;
    # neither moves a plain call's module.
    softcap: float = 0.0,
    alibi_slopes: torch.Tensor | None = None,
    rel_bias: RelBias | None = None,
    reduce_epilogue: ReduceEpilogue | None = None,
    page_token_mask: torch.Tensor | None = None,
) -> torch.Tensor:
    """Verify a block of tokens per sequence with split-K attention.

    The bf16 query and output have shape (num_seqs, block_m, num_qo_heads, head_dim).
    The query width block_m must be between 2 and mtp_block_m_ceiling(), inclusive.
    Optional lse_out is fp32 with shape (num_seqs, block_m, num_qo_heads).
    An optional fp32 attn_sink per query head applies once per row at merge.
    attn_sink=None is a no-op. Omit lse_out to skip LSE computation and its overhead.
    sliding_window selects full or sliding-window attention.
    """
    # Both bundled loaders instantiate the same unified MTP kernel template
    # under their own loader-specialized module; an unregistered loader, or
    # one registered without the ``mtp`` role, fails loud here.
    fmt = decode_format_for(loader, "mtp", "tq_splitk_batch_mtp_decode")
    if not fmt.builtin:
        if softcap or alibi_slopes is not None or rel_bias is not None:
            raise UnsupportedFeatureError(
                f"TKV: the {loader.loader_name!r} decode format's kernel applies no attention "
                "logit soft-capping, ALiBi or relative bias, and takes no per-token sink; "
                "only the built-in tkv and bypass decode loaders do."
            )
        return fmt.launch["mtp"](
            q,
            loader=loader,
            num_splits=num_splits,
            tile_tokens=tile_tokens,
            out=out,
            sliding_window=sliding_window,
            lse_out=lse_out,
            attn_sink=attn_sink,
            fuse_q_rot=fuse_q_rot,
            q_prescale=q_prescale,
            reduce_nwarps=reduce_nwarps,
        )

    assert q.dim() == 4, f"expected 4D q, got shape {tuple(q.shape)}"
    _require_device_resident_codec_tables(loader, q.device, "tq_splitk_batch_mtp_decode")
    num_seqs, block_m, num_qo_heads, head_dim = q.shape
    # TKV_ACCEPT_INVARIANT: same single-partition pin as the single-token
    # wrapper, so verify rows partition KV and reduce partials in the same
    # order the c=1 decode wrapper uses for the same kv_len.
    _flags = tkv_flags()
    _pins = accept_invariant_pins(_flags)
    if _pins is not None:
        num_splits = _pins.num_splits
        # Same pin as the single-token wrapper (the shape-aware pick
        # would give 8 here against decode's 4).
        tile_tokens = _pins.tile_tokens
        reduce_nwarps = _pins.mtp_reduce_nwarps
    _bm_ceil = mtp_block_m_ceiling()
    assert 2 <= block_m <= _bm_ceil, (
        f"block_m must be in {{2..{_bm_ceil}}} (the split-K kernel's ceiling), got {block_m}"
    )
    num_kv_heads = loader.num_kv_heads
    gqa_ratio = num_qo_heads // num_kv_heads
    is_bypass = not fmt.codec
    vec_size = (
        resolve_bypass_vec_size(head_dim, "tq_splitk_batch_mtp_decode")
        if is_bypass
        else resolve_vec_size(head_dim, "tq_splitk_batch_mtp_decode")
    )
    if is_bypass and head_dim != vec_size * 32 and fuse_q_rot:
        raise ValueError(
            "tq_splitk_batch_mtp_decode: fused codec Q rotation requires a "
            "power-of-two padded codec head; raw bypass tails use pre-scaled Q"
        )
    # TILE_TOKENS: None => shape-aware spill-bounded pick (lifts large-head
    # shapes off the GQA pin; D<=128 stays at gqa_ratio = byte-identical).
    # Deterministic in (block_m, gqa, vec) → stable under CUDAGraph capture.
    if tile_tokens is None:
        tile_tokens = mtp_tile_tokens_for_shape(block_m, gqa_ratio, vec_size)
    # A tile no row of the narrow tensor-core body fits takes the SIMT
    # verify, loudly (_verify_mma_tile_gate); the module accessor reaches the
    # same answer from the same tile, so bake and dispatch name one build.
    if not is_bypass:
        _verify_mma_tile_gate(
            gqa_ratio,
            vec_size,
            tile_tokens,
            loader.k_bw,
            loader.v_bw,
            verify_mma_on(
                gqa_ratio,
                vec_size=vec_size,
                k_bit_width=loader.k_bw,
                v_bit_width=loader.v_bw,
                smem_half=mtp_smem_half(),
                emit_aging_scores=aging_scores_out is not None,
                loader_kind="codec",
                fuse_q_rot=fuse_q_rot,
                ring=ring_build(loader),
            ),
        )
    # The tensor-core verify bodies copy the cache in 16-byte chunks; a
    # cache laid out otherwise builds the SIMT body for this call, loudly.
    loader_kind_str = "bypass" if is_bypass else "codec"
    k_bw_arg = 4 if is_bypass else loader.k_bw
    v_bw_arg = 4 if is_bypass else loader.v_bw
    mma_shape = verify_mma_on(
        gqa_ratio,
        vec_size=vec_size,
        k_bit_width=k_bw_arg,
        v_bit_width=v_bw_arg,
        smem_half=mtp_smem_half(),
        emit_aging_scores=aging_scores_out is not None,
        loader_kind=loader_kind_str,
        fuse_q_rot=fuse_q_rot,
        ring=ring_build(loader),
        tile_tokens=tile_tokens,
    ) or verify_mma_wide_on(
        vec_size,
        gqa_ratio,
        loader_kind=loader_kind_str,
        emit_aging_scores=aging_scores_out is not None,
        ring=ring_build(loader),
    )
    layout_ok = _mma_layout_gate("verify", loader, vec_size, head_dim, mma_shape)
    # Row tiling splits the block's rows over sibling CTAs, which changes
    # neither the split partition nor the phase-2 reduce, but does change
    # the compiled arithmetic's instantiation; the accept-invariant build
    # stays on the single-CTA block it was pinned against.
    # The tensor-core body keeps a (row, head group)'s state in a warp of its
    # own and shares each staged sub-tile across the block's rows, so
    # splitting the block over sibling CTAs only repeats the dequant; it
    # takes the widest tile its CTA fits (verify_mma_row_tile; the whole
    # block up to eight heads per KV head) unless TKV_MTP_ROW_TILE pins one,
    # and under the accept-invariant pins too: a row's arithmetic does not
    # depend on its siblings.
    mma_rows = (
        mtp_row_tile_flag() <= 0
        and verify_mma_on(
            gqa_ratio,
            vec_size=vec_size,
            k_bit_width=k_bw_arg,
            v_bit_width=v_bw_arg,
            smem_half=mtp_smem_half(),
            emit_aging_scores=aging_scores_out is not None,
            loader_kind=loader_kind_str,
            fuse_q_rot=fuse_q_rot,
            ring=ring_build(loader),
            tile_tokens=tile_tokens,
        )
        and layout_ok
    )
    # The body is the launch card's (verify_streamk_on): keyed per block_m, so a
    # card's stream-K and split verify builds coexist.
    streamk = (
        None
        if is_bypass
        else (
            True
            if page_token_mask is not None
            else verify_streamk_gqa(
                vec_size,
                block_m,
                gqa=gqa_ratio,
                ring=ring_build(loader),
                device=q.device,
                num_seqs=int(q.shape[0]),
            )
        )
    )
    if mma_rows:
        row_tile = verify_mma_row_tile(
            block_m,
            gqa_ratio,
            vec_size,
            tile_tokens,
            k_bw_arg,
            v_bw_arg,
            loader_kind=loader_kind_str,
        )
        if (
            not is_bypass
            and row_tile < int(block_m)
            and verify_packed_block(
                block_m,
                gqa_ratio,
                vec_size,
                loader.k_bw,
                loader.v_bw,
                streamk=bool(streamk),
                logical_head_dim=head_dim,
                score_mod=bool(softcap) or alibi_slopes is not None or rel_bias is not None,
                oscar_out=oscar_out is not None,
                int8=bool(streamk) and verify_streamk_int8(vec_size, device=q.device),
            )
        ):
            row_tile = int(block_m)
    elif _pins is not None and _pins.mtp_row_tile_full_block:
        row_tile = block_m
    else:
        row_tile = mtp_row_tile_for_shape(
            block_m,
            gqa_ratio,
            vec_size,
            tile_tokens,
            *(() if is_bypass else (loader.k_bw, loader.v_bw)),
        )
    # The wide body tiles its rows over CTAs (wide_verify_row_tile), under the
    # accept-invariant pins too.
    row_tile = mtp_verify_row_tile(
        row_tile,
        block_m,
        gqa_ratio,
        vec_size,
        tile_tokens,
        loader_kind="bypass" if is_bypass else "codec",
        emit_aging_scores=aging_scores_out is not None,
        ring=ring_build(loader),
        layout_ok=layout_ok,
    )

    assert num_splits >= 1

    emit_aging = aging_scores_out is not None
    if emit_aging:
        assert w_track > 0
        assert aging_scores_out.dtype == torch.float32
        assert aging_scores_out.shape == (num_seqs, num_qo_heads, w_track)

    emit_lse = validate_lse_out(lse_out, (num_seqs, block_m, num_qo_heads))
    sink_t = prepare_attn_sink(attn_sink, num_qo_heads, q, num_tokens=num_seqs * block_m)
    softcap = validate_softcap(softcap, "tq_splitk_batch_mtp_decode")
    alibi_t = prepare_alibi_slopes(alibi_slopes, num_qo_heads, q)
    rb_t = prepare_rel_bias(
        rel_bias,
        num_tokens=num_seqs * block_m,
        num_qo_heads=num_qo_heads,
        device=q.device,
        fn_name="tq_splitk_batch_mtp_decode",
        allow_logits=True,
    )
    require_rel_bias_alone(rb_t, softcap, alibi_t, "tq_splitk_batch_mtp_decode")
    prescale_t = prepare_q_prescale(q_prescale, head_dim, fuse_q_rot, "tq_splitk_batch_mtp_decode")
    if fuse_q_rot and oscar_q is not None:
        raise ValueError("fuse_q_rot and oscar_q are mutually exclusive")
    if is_bypass and (oscar_q is not None or oscar_out is not None):
        raise ValueError("OSCAR fusion requires the codec loader")

    # Pick RangePolicy at compile time from sliding_window. SWA bakes
    # the leftmost-row hoist into scan_lo (see RangePolicy_SWA in
    # ``_turbo_attn_decode.cu``); FullAttention falls back to
    # the per-iter mask.
    range_policy = _RANGE_SWA if int(sliding_window) > 0 else _RANGE_FULL

    if not fmt.codec:
        if page_token_mask is not None:
            raise NotImplementedError(
                "tq_splitk_batch_mtp_decode + BypassDecodeLoader does not "
                "implement page_token_mask (TKV-codec packed stream-K only)."
            )
        if emit_aging:
            raise NotImplementedError(
                "tq_splitk_batch_mtp_decode + BypassDecodeLoader does not "
                "implement aging-score emit (TKV-codec only)."
            )
        # One definition of the bypass verify build, shared with the bake
        # (bypass_mtp_compile_args). ``tile_tokens`` / ``row_tile`` are the
        # ones resolved above and must be forwarded: omitting them would
        # re-derive the served defaults, not this call's pins.
        compile_args = bypass_mtp_compile_args(
            gqa_ratio,
            vec_size,
            head_dim,
            block_m,
            sliding_window=sliding_window,
            tile_tokens=tile_tokens,
            row_tile=row_tile,
            reduce_nwarps=reduce_nwarps,
            emit_lse=emit_lse,
            fuse_q_rot=fuse_q_rot,
            io_fp16=loader.elem_dtype is torch.float16,
            mma_layout_ok=layout_ok,
            softcap=softcap,
            alibi=alibi_t is not None,
            relbias=rel_bias_form(rb_t),
        )
        mod = _get_unified_splitk_mtp_module(
            *compile_args.positional(), **compile_args.as_get_module_kwargs()
        )
        launch_args = MtpUnifiedSplitKBypassLaunchArgs(
            loader=loader,
            num_splits=num_splits,
            out=out,
            sliding_window=sliding_window,
            lse_out=lse_out,
            sink_t=sink_t,
            prescale_t=prescale_t,
            reduce_nwarps=reduce_nwarps,
            alibi_t=alibi_t,
            rb_t=rb_t,
            **epilogue_operands(reduce_epilogue),
        )
        return finish_epilogue(
            mod,
            reduce_epilogue,
            mod.tq_decode_splitk_mtp_bypass(*launch_args.call_args(q.contiguous())),
        )

    _require_tkv_load_alignment(loader, vec_size, "tq_splitk_batch_mtp_decode")
    compile_args = MtpUnifiedSplitKCompileArgs(
        gqa_ratio=gqa_ratio,
        ring=ring_build(loader),
        vec_size=vec_size,
        k_bit_width=loader.k_bw,
        v_bit_width=loader.v_bw,
        block_m=block_m,
        tile_tokens=tile_tokens,
        range_policy=range_policy,
        emit_aging_scores=emit_aging,
        emit_lse=emit_lse,
        fuse_q_rot=fuse_q_rot,
        fuse_oscar_q=oscar_q is not None,
        fuse_oscar_out=oscar_out is not None,
        reduce_nwarps=reduce_nwarps,
        row_tile=row_tile,
        # Read off the loader, exactly as the single-token wrapper does: the
        # loader's centroids buffer IS the flat group-2 codebook on a VQ side,
        # so the compiled variant has to agree with it or the dequant reads a
        # scalar-Lloyd table's worth of a 4**bw-entry buffer.
        vq_mode_k=bool(loader.vq_mode_k),
        vq_mode_v=bool(loader.vq_mode_v),
        mma_layout_ok=layout_ok,
        logical_head_dim=head_dim,
        softcap=softcap,
        alibi=alibi_t is not None,
        relbias=rel_bias_form(rb_t),
        streamk=streamk,
    )
    mod = _get_unified_splitk_mtp_module(
        *compile_args.positional(), **compile_args.as_get_module_kwargs()
    )
    launch_args = MtpUnifiedSplitKCodecLaunchArgs(
        loader=loader,
        num_splits=num_splits,
        out=out,
        sliding_window=sliding_window,
        aging_scores_out=aging_scores_out,
        aging_window_start=aging_window_start,
        w_track=w_track,
        lse_out=lse_out,
        sink_t=sink_t,
        prescale_t=prescale_t,
        oscar_q_t=oscar_q,
        oscar_out_t=oscar_out,
        vec_dequant=_VEC_DEQUANT_ENABLED,
        reduce_nwarps=reduce_nwarps,
        page_token_mask=page_token_mask,
        alibi_t=alibi_t,
        rb_t=rb_t,
        **epilogue_operands(reduce_epilogue),
    )
    return finish_epilogue(
        mod,
        reduce_epilogue,
        mod.tq_decode_splitk_mtp(*launch_args.call_args(q.contiguous())),
    )
