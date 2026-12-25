# SPDX-License-Identifier: Apache-2.0
"Fresh-quantized int8 prefill attention for uncached K/V inputs."

from __future__ import annotations

import torch

from tkv.kernels.cuda.prefill import turbo_attn_int8 as _i8

#: The build: the pre-decoded three-stage tile with the fresh-quantized pass.
FRESH_TILE = {**{k: v for k, v in _i8.PREDEC_TILE.items() if k != "codec_only"}, "fresh": 1}
#: The build's nominal widths (its module name). The widths a call encodes
#: are runtime tables (:func:`codec_tables`), so one module serves them all.
FRESH_BITS = 8
#: The codec widths a call can take, per side independently (scalar Lloyd).
BIT_WIDTHS = (2, 3, 4, 5, 6, 7, 8)
#: The default widths, K8V8: a fresh call stores no codes, so width buys no
#: memory or bandwidth, and K4V4 measured too lossy on FLUX.3 Klein (the PR).
DEFAULT_K_BITS = DEFAULT_V_BITS = 8
#: The most keys one segment may present. The build's P is dithered, so its
#: int32 O bound charges a whole step of slack per key (``L_DOWN_FRESH`` in the
#: kernel, re-derived by tests/kernels/test_int8_prefill_accumulator_bound.py);
#: past this a call is refused by name rather than run past a proved bound.
FRESH_MAX_KEYS = 1 << 18
HEAD_DIMS = _i8.HEAD_DIMS
_ALIGN = 16
_TABLES: dict[tuple, tuple[torch.Tensor, torch.Tensor]] = {}


def codec_tables(head_dim: int, bits: int, device) -> tuple[torch.Tensor, torch.Tensor]:
    "Return codec boundary and code tables for one attention side."
    if int(bits) not in BIT_WIDTHS:
        raise ValueError(f"codec width {bits} (served: {BIT_WIDTHS})")
    key = (int(head_dim), int(bits), torch.device(device))
    hit = _TABLES.get(key)
    if hit is None:
        from tkv import compute_codebook

        cent, bnd = compute_codebook(int(bits), int(head_dim))
        c = torch.tensor(cent, dtype=torch.float32)
        b = torch.full((255,), float("inf"), dtype=torch.float32)
        b[: len(bnd)] = torch.tensor(bnd, dtype=torch.float32)
        codes = torch.zeros(256, dtype=torch.int8)
        codes[: len(cent)] = (c * (127.0 / c.abs().max())).round().clamp(-127, 127).to(torch.int8)
        hit = _TABLES[key] = (b.view(torch.int32).to(device), codes.view(torch.uint8).to(device))
    return hit


def fresh_tile(num_seqs: int) -> dict:
    """The build key a call of ``num_seqs`` sequences launches."""
    return _i8.launch_tile(FRESH_TILE, batch=int(num_seqs), ring=False)


def fresh_builds():
    "Yield the build tiles supported by fresh-quantized calls."
    for seqgrid in _i8.SERVED_GRIDS:
        yield {**FRESH_TILE, "seqgrid": seqgrid}


def fresh_module(head_dim: int, tile: dict):
    return _i8._module(int(head_dim), FRESH_BITS, FRESH_BITS, tile, k_dec=0, v_dec=0)


def bake_fresh_int8(head_dims=HEAD_DIMS) -> list:
    "Build modules used by fresh-quantized calls."
    return [fresh_module(d, tile) for d in head_dims for tile in fresh_builds()]


def _up(n: int) -> int:
    return (int(n) + _ALIGN - 1) // _ALIGN * _ALIGN


def fresh_scratch_layout(
    total_q: int, total_k: int, num_q_heads: int, num_kv_heads: int, head_dim: int, num_seqs: int
) -> dict[str, tuple[int, int]]:
    "Return aligned offsets and sizes for per-call scratch buffers."
    sizes = {
        "pd": total_k * num_kv_heads * (2 * head_dim + 12),
        "q_i8": total_q * num_q_heads * head_dim,
        "q_scale": total_q * num_q_heads * 4,
        # One V-scale max per (sequence, KV head, pre-pass z slice <= 128).
        "vmax": num_seqs * num_kv_heads * 128 * 4,
    }
    out, off = {}, 0
    for name, n in sizes.items():
        out[name] = (off, int(n))
        off = _up(off + n)
    return out


def fresh_scratch_bytes(
    total_q: int, total_k: int, num_q_heads: int, num_kv_heads: int, head_dim: int, num_seqs: int
) -> int:
    """Bytes of scratch one call needs (an arena owner reserves this)."""
    lay = fresh_scratch_layout(total_q, total_k, num_q_heads, num_kv_heads, head_dim, num_seqs)
    off, n = lay["vmax"]
    return _up(off + n)


def fresh_unsupported_reason(
    q: torch.Tensor, k: torch.Tensor, v: torch.Tensor, *, window: bool = False
) -> str | None:
    """Why a call cannot take the fresh-quantized int8 build, or None."""
    if not q.is_cuda:
        return "not a CUDA tensor"
    if q.dtype != torch.bfloat16 or k.dtype != torch.bfloat16 or v.dtype != torch.bfloat16:
        return f"dtype q/k/v {q.dtype}/{k.dtype}/{v.dtype} (bf16 only)"
    if q.dim() != 3 or k.dim() != 3 or v.shape != k.shape:
        return f"shapes q {tuple(q.shape)} k {tuple(k.shape)} v {tuple(v.shape)}"
    head_dim = int(q.shape[2])
    if head_dim not in HEAD_DIMS or int(k.shape[2]) != head_dim:
        return f"head_dim={head_dim} (only {HEAD_DIMS})"
    if int(q.shape[1]) % int(k.shape[1]):
        return f"{q.shape[1]} query heads over {k.shape[1]} KV heads"
    if window:
        return "sliding window (not served by the fresh-quantized build)"
    cap = _i8._capability(q.device)
    if not _i8.prefill_arch_supported(cap[0]):
        return _i8.prefill_arch_refusal(cap, "the fresh-quantized int8 route")
    return None


def fresh_key_refusal(max_seqlen_k: int) -> str | None:
    "Return why a key length exceeds the supported limit, or None."
    if int(max_seqlen_k) > FRESH_MAX_KEYS:
        return (
            f"a segment of {int(max_seqlen_k)} keys is past the fresh build's proved "
            f"int32 O bound ({FRESH_MAX_KEYS} keys, FRESH_MAX_KEYS)"
        )
    return None


def _heads_packed(q: torch.Tensor, k: torch.Tensor, v: torch.Tensor) -> tuple:
    "Pack Q, K, and V heads as required by the pre-pass."

    def ok(t):
        return t.stride(2) == 1 and t.stride(1) == t.shape[2]

    q = q if ok(q) else q.contiguous()
    if not (ok(k) and v.stride() == k.stride()):
        k, v = k.contiguous(), v.contiguous()
    return q, k, v


def _prologue_args(qk_norm, rope, device) -> tuple:
    """The binding's ``norm_q, norm_k, norm_eps, rope_cos, rope_sin``."""
    nq = nk = cos = sin = None
    eps = 0.0
    if qk_norm is not None:
        nq, nk, eps = qk_norm
        nq = nq.to(device=device, dtype=torch.float32).contiguous()
        nk = nk.to(device=device, dtype=torch.float32).contiguous()
    if rope is not None:
        cos, sin = rope
        if cos.dtype != torch.float32 or sin.dtype != torch.float32 or cos.stride() != sin.stride():
            raise ValueError("rope tables must be fp32 (tokens, D) of one layout")
    return nq, nk, float(eps), cos, sin


def check_fresh_out(out: torch.Tensor, shape: tuple) -> None:
    "Validate that the output shape and layout are supported."
    t, h, d = shape
    if tuple(out.shape) != tuple(shape) or out.dtype != torch.bfloat16:
        raise ValueError(f"out must be {tuple(shape)} bf16, got {tuple(out.shape)} {out.dtype}")
    if out.stride(2) != 1 or out.stride(1) != d or (t > 1 and out.stride(0) < h * d):
        raise ValueError(
            f"out needs heads packed at any token stride, got strides {tuple(out.stride())}"
        )


_PLACEHOLDERS: dict[torch.device, tuple] = {}


def _placeholders(device: torch.device) -> tuple:
    "Return placeholder cache and table arguments for the fresh build."
    hit = _PLACEHOLDERS.get(device)
    if hit is None:
        u8 = torch.empty(0, dtype=torch.uint8, device=device)
        i32 = torch.empty(0, dtype=torch.int32, device=device)
        hit = _PLACEHOLDERS[device] = (u8.view(0, 1, 1), i32.view(0, 1), u8, i32)
    return hit


def turbo_attn_int8_fresh_varlen(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    cu_seqlens_q: torch.Tensor,
    cu_seqlens_k: torch.Tensor,
    *,
    max_seqlen_k: int,
    causal: bool = False,
    softmax_scale: float | None = None,
    out: torch.Tensor | None = None,
    scratch: torch.Tensor | None = None,
    lse_out: torch.Tensor | None = None,
    k_bits: int = DEFAULT_K_BITS,
    v_bits: int = DEFAULT_V_BITS,
    smooth_k: bool = True,
    qk_norm: tuple[torch.Tensor, torch.Tensor, float] | None = None,
    rope: tuple[torch.Tensor, torch.Tensor] | None = None,
) -> torch.Tensor:
    "Compute attention over packed variable-length segments with K/V quantized on the fly. Supports optional causal masking, smoothing, QK normalization, and RoPE."
    total_q, num_q_heads, head_dim = q.shape
    total_k, num_kv_heads = int(k.shape[0]), int(k.shape[1])
    num_seqs = int(cu_seqlens_q.shape[0]) - 1
    refusal = fresh_key_refusal(max_seqlen_k)
    if refusal is not None:
        raise ValueError(refusal)
    if softmax_scale is None:
        softmax_scale = head_dim**-0.5
    q, k, v = _heads_packed(q, k, v)
    if out is None:
        out = torch.empty_like(q)
    else:
        check_fresh_out(out, tuple(q.shape))
    lay = fresh_scratch_layout(total_q, total_k, num_q_heads, num_kv_heads, head_dim, num_seqs)
    need = fresh_scratch_bytes(total_q, total_k, num_q_heads, num_kv_heads, head_dim, num_seqs)
    if scratch is None:
        scratch = torch.empty(need, dtype=torch.uint8, device=q.device)
    elif scratch.dtype != torch.uint8 or scratch.numel() < need or not scratch.is_contiguous():
        raise ValueError(f"scratch must be contiguous uint8 of >= {need} bytes")

    def carve(name, dtype, shape):
        off, n = lay[name]
        return scratch[off : off + n].view(dtype).view(shape)

    pd = carve("pd", torch.uint8, (-1,))
    vmax = carve("vmax", torch.float32, (num_seqs, num_kv_heads, 128))
    q_i8 = carve("q_i8", torch.int8, tuple(q.shape))
    q_scale = carve("q_scale", torch.float32, (total_q, num_q_heads))
    kv_ph, bt_ph, _, _ = _placeholders(q.device)
    k_bnd, k_codes = codec_tables(head_dim, k_bits, q.device)
    v_bnd, v_codes = codec_tables(head_dim, v_bits, q.device)
    mod = fresh_module(head_dim, fresh_tile(num_seqs))
    mod.ni8_prefill_forward(
        q, q_i8, q_scale, kv_ph, bt_ph, cu_seqlens_q, cu_seqlens_k,
        # k_unit (unread by a fresh build) carries the K smoothing switch.
        k_codes, v_codes, k_bnd, v_bnd, 1.0 if smooth_k else 0.0, 1.0, vmax,
        k, v, None, None, out, lse_out, num_kv_heads,
        0, 0, 0, 0, float(softmax_scale), bool(causal), -1, -1, None, None,
        1, None, None, None, None, int(max_seqlen_k), pd, False,
        0, 0, 0, 7, None, None, None, 0, 1, None, 0.0, None, None, None,
        *_prologue_args(qk_norm, rope, q.device),
        0,
        0,
        None,
        0,
    )  # fmt: skip
    return out
