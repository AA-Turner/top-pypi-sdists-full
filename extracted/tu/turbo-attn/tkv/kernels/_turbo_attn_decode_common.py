# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Shared validation and preparation helpers for decode entry points."

from __future__ import annotations

import struct

import torch

from tkv.core import EXACT_HEAD_DIMS, is_exact_head, lane_dim, padded_dim

#: head_dims with a correct vec-dequant unpack branch. The vectorised
#: decode dequant (``tq_unpack_vec<BW,VEC>`` in ``_turbo_attn_decode_core.cuh``)
#: only implements VEC ∈ {2,4,8,16}, i.e. head_dim = 32*VEC ∈
#: {64,128,256,512}. Every other VEC falls through to the VEC==16 branch
#: (a 16-byte read) — a silent over-read for a 1..6-element group
#: (head_dim 32→VEC 1, 96→3, 160→5, 192→6). An exact head
#: (``tkv.core.EXACT_HEAD_DIMS``) runs at the VEC of its lane width
#: (``tkv.core.lane_dim``) with the lanes past it reading nothing. See
#: ``resolve_vec_size``.
_SUPPORTED_HEAD_DIMS: tuple[int, ...] = tuple(sorted((64, 128, 256, 512, *EXACT_HEAD_DIMS)))


def resolve_vec_size(head_dim: int, fn_name: str) -> int:
    "Compute and validate the decode vector size for a head dimension."
    if head_dim not in _SUPPORTED_HEAD_DIMS:
        raise ValueError(
            f"{fn_name}: unsupported head_dim={head_dim}. The vec-dequant "
            f"unpack (tq_unpack_vec<BW,VEC>) only implements VEC in "
            f"{{2,4,8,16}} (head_dim in {_SUPPORTED_HEAD_DIMS}); any other "
            f"head_dim falls through to the VEC==16 branch and would issue "
            f"a 16-byte over-read for a {head_dim // 32}-element group."
        )
    return lane_dim(head_dim) // 32


def codec_decode_shape(head_dim: int) -> tuple[int, int | None]:
    "Return the codec decode vector size and logical head dimension."
    logical = padded_dim(head_dim) if is_exact_head(head_dim) else None
    return lane_dim(head_dim) // 32, logical


def resolve_bypass_vec_size(head_dim: int, fn_name: str) -> int:
    "Return the vector size for an exact-width raw KV head."
    if head_dim <= 0:
        raise ValueError(f"{fn_name}: head_dim must be positive, got {head_dim}")
    return (head_dim + 31) // 32


#: Widths whose per-lane slice stride equals the container the decode
#: dequant reads (``BW*VEC/8``), so the container load can be typed.
#: Mirrors ``tq_raw_cont_aligned`` in ``_turbo_attn_decode_core.cuh`` and
#: ``codec_layout.BYTE_ALIGNED_BWS``.
_TYPED_LOAD_BWS: tuple[int, ...] = (2, 4, 8)

_ALIGN_CHECK_SEEN: set[tuple] = set()


def _alignment_floor(*values: int) -> int:
    """Largest power of two (<= 16) dividing every value."""
    align = 16
    while align > 1 and any(v % align for v in values):
        align //= 2
    return align


def require_codec_load_alignment(
    *,
    cache_ptr: int,
    page_stride: int,
    token_stride: int,
    packed_off: int,
    packed_dim: int,
    bit_width: int,
    vec_size: int,
    side: str,
    fn_name: str,
) -> None:
    "Validate alignment required for codec decode loads."
    if bit_width not in _TYPED_LOAD_BWS:
        return
    need = (vec_size * bit_width) // 8
    key = (cache_ptr, page_stride, token_stride, packed_off, packed_dim, need)
    if key in _ALIGN_CHECK_SEEN:
        return
    have = _alignment_floor(cache_ptr, page_stride, token_stride, packed_off, packed_dim)
    if have < need:
        raise ValueError(
            f"{fn_name}: {side} slot layout is {have}-byte aligned but the "
            f"decode dequant issues {need}-byte typed loads (bw={bit_width}, "
            f"vec={vec_size}). cache_ptr%{need}={cache_ptr % need}, "
            f"page_stride={page_stride}, token_stride={token_stride}, "
            f"packed_off={packed_off}, packed_dim={packed_dim}. Fix the slot "
            f"layout — a misaligned typed load is undefined behaviour and the "
            f"alignment-free fallback costs one 32 B sector per byte."
        )
    _ALIGN_CHECK_SEEN.add(key)


def resolve_widths(
    bit_width: int,
    k_bit_width: int | None,
    v_bit_width: int | None,
    packed_dim: int,
    k_packed_dim: int | None,
    v_packed_dim: int | None,
) -> tuple[int, int, int, int]:
    "Resolve K/V bit widths and packed dimensions."
    k_bw = k_bit_width if k_bit_width is not None else bit_width
    v_bw = v_bit_width if v_bit_width is not None else bit_width
    k_pd = k_packed_dim if k_packed_dim is not None else packed_dim
    v_pd = v_packed_dim if v_packed_dim is not None else packed_dim
    assert k_pd > 0 and v_pd > 0, "k_packed_dim/v_packed_dim required"
    return k_bw, v_bw, k_pd, v_pd


def validate_lse_out(
    lse_out: torch.Tensor | None,
    expected_shape: tuple[int, ...],
) -> bool:
    "Validate an optional LSE output buffer."
    if lse_out is None:
        return False
    assert lse_out.dtype == torch.float32, f"lse_out must be fp32, got {lse_out.dtype}"
    assert tuple(lse_out.shape) == tuple(expected_shape), (
        f"lse_out shape {tuple(lse_out.shape)} != expected {tuple(expected_shape)}"
    )
    return True


def prepare_attn_sink(
    attn_sink: torch.Tensor | None,
    num_qo_heads: int,
    q: torch.Tensor,
    *,
    num_tokens: int | None = None,
) -> torch.Tensor | None:
    """Validate and normalize an optional attention sink.

    ``[Hq]`` is the static per-head sink. ``[T, Hq]`` is the per-token sink,
    accepted only by a caller that passes ``num_tokens`` (its query-token
    count, in the packed order of ``q``); any other caller is refused by name.
    """
    if attn_sink is None:
        return None
    if attn_sink.dim() == 2:
        if num_tokens is None:
            raise NotImplementedError(
                f"attn_sink shape {tuple(attn_sink.shape)}: this entry point takes the "
                f"per-head sink (num_qo_heads,) = ({num_qo_heads},) only"
            )
        if tuple(attn_sink.shape) != (num_tokens, num_qo_heads):
            raise ValueError(
                f"attn_sink shape {tuple(attn_sink.shape)} != (num_tokens, num_qo_heads) = "
                f"({num_tokens}, {num_qo_heads})"
            )
    elif tuple(attn_sink.shape) != (num_qo_heads,):
        raise ValueError(
            f"attn_sink shape {tuple(attn_sink.shape)} != (num_qo_heads,) = ({num_qo_heads},)"
            + (
                ""
                if num_tokens is None
                else f" or (num_tokens, num_qo_heads) = ({num_tokens}, {num_qo_heads})"
            )
        )
    return attn_sink.detach().to(dtype=torch.float32, device=q.device).contiguous()


def validate_softcap(softcap: float, fn_name: str) -> float:
    """The attention logit soft-cap as a float: ``0.0`` is off, a positive value is the cap."""
    cap = float(softcap or 0.0)
    if not cap >= 0.0 or cap != cap or cap == float("inf"):
        raise ValueError(
            f"{fn_name}: softcap must be a finite value >= 0 (0 = off), got {softcap!r}"
        )
    return cap


def prepare_alibi_slopes(
    alibi_slopes: torch.Tensor | None,
    num_qo_heads: int,
    q: torch.Tensor,
) -> torch.Tensor | None:
    "Validate and normalize optional per-head ALiBi slopes."
    if alibi_slopes is None:
        return None
    if tuple(alibi_slopes.shape) != (num_qo_heads,):
        raise ValueError(
            f"alibi_slopes shape {tuple(alibi_slopes.shape)} != (num_qo_heads,) = ({num_qo_heads},)"
        )
    return alibi_slopes.detach().to(dtype=torch.float32, device=q.device).contiguous()


def score_mod_cap_tag(softcap: float) -> str:
    "Return the module-name tag for a softcap value."
    return f"{struct.unpack('<I', struct.pack('<f', float(softcap)))[0]:08x}"


def score_mod_tag(softcap: float, alibi: bool, relbias: int = 0) -> str:
    """Module-name suffix of a soft-capped / ALiBi / relative-bias build; empty for a plain build.

    ``relbias``: 0 none, 1 the factors and a table, 2 the per-distance logits (a build of its own).
    """
    return (
        (f"_sc{score_mod_cap_tag(softcap)}" if softcap else "")
        + ("_al1" if alibi else "")
        + ("_rb2" if int(relbias) == 2 else "_rb1" if relbias else "")
    )


def score_mod_defines(softcap: float, alibi: bool, relbias: int = 0) -> dict:
    "Return compile-time defines for softcap, ALiBi and relative-bias options (``relbias`` as in score_mod_tag)."
    defines: dict = {}
    if softcap:
        defines["TQ_SOFTCAP"] = f"{float(softcap)!r}f"
    if alibi:
        defines["TQ_ALIBI"] = 1
    if relbias:
        defines["TQ_RELBIAS"] = 1
    if int(relbias) == 2:
        defines["TQ_RB_LOGITS"] = 1
    return defines


def with_alibi_param(cpp_header: str, alibi: bool) -> str:
    """A host-wrapper header with the ALiBi slopes as every declaration's last parameter."""
    if not alibi:
        return cpp_header
    return cpp_header.replace(");", ",\n    c10::optional<torch::Tensor> alibi_slopes_opt);")


def with_score_mod_params(cpp_header: str, alibi: bool, relbias: bool) -> str:
    """A host-wrapper header with the build's score-mod tensors as every declaration's last
    parameters: the ALiBi slopes, or the relative bias' factors and table."""
    if "_turbo_attn_decode_inproc_shim.h" in cpp_header:
        define = (
            "#define TQ_INPROC_RELBIAS 1\n"
            if relbias
            else ("#define TQ_INPROC_ALIBI 1\n" if alibi else "")
        )
        return cpp_header.replace(
            '#include "_turbo_attn_decode_inproc_shim.h"',
            define + '#include "_turbo_attn_decode_inproc_shim.h"',
        )
    if relbias:
        return cpp_header.replace(
            ");",
            ",\n    c10::optional<torch::Tensor> rel_bias_r_opt,"
            "\n    c10::optional<torch::Tensor> rel_bias_p_opt,"
            "\n    c10::optional<torch::Tensor> rot_opt,"
            "\n    c10::optional<torch::Tensor> gate_opt);",
        )
    return with_alibi_param(cpp_header, alibi)


def prepare_q_prescale(
    q_prescale: torch.Tensor | None,
    head_dim: int,
    fuse_q_rot: bool,
    fn_name: str,
) -> torch.Tensor | None:
    "Validate and normalize the fused-Q-rotation prescale tensor."
    if not fuse_q_rot:
        return None
    if q_prescale is None:
        raise ValueError(
            f"{fn_name}: fuse_q_rot=True requires the q_prescale kwarg "
            f"(per-layer scale*s_k, fp32, length head_dim)."
        )
    prescale_t = q_prescale.contiguous()
    if prescale_t.dtype != torch.float32:
        prescale_t = prescale_t.to(torch.float32)
    if prescale_t.dim() != 1:
        raise ValueError(f"q_prescale must be 1D, got shape {tuple(prescale_t.shape)}")
    if int(prescale_t.shape[0]) < int(head_dim):
        raise ValueError(f"q_prescale length {prescale_t.shape[0]} < head_dim {head_dim}")
    return prescale_t
