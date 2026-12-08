# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"MLA paged decode over the shared split-K kernel."

from __future__ import annotations

import logging
import os
from functools import cache

import torch

from tkv.codec import TkvCodec
from tkv.config import tkv_flags
from tkv.core import packed_dim
from tkv.kernels._jit_common import (
    compile_kernel,
    ensure_cuda_home,
)
from tkv.kernels.page_metadata import prepare_mla_decode_pages as _page_metadata

_log = logging.getLogger(__name__)
_routes_seen: set = set()


def _note_route(kind: str, body: str, **shape) -> None:
    "Log each distinct (kind, body, shape) a process launches once: which body serves it."
    key = (kind, body, tuple(sorted(shape.items())))
    if key in _routes_seen:
        return
    _routes_seen.add(key)
    _log.info("MLA %s: %s, %s", kind, body, " ".join(f"{k}={v}" for k, v in sorted(shape.items())))


ensure_cuda_home()

_UNIFIED_SPLITK_CU = os.path.join(os.path.dirname(__file__), "_turbo_attn_decode.cu")

_mla_module_cache: dict[tuple, object] = {}
_mla_mtp_module_cache: dict[tuple, object] = {}

# Cached SM count per device — get_device_properties is not free in a
# decode loop.
_NUM_SMS_CACHE: dict[int, int] = {}


def _max_seq_len_bound(block_table: torch.Tensor, page_size: int) -> int:
    "Return the host-side sequence-length bound from the block table."
    return int(block_table.shape[1]) * int(page_size) if block_table.shape[0] else 0


def _num_sms_cached(device: torch.device) -> int:
    idx = device.index if device.index is not None else torch.cuda.current_device()
    n = _NUM_SMS_CACHE.get(idx)
    if n is None:
        n = int(torch.cuda.get_device_properties(idx).multi_processor_count)
        _NUM_SMS_CACHE[idx] = n
    return n


def device_sm_count(device: torch.device) -> int:
    "The SM count of ``device``, read once per device index."
    return _num_sms_cached(device)


#: The MLA decode cells (:mod:`tkv.runtime.mla.decode_tune`), which the runtime
#: installs on import (it sits above the kernels). A launch with nothing fixed asks
#: them for its body, splits and tile; without them it takes the stream-K body where
#: that serves, else the latent body at the split heuristic.
_DECODE_CELLS = None


def install_decode_cells(cells) -> None:
    "Install the module that resolves an MLA launch's decode cell."
    global _DECODE_CELLS
    _DECODE_CELLS = cells


_MLA_CPP_HEADER = r"""
#include <torch/extension.h>
torch::Tensor tq_decode_unified_splitk_mla(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int rope_off, int k_packed_dim,
    double scale,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    int reduce_groups, int fill_rows);
""".strip()


_MLA_MTP_CPP_HEADER = r"""
#include <torch/extension.h>
torch::Tensor tq_decode_splitk_mtp_mla(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor k_centroids,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int k_packed_off, int k_norm_off, int rope_off, int k_packed_dim,
    double scale,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    c10::optional<torch::Tensor> window_span_opt);
""".strip()


def _read_mma_flag() -> int:
    "Read and validate the decode MMA flag."
    raw = tkv_flags().decode_mma
    if raw not in ("", "0", "1"):
        raise ValueError(f"TKV_DECODE_MMA must be '', '0' or '1' (got {raw!r}).")
    return int(raw != "0")


_DECODE_MMA = _read_mma_flag()


#: Development override of the latent body's shape, ``"P,K8,S"`` (dim
#: slices per head group, 8-dim Q.K^T chunks, ring stages). Empty: the
#: header defaults. Carried in the cache name, so builds never alias.
_LATENT_MMA_DEV_ENV = "TKV_LATENT_MMA_DEV"


def latent_mma_defines(block_m: int = 1, *, single_stage: bool = False) -> dict:
    "Return build defines for latent MMA, if enabled."
    if not _DECODE_MMA:
        return {}
    d = {"TQ_DECODE_MMA": 1}
    dev = tkv_flags().latent_mma_dev
    if single_stage and not dev:
        dev = "4,0,1,1"
    if dev:
        p, k8, st, rs = (int(x) for x in (dev + ",0").split(",")[:4])
        d.update(
            TQ_MMA_LATENT_DPARTS=p,
            TQ_MMA_LATENT_QK_K8=k8,
            TQ_MMA_LATENT_STAGES=st,
            TQ_MMA_LATENT_QK_RESID=rs,
        )
    return d


def latent_mma_tag(block_m: int = 1, *, single_stage: bool = False) -> str:
    d = latent_mma_defines(block_m, single_stage=single_stage)
    if not d:
        return ""
    if "TQ_MMA_LATENT_DPARTS" in d:
        return (
            f"_mma1p{d['TQ_MMA_LATENT_DPARTS']}k{d['TQ_MMA_LATENT_QK_K8']}"
            f"s{d['TQ_MMA_LATENT_STAGES']}r{d['TQ_MMA_LATENT_QK_RESID']}"
        )
    return "_mma1"


#: Range-policy enum, mirrored from ``TQ_RANGE_POLICY`` in the .cu.
_RANGE_FULL = 0
_RANGE_SWA = 1


#: Warp-count ceiling for an MLA CTA.
#:
#: ``TQ_GQA_RATIO`` is the CTA's warp count, so it sets the block size and
#: therefore the ptxas register ceiling (``65536 / (32 * gqa_ratio)`` per
#: thread). At 32 warps the block is 1024 threads and that ceiling is 64,
#: below the kernel's live set (``q_reg[VEC] + o_reg[VEC] + q_tail[VEC_R]
#: + s[TILE_TOKENS]`` alone is 66 registers at VEC=16, TILE_TOKENS=32), so
#: ptxas spills at every tile width. 16 warps doubles the ceiling to 128,
#: which the kernel fits spill-free, and doubles the grid.
_MAX_MLA_WARPS = 16


def default_mla_gqa_ratio(num_heads: int) -> int:
    "Choose the number of Q heads per MLA CTA."
    g = int(num_heads)
    while g > _MAX_MLA_WARPS or (num_heads % g) != 0:
        g //= 2
        if g < 1:
            raise ValueError(f"cannot pick an MLA gqa_ratio for num_heads={num_heads}")
    return g


#: Per-thread register file limit on the supported architectures.
_MAX_REGS_PER_THREAD = 255
_REGS_PER_SM = 65536


def default_mla_mtp_gqa_ratio(num_heads: int, vec_size: int, block_m: int) -> int:
    "Choose the number of Q heads per MLA MTP CTA."
    g = default_mla_gqa_ratio(num_heads)
    if latent_mma_defines(block_m):
        # The tensor-core body carries (draft row, head) query columns, at
        # most 32 per CTA; registers do not grow with them.
        while g > 1 and g * int(block_m) > 32:
            g //= 2
        return g
    if int(vec_size) < 8:
        return g
    while g > 1 and _REGS_PER_SM // (32 * g) < _MAX_REGS_PER_THREAD:
        g //= 2
    return g


def vec_size_r_for(rope_head_dim: int) -> int:
    """Per-lane score-tail width for ``rope_head_dim``, rounded up to the warp."""
    return (int(rope_head_dim) + 31) // 32


#: The wide body's tile axis (``_turbo_attn_decode_mma_wide.cuh``): 16 runs
#: two token groups where SMEM fits them, 4 one group on a three-deep ring.
MLA_WIDE_TILE_TOKENS = (4, 16)
#: Latent width and tail-block ceiling the wide body takes: four 128-dim
#: slices, each holding at most one 32-dim block of the tail.
_WIDE_LATENT_DIM = 512
_WIDE_MAX_GQA = 16


def mla_wide_geometry(
    *, gqa_ratio: int, nope_head_dim: int, rope_head_dim: int, block_m: int = 1
) -> bool:
    "Whether the wide tensor-core body builds for this shared-latent geometry."
    return (
        bool(_DECODE_MMA)
        and int(block_m) == 1
        and int(nope_head_dim) == _WIDE_LATENT_DIM
        and 1 <= vec_size_r_for(rope_head_dim) <= _WIDE_LATENT_DIM // 128
        and 1 <= int(gqa_ratio) <= _WIDE_MAX_GQA
    )


def mla_wide_ready(
    *,
    gqa_ratio: int,
    nope_head_dim: int,
    rope_head_dim: int,
    kv_cache: torch.Tensor,
    block_m: int = 1,
) -> bool:
    """Whether a launch's geometry and slab suit the wide body: pages that
    start on 16 bytes (its windows are read relative to that). The body also
    needs a table its one-term arm takes (``table_grid_fields``)."""
    return (
        mla_wide_geometry(
            gqa_ratio=gqa_ratio,
            nope_head_dim=nope_head_dim,
            rope_head_dim=rope_head_dim,
            block_m=block_m,
        )
        and kv_cache.is_cuda
        and torch.cuda.get_device_capability(kv_cache.device) >= (8, 0)
        and kv_cache.dtype == torch.uint8
        and kv_cache.dim() == 3
        and kv_cache.stride(2) == 1
        and kv_cache.data_ptr() % 16 == 0
        and kv_cache.stride(0) % 16 == 0
    )


#: A bench's override of the stream-K body's CTA, a leading part of the shape tuple
#: (token groups, ring stages, resident CTAs per SM the registers are held to, fewest
#: sub-tiles a CTA takes (0: the body's own), head dims per warp (128 or 64), the
#: score exchange (-1: by its size; 0 a buffer per slice; 1 one buffer the slices add into),
#: warp sets a slice's n-tiles split over); the rest is the default's.
_STREAMK_SHAPE_OVERRIDE: tuple[int, ...] = ()
_STREAMK_DEFAULT = (3, 2, 1, 0, 128, -1, 1)
#: Verify rows: one token group, each 128-dim slice's n-tiles over two warp sets so
#: a warp's O and Q stay in registers; an odd n-tile count takes 64-dim slices.
_STREAMK_ROWS_DEFAULT = (1, 3, 1, 0, 128, -1, 2)
_STREAMK_ROWS_ODD = (1, 3, 1, 0, 64, -1, 1)


def streamk_shape(block_m: int = 1, gqa_ratio: int = 1) -> tuple[int, ...]:
    "The stream-K CTA shape (groups, stages, min blocks per SM, min sub-tiles, slice, xadd, n-tile sets)."
    n_tiles = (block_m * gqa_ratio + 7) // 8
    if block_m == 1:
        base = _STREAMK_DEFAULT
    else:
        base = _STREAMK_ROWS_DEFAULT if n_tiles % 2 == 0 else _STREAMK_ROWS_ODD
    v = _STREAMK_SHAPE_OVERRIDE
    return tuple(v) + tuple(base[len(v) :])


def mla_streamk_verify_gqa_ratio(heads: int, rows: int) -> int:
    """Largest divisor that fits one verify block in 32 columns, or zero if none fits."""
    return max((g for g in range(1, heads + 1) if heads % g == 0 and rows * g <= 32), default=0)


def mla_streamk_geometry(
    *,
    gqa_ratio: int,
    nope_head_dim: int,
    rope_head_dim: int,
    k_bit_width: int,
    page_size: int,
    block_m: int = 1,
) -> bool:
    """Whether the stream-K body serves this geometry: 4-bit codes, a latent of
    128-dim slices, an even tail of at most one 32-dim block per slice, at most
    32 (row, head) columns a KV head, pages of whole 16-token sub-tiles."""
    return (
        int(k_bit_width) == 4
        and int(nope_head_dim) % 128 == 0
        and 128 <= int(nope_head_dim) <= 512
        and int(rope_head_dim) % 2 == 0
        and 1 <= vec_size_r_for(rope_head_dim) <= int(nope_head_dim) // 128
        and 1 <= int(gqa_ratio) <= 16
        and int(gqa_ratio) * int(block_m) <= 32
        and int(page_size) % 16 == 0
    )


def mla_streamk_ready(
    *,
    gqa_ratio: int,
    nope_head_dim: int,
    rope_head_dim: int,
    k_bit_width: int,
    page_size: int,
    kv_cache: torch.Tensor,
    block_m: int = 1,
) -> bool:
    """Whether the stream-K body serves this geometry (:func:`mla_streamk_geometry`)
    and slab: an sm_80+ device, dense 16-byte-aligned slots."""
    slot = mla_slot_bytes(nope_head_dim, rope_head_dim, k_bit_width)
    return (
        mla_streamk_geometry(
            gqa_ratio=gqa_ratio,
            nope_head_dim=nope_head_dim,
            rope_head_dim=rope_head_dim,
            k_bit_width=k_bit_width,
            page_size=page_size,
            block_m=block_m,
        )
        and kv_cache.is_cuda
        and torch.cuda.get_device_capability(kv_cache.device) >= (8, 0)
        and kv_cache.dtype == torch.uint8
        and kv_cache.dim() == 3
        and kv_cache.stride(2) == 1
        and kv_cache.stride(1) == slot
        and kv_cache.stride(0) % 16 == 0
        and kv_cache.data_ptr() % 16 == 0
    )


def _mla_defines(
    *,
    gqa_ratio: int,
    vec_size: int,
    rope_head_dim: int,
    k_bit_width: int,
    tile_tokens: int,
    block_m: int,
    range_policy: int,
    emit_lse: bool,
    single_stage: bool = False,
    wide: bool = False,
    streamk: bool = False,
    window_span: bool = False,
) -> dict:
    if streamk:
        sg, ss, sb, sm, sw, sx, sn = streamk_shape(block_m, gqa_ratio)
        sk = {
            "TQ_SK_SLICE": sw,
            "TQ_SK_XATOMIC": sx,
            "TQ_SK_NSETS": sn,
            "TQ_DECODE_STREAMK": 1,
            "TQ_SK_GROUPS": sg,
            "TQ_SK_STAGES": ss,
            "TQ_SK_MINB": sb,
            "TQ_SK_MIN_TILES": sm,
        }
    else:
        sk = {}
    return {
        "TQ_GQA_RATIO": int(gqa_ratio),
        "TQ_VEC_SIZE": int(vec_size),
        "TQ_VEC_SIZE_R": vec_size_r_for(rope_head_dim),
        "TQ_TAIL_DIM": int(rope_head_dim),
        "TQ_K_BIT_WIDTH": int(k_bit_width),
        # MlaDecodeLoader has no V codebook (V aliases K), but the axis
        # is part of the kernel template's constexpr set; pin it to K so
        # the on-disk name is stable.
        "TQ_V_BIT_WIDTH": int(k_bit_width),
        "TQ_BLOCK_M": int(block_m),
        "TQ_EMIT_AGING_SCORES": 0,
        "TQ_EMIT_LSE": int(bool(emit_lse)),
        "TQ_FUSE_Q_ROT": 0,
        "TQ_DECODE_MIN_BLOCKS_PER_SM": 0,
        "TQ_RANGE_POLICY": int(range_policy),
        "TQ_TILE_TOKENS": int(tile_tokens),
        "TQ_SMEM_HALF": 0,
        # The reduce's head-dim chunks fill the device when batch x heads
        # does not (the host runs it unchunked once they cover every SM).
        "TQ_REDUCE_NCHUNK": _reduce_nchunk(int(vec_size)),
        "TQ_PREFETCH": 0,
        **({} if streamk else latent_mma_defines(block_m, single_stage=single_stage and not wide)),
        **({"TQ_MLA_WIDE": 1} if wide else {}),
        **sk,
        # Only a span build names it, so every other build's text is unchanged.
        **({"TQ_WINDOW_SPAN": 1} if window_span else {}),
    }


def _reduce_nchunk(vec_size: int) -> int:
    from tkv.kernels.turbo_attn_decode import resolve_decode_variant_flags

    return int(resolve_decode_variant_flags(vec_size)[1])


def mla_cache_name(
    *,
    gqa_ratio: int,
    vec_size: int,
    rope_head_dim: int,
    k_bit_width: int,
    tile_tokens: int,
    block_m: int,
    range_policy: int,
    emit_lse: bool,
    single_stage: bool = False,
    wide: bool = False,
    streamk: bool = False,
    window_span: bool = False,
) -> str:
    "Return the on-disk module name for an MLA split-K variant."
    rng_tag = "swa" if range_policy == _RANGE_SWA else "full"
    lse_tag = "_lse1" if emit_lse else ""
    if streamk:
        sg, ss, sb, sm, sw, sx, sn = streamk_shape(block_m, gqa_ratio)
        body = (
            f"_sk{sg}s{ss}b{sb}"
            + (f"t{sm}" if sm else "")
            + (f"w{sw}" if sw != 128 else "")
            + (f"x{sx}" if sx >= 0 else "")
            + (f"n{sn}" if sn > 1 else "")
        )
    else:
        body = "_wx1" if wide else latent_mma_tag(block_m, single_stage=single_stage)
    return (
        f"tkv_unified_splitk_mla_g{gqa_ratio}_v{vec_size}_r{int(rope_head_dim)}"
        f"_k{k_bit_width}_m{block_m}_rng{rng_tag}{lse_tag}"
        f"_gms1_mw8_tt{int(tile_tokens)}{body}{'_ws1' if window_span else ''}_v2"
    )


def _bind_mla(path: str):
    from tkv.kernels import _devmod

    return _devmod.decode_variant(path, alibi=False, entries=["tq_decode_unified_splitk_mla"])


def _bind_mla_mtp(path: str):
    from tkv.kernels import _devmod

    return _devmod.decode_variant(path, alibi=False, entries=["tq_decode_splitk_mtp_mla"])


def _get_mla_module(
    *,
    gqa_ratio: int,
    vec_size: int,
    rope_head_dim: int,
    k_bit_width: int,
    tile_tokens: int,
    range_policy: int = _RANGE_FULL,
    emit_lse: bool = False,
    block_m: int = 1,
    device_only: bool = False,
    in_process: bool = False,
    single_stage: bool = False,
    wide: bool = False,
    streamk: bool = False,
    window_span: bool = False,
):
    "Compile or retrieve an MLA split-K kernel module."
    # Not a build axis (meta ABI 5): the launch takes the LSE form its lse_out asks for.
    emit_lse = False
    mtp = block_m > 1
    builder, device = compile_kernel, {}
    if device_only:
        from tkv.kernels._devmod import compile_device_kernel as builder
    elif not in_process:
        device = {"device_variant": _bind_mla_mtp if mtp else _bind_mla}
    key = (
        gqa_ratio,
        vec_size,
        int(rope_head_dim),
        k_bit_width,
        tile_tokens,
        range_policy,
        bool(emit_lse),
        block_m,
        latent_mma_tag(block_m, single_stage=single_stage),
        bool(wide),
        streamk_shape(block_m, gqa_ratio) if streamk else None,
        bool(window_span),
    )
    return builder(
        **device,
        cu_path=_UNIFIED_SPLITK_CU,
        cpp_header=_MLA_MTP_CPP_HEADER if mtp else _MLA_CPP_HEADER,
        exported_functions=(
            ["tq_decode_splitk_mtp_mla"] if mtp else ["tq_decode_unified_splitk_mla"]
        ),
        cache_name=mla_cache_name(
            gqa_ratio=gqa_ratio,
            vec_size=vec_size,
            rope_head_dim=rope_head_dim,
            k_bit_width=k_bit_width,
            tile_tokens=tile_tokens,
            block_m=block_m,
            range_policy=range_policy,
            emit_lse=emit_lse,
            single_stage=single_stage,
            wide=wide,
            streamk=streamk,
            window_span=window_span,
        ),
        defines=_mla_defines(
            gqa_ratio=gqa_ratio,
            vec_size=vec_size,
            rope_head_dim=rope_head_dim,
            k_bit_width=k_bit_width,
            tile_tokens=tile_tokens,
            block_m=block_m,
            range_policy=range_policy,
            emit_lse=emit_lse,
            single_stage=single_stage,
            wide=wide,
            streamk=streamk,
            window_span=window_span,
        ),
        cache_dict=_mla_mtp_module_cache if mtp else _mla_module_cache,
        key=key,
        kernel_label="MLA unified split-K kernel",
        params_repr=(
            f"gqa_ratio={gqa_ratio} vec_size={vec_size} rope={rope_head_dim} "
            f"k_bw={k_bit_width} block_m={block_m} tile_tokens={tile_tokens} "
            f"range={'swa' if range_policy == _RANGE_SWA else 'full'} "
            f"emit_lse={emit_lse}"
        ),
    )


def _single_stage_geometry(heads: int, nope: int, rope: int, bits: int) -> bool:
    return (heads, nope, rope, bits) == (8, 512, 64, 4)


@cache
def _single_stage_device(device: torch.device) -> bool:
    if device.type != "cuda":
        return False
    props = torch.cuda.get_device_properties(device)
    return (props.major, props.minor, props.multi_processor_count) == (8, 9, 48)


def _auto_num_splits(
    seq_len: int, num_seqs: int, num_heads: int, num_sms: int = 128, groups: int = 0
) -> int:
    "Choose the heuristic split count for MLA decode."
    if seq_len < 256:
        return 2
    if seq_len < 1024:
        s_ctx = 4
    elif seq_len < 4096:
        s_ctx = 16
    elif seq_len < 16384:
        s_ctx = 32
    elif seq_len < 32768:
        s_ctx = 64
    else:
        s_ctx = 128

    s = max(2, s_ctx // max(num_seqs, 1))

    min_tokens_per_split = 256
    max_s_for_amortisation = max(2, seq_len // min_tokens_per_split)
    target = max(2, num_sms // max(num_seqs, 1))
    target = min(target, max_s_for_amortisation)
    s = max(s, target)
    if groups > 0 and latent_mma_defines():
        # The tensor-core body keeps two CTAs resident per SM and walks a
        # split in 16-token sub-tiles, so it wants two waves of CTAs over
        # every (sequence, head group) and pays for splits down to 128
        # tokens.
        want = -(-2 * num_sms // (max(num_seqs, 1) * groups))
        s = max(s, min(want, max(2, seq_len // 128)))
    return s


def mla_auto_num_splits(
    seq_len: int, num_seqs: int, num_heads: int, num_sms: int = 128, groups: int = 0
) -> int:
    "The heuristic split count for an MLA decode launch no cell decides."
    return _auto_num_splits(seq_len, num_seqs, num_heads, num_sms, groups)


def mla_slot_layout(
    nope_head_dim: int, rope_head_dim: int, k_bit_width: int
) -> tuple[int, int, int, int]:

    k_pd = packed_dim(k_bit_width, nope_head_dim)
    return 0, k_pd, k_pd + 2, k_pd


def _pack_q(q_nope: torch.Tensor, q_rope: torch.Tensor) -> torch.Tensor:
    "Concatenate query components into the kernel's expected layout."
    return torch.cat([q_nope, q_rope], dim=-1).contiguous()


def _validate_mla_q(q_nope: torch.Tensor, q_rope: torch.Tensor, rank: int) -> None:
    assert q_nope.dim() == rank, f"q_nope must be {rank}D, got {tuple(q_nope.shape)}"
    assert q_rope.dim() == rank, f"q_rope must be {rank}D, got {tuple(q_rope.shape)}"
    assert q_nope.shape[:-1] == q_rope.shape[:-1], (
        f"q_nope/q_rope leading dims must match: {tuple(q_nope.shape)} vs {tuple(q_rope.shape)}"
    )


def tq_mla_batch_decode(
    q_nope: torch.Tensor,  # [N, H, nope_head_dim] bf16, Q-rotated
    q_rope: torch.Tensor,  # [N, H, rope_head_dim] bf16
    kv_cache: torch.Tensor,  # [num_blocks, page_size, slot_bytes] uint8
    k_centroids: torch.Tensor,  # [1 << k_bit_width] fp32
    block_table: torch.Tensor,  # [N, max_blocks] int32
    seq_lens: torch.Tensor,  # [N] int32
    *,
    scale: float,
    page_size: int,
    k_bit_width: int,
    out: torch.Tensor | None = None,
    num_splits: int | None = None,
    attn_sink: torch.Tensor | None = None,
    reduce_groups: int = 1,
    sliding_window: int = 0,
    lse_out: torch.Tensor | None = None,
    gqa_ratio: int | None = None,
    tile_tokens: int | None = None,
    max_seq_len: int | None = None,
    page_metadata: tuple[torch.Tensor, torch.Tensor, torch.Tensor] | None = None,
    pick_batch: int | None = None,
    body: str | None = None,
) -> torch.Tensor:
    """Run batched single-token MLA decode over the shared-KV cache.

    ``num_splits`` and ``tile_tokens`` left unset come from the layer shape's
    decode cells (:mod:`tkv.runtime.mla.decode_tune`), keyed on the batch
    ``pick_batch`` (default ``N``) and the bucket of ``max_seq_len``. Rows
    that must reproduce a one-sequence decode bit for bit (a verify scoring
    its rows as sequences) pass ``pick_batch=1`` and that decode's bound;
    the kernel then also sizes its live splits for ``pick_batch`` sequences.
    A layer the wide body can serve runs whichever body its decode cell
    names; ``body`` ("wide" or "latent") fixes it, as a sweep timing one does.
    """
    assert body in (None, "wide", "latent", "streamk"), f"unknown body {body!r}"
    _validate_mla_q(q_nope, q_rope, 3)
    N, H, d_nope = q_nope.shape
    d_rope = q_rope.shape[2]
    assert 2 <= k_bit_width <= 8, f"k_bit_width 2..8, got {k_bit_width}"
    assert d_nope % 32 == 0, f"MLA nope dim must be a multiple of 32 (got {d_nope})"
    assert d_rope > 0, f"MLA rope dim must be positive (got {d_rope})"

    g = int(gqa_ratio) if gqa_ratio is not None else default_mla_gqa_ratio(H)
    assert H % g == 0, f"num_heads {H} not divisible by gqa_ratio {g}"
    if body == "streamk":
        assert mla_streamk_ready(
            gqa_ratio=g,
            nope_head_dim=d_nope,
            rope_head_dim=d_rope,
            k_bit_width=k_bit_width,
            page_size=page_size,
            kv_cache=kv_cache,
        ), "the stream-K body does not serve this geometry or slab"
        return _mla_streamk_decode(
            q_nope,
            q_rope,
            kv_cache,
            k_centroids,
            block_table,
            seq_lens,
            scale=scale,
            page_size=page_size,
            k_bit_width=k_bit_width,
            out=out,
            ctas=num_splits,
            attn_sink=attn_sink,
            sliding_window=sliding_window,
            lse_out=lse_out,
            gqa_ratio=g,
            page_metadata=page_metadata,
        )
    cells = _DECODE_CELLS
    ready = mla_wide_ready(
        gqa_ratio=g, nope_head_dim=d_nope, rope_head_dim=d_rope, kv_cache=kv_cache
    )
    grid = (cells.table_grid_fields(k_centroids) or ()) if ready and cells is not None else ()
    # The wide body runs the shared latent as one term only.
    eligible = ready and bool(grid)
    wide = (
        eligible
        and body != "latent"
        and (tile_tokens is None or int(tile_tokens) in MLA_WIDE_TILE_TOKENS)
    )

    msl = max_seq_len if max_seq_len is not None else _max_seq_len_bound(block_table, page_size)
    if num_splits is None:
        num_splits = tkv_flags().mla_decode_splits
    # A launch the cells decide may take the stream-K body.
    sk_ok = (
        body is None
        and num_splits is None
        and tile_tokens is None
        and not pick_batch
        and reduce_groups == 1
        and mla_streamk_ready(
            gqa_ratio=g,
            nope_head_dim=d_nope,
            rope_head_dim=d_rope,
            k_bit_width=k_bit_width,
            page_size=page_size,
            kv_cache=kv_cache,
        )
    )

    def static_tile_tokens(*, wide: bool, gqa_ratio: int) -> int:
        # No cells, no grid: the wide body is never eligible, and the latent body's tile is g.
        return cells.static_tile_tokens(wide=wide, gqa_ratio=gqa_ratio) if cells else gqa_ratio

    if num_splits is not None and tile_tokens is None:
        tile_tokens = static_tile_tokens(wide=bool(wide), gqa_ratio=g)
    if num_splits is None and cells is None:
        if sk_ok:
            return _mla_streamk_decode(
                q_nope,
                q_rope,
                kv_cache,
                k_centroids,
                block_table,
                seq_lens,
                scale=scale,
                page_size=page_size,
                k_bit_width=k_bit_width,
                out=out,
                ctas=None,
                attn_sink=attn_sink,
                sliding_window=sliding_window,
                lse_out=lse_out,
                gqa_ratio=g,
                page_metadata=page_metadata,
            )
        num_splits = _auto_num_splits(int(msl), N, H, _num_sms_cached(q_nope.device), groups=H // g)
        if tile_tokens is None:
            tile_tokens = g
    if num_splits is None:
        shape = cells.MlaDecodeShape(
            num_heads=H,
            gqa_ratio=g,
            nope_head_dim=d_nope,
            rope_head_dim=d_rope,
            k_bit_width=k_bit_width,
            page_size=int(page_size),
            wide=eligible,
            grid=grid,
            streamk=sk_ok,
        )
        p_splits, p_tt, p_body = cells.mla_decode_pick(
            shape, q_nope.device, batch=int(pick_batch or N), max_seq_len=int(msl)
        )
        if p_body == "streamk":
            return _mla_streamk_decode(
                q_nope,
                q_rope,
                kv_cache,
                k_centroids,
                block_table,
                seq_lens,
                scale=scale,
                page_size=page_size,
                k_bit_width=k_bit_width,
                out=out,
                ctas=None,
                attn_sink=attn_sink,
                sliding_window=sliding_window,
                lse_out=lse_out,
                gqa_ratio=g,
                page_metadata=page_metadata,
            )
        p_wide = p_body == "wide"
        num_splits = p_splits
        if body is None:
            wide = (
                eligible
                and p_wide
                and (tile_tokens is None or int(tile_tokens) in MLA_WIDE_TILE_TOKENS)
            )
        if tile_tokens is None:
            tile_tokens = p_tt if wide == p_wide else static_tile_tokens(wide=wide, gqa_ratio=g)
    tt = int(tile_tokens)
    num_splits = max(1, int(num_splits))

    from tkv.kernels._turbo_attn_decode_common import prepare_attn_sink

    sink_t = prepare_attn_sink(attn_sink, H, q_nope)
    k_packed_off, k_norm_off, rope_off, k_pd = mla_slot_layout(d_nope, d_rope, k_bit_width)
    indices, indptr, lpl = page_metadata or _page_metadata(block_table, seq_lens, page_size)

    # Use host-known graph geometry only. The device reads the live page
    # lengths on replay. One staging buffer leaves the reduction order intact.
    single_stage = (
        _DECODE_MMA
        and not wide
        and not tkv_flags().latent_mma_dev
        and _single_stage_geometry(H, d_nope, d_rope, k_bit_width)
        and (N, g, tt, page_size, num_splits, msl) == (1, 8, 8, 128, 128, 65536)
        and sliding_window == 0
        and lse_out is None
        and attn_sink is None
        and reduce_groups == 1
        and q_nope.dtype == q_rope.dtype == torch.bfloat16
        and kv_cache.dtype == torch.uint8
        and kv_cache.shape[1:] == (page_size, mla_slot_bytes(d_nope, d_rope, k_bit_width))
        and _single_stage_device(q_nope.device)
    )
    mod = _get_mla_module(
        single_stage=bool(single_stage),
        gqa_ratio=g,
        vec_size=d_nope // 32,
        rope_head_dim=d_rope,
        k_bit_width=k_bit_width,
        tile_tokens=tt,
        range_policy=_RANGE_SWA if sliding_window > 0 else _RANGE_FULL,
        emit_lse=lse_out is not None,
        wide=bool(wide),
    )
    _note_route(
        "decode",
        "wide" if wide else ("latent single-stage" if single_stage else "latent"),
        heads=H,
        gqa=g,
        splits=num_splits,
        tile=tt,
        pick_batch=int(pick_batch or 0),
    )
    return mod.tq_decode_unified_splitk_mla(
        _pack_q(q_nope, q_rope),
        kv_cache.contiguous(),
        k_centroids.contiguous().float(),
        indices,
        indptr,
        lpl,
        H // g,
        int(page_size),
        int(k_packed_off),
        int(k_norm_off),
        int(rope_off),
        int(k_pd),
        float(scale),
        int(num_splits),
        out,
        int(sliding_window),
        lse_out,
        sink_t,
        int(reduce_groups),
        int(pick_batch) * (H // g) if pick_batch else 0,
    )


def _mla_streamk_decode(
    q_nope,
    q_rope,
    kv_cache,
    k_centroids,
    block_table,
    seq_lens,
    *,
    scale,
    page_size,
    k_bit_width,
    out,
    ctas,
    attn_sink,
    sliding_window,
    lse_out,
    gqa_ratio,
    page_metadata,
    window_span=None,
):
    """The stream-K body: one persistent launch, its combine fused (no reduce).
    ``ctas`` caps the grid (None: every resident CTA of the device). Rank-4 Q
    (N, M, H, D) is M verify rows a sequence."""
    block_m = q_nope.shape[1] if q_nope.dim() == 4 else 1
    H, d_nope = q_nope.shape[-2:]
    d_rope = q_rope.shape[-1]
    g = int(gqa_ratio)
    _note_route(
        "verify rows" if block_m > 1 else "decode",
        "stream-K",
        rows=block_m,
        heads=H,
        gqa=g,
        shape=",".join(map(str, streamk_shape(block_m, g))),
    )
    from tkv.kernels._turbo_attn_decode_common import prepare_attn_sink

    sink_t = prepare_attn_sink(attn_sink, H, q_nope)
    k_packed_off, k_norm_off, rope_off, k_pd = mla_slot_layout(d_nope, d_rope, k_bit_width)
    indices, indptr, lpl = page_metadata or _page_metadata(block_table, seq_lens, page_size)
    mod = _get_mla_module(
        gqa_ratio=g,
        vec_size=d_nope // 32,
        rope_head_dim=d_rope,
        k_bit_width=k_bit_width,
        tile_tokens=16,
        range_policy=_RANGE_SWA if sliding_window > 0 else _RANGE_FULL,
        emit_lse=lse_out is not None,
        streamk=True,
        **({"block_m": int(block_m)} if block_m > 1 else {}),
        **({"window_span": True} if window_span is not None else {}),
    )
    args = (
        _pack_q(q_nope, q_rope),
        kv_cache,
        k_centroids.contiguous().float(),
        indices,
        indptr,
        lpl,
        H // g,
        int(page_size),
        int(k_packed_off),
        int(k_norm_off),
        int(rope_off),
        int(k_pd),
        float(scale),
        int(ctas or 0),
        out,
        int(sliding_window),
        lse_out,
        sink_t,
    )
    if block_m > 1:
        return mod.tq_decode_splitk_mtp_mla(*args, window_span)
    return mod.tq_decode_unified_splitk_mla(*args, 1, 0)


def tq_mla_batch_mtp_decode(
    q_nope: torch.Tensor,  # [N, block_m, H, nope_head_dim] bf16, Q-rotated
    q_rope: torch.Tensor,  # [N, block_m, H, rope_head_dim] bf16
    kv_cache: torch.Tensor,
    k_centroids: torch.Tensor,
    block_table: torch.Tensor,
    seq_lens: torch.Tensor,
    *,
    scale: float,
    page_size: int,
    k_bit_width: int,
    out: torch.Tensor | None = None,
    num_splits: int | None = None,
    attn_sink: torch.Tensor | None = None,
    sliding_window: int = 0,
    lse_out: torch.Tensor | None = None,
    gqa_ratio: int | None = None,
    tile_tokens: int | None = None,
    max_seq_len: int | None = None,
    page_metadata: tuple[torch.Tensor, torch.Tensor, torch.Tensor] | None = None,
    body: str | None = None,
    window_span: torch.Tensor | None = None,
) -> torch.Tensor:
    """Run batched MLA multi-token prediction decode. ``body="streamk"`` runs the
    rows through the stream-K body as packed (row, head) columns; ``num_splits``
    then caps its grid (None: every resident CTA).

    ``window_span`` [N, 2] int32 (offset, count): under sequence-sharded KV, the
    verify-window offsets ``[o, o + n)`` of the last ``block_m`` positions this
    rank holds, at the end of its position-ordered keys. Row r then sees
    ``clamp(seq_len - o - n + 1 + r, seq_len - n, seq_len)`` local keys; (0, M)
    is the unsharded bound and (0, 0) every local key. Every MLA verify body
    (stream-K, latent tensor-core, SIMT split-K) serves it from a build of its
    own (TQ_WINDOW_SPAN); None launches exactly the build it always did."""
    assert body in (None, "streamk"), f"unknown body {body!r}"
    if window_span is not None:
        if sliding_window > 0:
            raise ValueError("window_span does not compose with sliding_window > 0")
        if (
            window_span.dtype != torch.int32
            or window_span.shape != (q_nope.shape[0], 2)
            or window_span.device != q_nope.device
        ):
            raise ValueError(
                f"window_span must be int32 [{q_nope.shape[0]}, 2] on {q_nope.device}, got "
                f"{window_span.dtype} {tuple(window_span.shape)} on {window_span.device}"
            )
        window_span = window_span.contiguous()
    if body is None and num_splits is None and tile_tokens is None and gqa_ratio is None:
        # Unfixed rows take the stream-K body wherever it serves them.
        d_nope_, d_rope_ = q_nope.shape[-1], q_rope.shape[-1]
        H_, M_ = q_nope.shape[2], q_nope.shape[1]
        # As many heads a KV unit as 32 columns hold: all of them reads the
        # latent once a step; past that the units of a sequence share it in L2.
        g_ = mla_streamk_verify_gqa_ratio(H_, M_)
        if g_ and mla_streamk_ready(
            gqa_ratio=g_,
            nope_head_dim=d_nope_,
            rope_head_dim=d_rope_,
            k_bit_width=k_bit_width,
            page_size=page_size,
            kv_cache=kv_cache,
            block_m=M_,
        ):
            body = "streamk"
    _validate_mla_q(q_nope, q_rope, 4)
    N, block_m, H, d_nope = q_nope.shape
    d_rope = q_rope.shape[3]
    assert 2 <= k_bit_width <= 8, f"k_bit_width 2..8, got {k_bit_width}"
    assert block_m >= 2, f"MTP requires block_m >= 2, got {block_m}"
    assert d_nope % 32 == 0, f"MLA nope dim must be a multiple of 32 (got {d_nope})"
    assert d_rope > 0, f"MLA rope dim must be positive (got {d_rope})"

    vec_size = d_nope // 32
    if body == "streamk":
        # Every head a KV head serves, as far as 32 columns hold them.
        g = int(gqa_ratio) if gqa_ratio is not None else mla_streamk_verify_gqa_ratio(H, block_m)
        assert mla_streamk_ready(
            gqa_ratio=g,
            nope_head_dim=d_nope,
            rope_head_dim=d_rope,
            k_bit_width=k_bit_width,
            page_size=page_size,
            kv_cache=kv_cache,
            block_m=block_m,
        ), "the stream-K body does not serve this geometry or slab"
        return _mla_streamk_decode(
            q_nope,
            q_rope,
            kv_cache,
            k_centroids,
            block_table,
            seq_lens,
            scale=scale,
            page_size=page_size,
            k_bit_width=k_bit_width,
            out=out,
            ctas=num_splits,
            attn_sink=attn_sink,
            sliding_window=sliding_window,
            lse_out=lse_out,
            gqa_ratio=g,
            page_metadata=page_metadata,
            window_span=window_span,
        )
    g = int(gqa_ratio) if gqa_ratio is not None else default_mla_mtp_gqa_ratio(H, vec_size, block_m)
    assert H % g == 0, f"num_heads {H} not divisible by gqa_ratio {g}"
    tt = int(tile_tokens) if tile_tokens is not None else g

    if num_splits is None:
        msl = max_seq_len if max_seq_len is not None else _max_seq_len_bound(block_table, page_size)
        num_splits = _auto_num_splits(int(msl), N, H, _num_sms_cached(q_nope.device), groups=H // g)
    num_splits = max(1, int(num_splits))

    from tkv.kernels._turbo_attn_decode_common import prepare_attn_sink

    sink_t = prepare_attn_sink(attn_sink, H, q_nope)
    k_packed_off, k_norm_off, rope_off, k_pd = mla_slot_layout(d_nope, d_rope, k_bit_width)
    indices, indptr, lpl = page_metadata or _page_metadata(block_table, seq_lens, page_size)

    mod = _get_mla_module(
        gqa_ratio=g,
        vec_size=vec_size,
        rope_head_dim=d_rope,
        k_bit_width=k_bit_width,
        tile_tokens=tt,
        range_policy=_RANGE_SWA if sliding_window > 0 else _RANGE_FULL,
        emit_lse=lse_out is not None,
        block_m=int(block_m),
        window_span=window_span is not None,
    )
    _note_route("verify rows", "split-K", rows=block_m, heads=H, gqa=g, splits=num_splits, tile=tt)
    return mod.tq_decode_splitk_mtp_mla(
        _pack_q(q_nope, q_rope),
        kv_cache.contiguous(),
        k_centroids.contiguous().float(),
        indices,
        indptr,
        lpl,
        H // g,
        int(page_size),
        int(k_packed_off),
        int(k_norm_off),
        int(rope_off),
        int(k_pd),
        float(scale),
        int(num_splits),
        out,
        int(sliding_window),
        lse_out,
        sink_t,
        window_span,
    )


# Slot-byte helper kept for callers that size the cache from the codec.
def mla_slot_bytes(nope_head_dim: int, rope_head_dim: int, k_bit_width: int) -> int:
    """Bytes per shared-KV slot for this geometry."""
    return TkvCodec.shared_kv_slot_bytes(nope_head_dim, rope_head_dim, k_bit_width)
