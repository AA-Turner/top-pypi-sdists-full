# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Tests int8 prefill route capabilities and numerical behavior."

from __future__ import annotations

import contextlib
import importlib
import math
import os
from dataclasses import dataclass, field

import pytest
import torch

pytestmark = pytest.mark.gpu

requires_gpu = pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA required")

# ── the served cell ──────────────────────────────────────────────────
H_Q, H_KV, D = 24, 4, 256
PAGE = 16
K_BW = V_BW = 4
SCALE = 1.0 / math.sqrt(D)

#: The route's published promise: what int8 Q·K^T may add, as a fraction
#: of a cell's own codec floor and in absolute rel-L2. Both are ceilings
#: on any tolerance in this file; neither is ever raised to make a cell
#: pass. ``ROUTE_ABS_CAP`` is phase-1's all-fresh-2k figure, the loosest
#: regime the design claims.
FLOOR_FRACTION = 0.30
ROUTE_ABS_CAP = 0.0071

#: Regression guard, tighter than the promise: what the kernel is
#: measured to add on THIS file's cells. Every cell prints its own
#: ``added`` (grep ``[int8qk]`` in a plain run), and they are flat across
#: loader, context, mask, split count and batch — the quantiser sets the
#: error, not the shape. So a cell that drifts is a defect in one shape's
#: int8 path long before it reaches the published cap, and this is the
#: bound that would catch it. Widening it means reading that matrix
#: again, not editing the number: the margin it carries over the widest
#: cell is deliberate and small.
MEASURED_CAP = 0.0050

#: The P·V half is a SECOND int8 contraction with its own quantiser, so
#: it has its own measured guard. It sits close under the published cap:
#: turning it on spends most of the route's whole error allowance, which
#: is a fact about the axis and not a reason to widen anything.
MEASURED_CAP_PV = 0.0068

#: The s8 fresh diagonal's own published cap (TKV_PREFILL_INT8_FRESH_S8), for
#: the cells whose served launch takes it: a fresh chunk, one sequence, one
#: caller split -- the launch ``served_tile`` gives the pre-decoded build. The
#: chunk's keys then pay the whole int8 arithmetic too (s8 K/V, int8 Q, u8 P),
#: and the chunk carries most of a row's mass, so the route's per-call addition
#: rises: measured widest 0.00868 on the all-fresh 2k cell, 0.0073-0.0083 with a
#: cached prefix. Re-published by the owner (2026-09-25) when the diagonal moved
#: onto the s8 atom, on the model-level measurement rather than this proxy: an
#: 8-bit diagonal through the int8 kernel is tied with the bf16 one on the
#: forced-decode paired TVD (docs/records/
#: fresh-diagonal-s8.md). Every other cell keeps ROUTE_ABS_CAP. Like it, this is
#: never raised to make a cell pass; the margin over the widest cell is small.
FRESH_S8_ABS_CAP = 0.0090


@dataclass(frozen=True)
class Route:
    "Describes an int8 prefill route and its validation settings."

    name: str
    env: str
    attr: str
    label: str
    entry: tuple[str, str] | None = None
    #: The route's int8 P·V half is unconditional, not a second flag. Its
    #: cells are then budgeted like a P·V cell of a route that has the
    #: flag: what is being compared is what the kernel COMPUTES, and a
    #: route that always does the second contraction always pays for it.
    pv_always: bool = False
    #: The route leaves the fresh diagonal in bf16 (it composes an int8
    #: launch over the cached prefix with a bf16 one over the chunk). A
    #: route that does NOT is free to quantise the fresh rows, so an
    #: all-fresh chunk is a numerics cell for it and an inertness cell for
    #: the composing one. Which it is, is the route's design, not this
    #: file's expectation.
    fresh_is_bf16: bool = True
    #: Guard on what this route adds, replacing the file's own when the
    #: route's quantiser is a different one. None = use the file's.
    measured_cap: float | None = None
    #: Whether the route is ON without an env var. A route ships off until a
    #: served A/B says otherwise; the one that has shipped keeps the same
    #: guarantees, with its env var reading as the kill switch.
    default_on: bool = False


#: The int8 prefill routes this file validates. One entry per kernel that
#: implements the contract above; the cells are the same for all of them.
#: (The same fields live in ``tests/test_turbo_attn_int8_flag.py``. There is no
#: import path between a test beside the kernel and a test under ``tests/`` — so
#: the descriptor is repeated.)
ROUTES: tuple[Route, ...] = (
    # The turbo_attn_int8 kernel serves the whole chunk itself — cached
    # prefix and fresh diagonal alike — with int8 P·V always on. Its guard
    # is the PUBLISHED cap rather than something under it: measured, it
    # reaches 0.0068 at 64k, so there is no headroom left to set a tighter
    # one without failing a kernel that meets the specification.
    Route(
        "turbo_attn_int8",
        "TKV_PREFILL_INT8",
        "prefill_int8",
        "turbo_attn_int8",
        entry=(
            "tkv.kernels.cuda.prefill.turbo_attn_int8",
            "turbo_attn_int8_paged_varlen",
        ),
        pv_always=True,
        fresh_is_bf16=False,
        measured_cap=ROUTE_ABS_CAP,
        # Ships ON (served A/B, arbi-serve #2042), and stays on: the route's
        # fidelity cost is real and now measured -- +0.0031 nats on the 0.8B
        # ladder, see docs/records/
        # served-ladder-attribution.md -- and is retained deliberately for the
        # throughput. TKV_PREFILL_INT8=0 buys it back. Pinned here in BOTH
        # directions because this default moved once with its fidelity
        # consequence invisible, which is what that record is about.
        default_on=True,
    ),
)


@contextlib.contextmanager
def _entry_counter(route: Route):
    "Count calls to the route entry point during the block."
    if route.entry is None:
        yield None
        return
    mod_name, fn_name = route.entry
    try:
        mod = importlib.import_module(mod_name)
    except ImportError:  # route not on this tree
        yield None
        return
    original = getattr(mod, fn_name)
    calls = [0]

    def counted(*a, **kw):
        calls[0] += 1
        return original(*a, **kw)

    setattr(mod, fn_name, counted)
    try:
        yield calls
    finally:
        setattr(mod, fn_name, original)


def _selected_routes() -> tuple[Route, ...]:
    "Select routes for validation, optionally filtered by environment variable."
    want = os.environ.get("INT8_VALIDATION_ROUTE", "").strip()
    if not want:
        return ROUTES
    names = [n.strip() for n in want.split(",") if n.strip()]
    known = {r.name: r for r in ROUTES}
    unknown = [n for n in names if n not in known]
    if unknown:
        raise ValueError(
            f"INT8_VALIDATION_ROUTE names unknown route(s) {unknown}; know {list(known)}"
        )
    return tuple(known[n] for n in names)


def _dispatch():
    return pytest.importorskip(
        "tkv.kernels.cuda.prefill.turbo_prefill_dispatch",
        reason="requires nvidia-cutlass-dsl",
    )


def _route_absent_reason(route: Route) -> str | None:
    """Why ``route`` cannot be exercised, or None when it can."""
    from tkv.config import TKV_FLAGS, tkv_flags

    if route.attr not in TKV_FLAGS:
        return (
            f"{route.env} is not in the tkv.config registry yet — the "
            f"{route.name} prefill route has not landed on this tree"
        )
    if not hasattr(tkv_flags(), route.attr):
        return f"tkv.config.TkvFlags carries no {route.attr} field"
    return None


def _dispatcher_resolution(dispatch, route: Route):
    "Return the dispatcher's resolved route flag, if available."
    for name in (f"_resolve_{route.name}", f"_resolve_{route.attr}"):
        fn = getattr(dispatch, name, None)
        if callable(fn):
            return bool(fn())
    return None


def _set_route(monkeypatch, route: Route, on: bool) -> None:
    "Set the route flag and refresh the dispatcher environment cache."
    dispatch = _dispatch()
    for other in ROUTES:
        monkeypatch.setenv(other.env, "1" if (other is route and on) else "0")
    dispatch.refresh_env_cache()
    got = _dispatcher_resolution(dispatch, route)
    assert got is None or got is on, (
        f"{route.env}={'1' if on else '0'} did not reach the dispatcher: it still "
        f"resolves {got!r}. An A/B on an env var that reached nothing measures "
        "one arm twice."
    )


# ── codecs: quantise → cache bytes → exact dequant ───────────────────


def _scalar_table(device, bw: int = K_BW) -> torch.Tensor:
    "Return the scalar quantization table for the requested width."
    if bw == 4:
        from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT

        return KCENT.to(device).float()
    from tkv._codebooks import get_codebook

    return get_codebook(bw).to(device).float()


def _vq2_table(device, bw: int = K_BW) -> torch.Tensor:
    "Build the pair table addressed by vq2 indices."
    s = _scalar_table(device, bw)
    n = s.numel()
    return torch.stack((s.repeat_interleave(n), s.repeat(n)), dim=1)


def _compress(x: torch.Tensor, *, vq: bool, table: torch.Tensor, bw: int = K_BW):
    "Quantize and pack tensor values, returning packed indices and row norms."
    from tkv.core import pack_indices

    xf = x.float()
    norms = xf.pow(2).mean(dim=-1).sqrt()
    xn = xf / norms.clamp(min=1e-6).unsqueeze(-1)
    # The vq2 table is the outer product of the scalar one, so the pair
    # search factorises into two independent scalar searches.
    cents = _scalar_table(x.device, bw) if vq else table
    # Nearest centroid by decision boundary (the midpoints of the sorted
    # table), not by an (S, H, D, 2**bw) distance tensor — at 8 bits that
    # tensor is 16 GiB for one 16k cell.
    order = torch.argsort(cents)
    srt = cents[order]
    mids = (srt[1:] + srt[:-1]) / 2
    idx = order[torch.bucketize(xn.contiguous(), mids)]
    if vq:
        # Pair index ``lo * n + hi`` = the two adjacent ``bw``-bit fields of
        # the tkv bit stream, low field first (tkv.core's vq2 contract):
        # the low field carries ``hi``, the high field ``lo``.
        lo, hi = idx[..., 0::2], idx[..., 1::2]
        fields = torch.stack((hi, lo), dim=-1).reshape(idx.shape)
    else:
        fields = idx
    packed = pack_indices(fields.to(torch.int32), bit_width=bw, head_dim=fields.shape[-1])
    return packed.contiguous(), norms.contiguous()


def _dequant(
    packed: torch.Tensor, norms: torch.Tensor, *, vq: bool, table: torch.Tensor, bw: int = K_BW
):

    from tkv.core import unpack_indices

    fields = unpack_indices(packed, bit_width=bw, head_dim=D).long()
    if vq:
        p = fields[..., 0::2] | (fields[..., 1::2] << bw)
        out = table[p].reshape(*packed.shape[:-1], -1)  # (S, H, D//2, 2) -> (S, H, D)
    else:
        out = table[fields]
    return (out * norms.unsqueeze(-1)).to(torch.bfloat16).contiguous()


# ── one cell's tensors ───────────────────────────────────────────────


@dataclass
class Cell:
    label: str
    loader: str  # scalar | vq2 | hybrid | bypass
    s_kv: int
    s_q: int
    batch: int = 1
    causal: bool = True
    window: int | None = None
    num_splits: int = 1
    lse: bool = False
    ancestor: bool = False
    fresh_frac: float = 0.0
    #: codec bit width per side (the served allocation varies per layer)
    k_bw: int = K_BW
    v_bw: int = V_BW
    #: filled in by the runner, reported on failure
    stats: dict = field(default_factory=dict)

    @property
    def covered_by_route(self) -> bool:
        "Whether the route covers this cell."
        return self.loader != "bypass"

    @property
    def has_int8_work(self) -> bool:
        "Whether any KV positions in the cell use int8."
        return self.covered_by_route


def _build(cell: Cell, device):
    "Build codec cache data, query tensors, and reference inputs."
    from tkv.core import packed_dim
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    torch.manual_seed(20260905 + cell.s_kv + cell.batch + 97 * (cell.k_bw * 8 + cell.v_bw))
    vq = cell.loader == "vq2"
    k_table = _vq2_table(device, cell.k_bw) if vq else _scalar_table(device, cell.k_bw)
    v_table = _vq2_table(device, cell.v_bw) if vq else _scalar_table(device, cell.v_bw)
    k_pd, v_pd = packed_dim(cell.k_bw, D), packed_dim(cell.v_bw, D)
    lay = fused_cs_layout(H_KV, k_pd, v_pd, page_size=1)
    per_seq_pages = (cell.s_kv + PAGE - 1) // PAGE
    total_pages = per_seq_pages * cell.batch + 4
    cache = torch.zeros(total_pages, PAGE, lay["total_bytes"], device=device, dtype=torch.uint8)
    # Round-robin the pages so no sequence gets a contiguous run: the
    # gather is part of what the route has to keep correct.
    perm = torch.randperm(total_pages, generator=torch.Generator().manual_seed(17)).tolist()
    block_table = torch.zeros(cell.batch, per_seq_pages, device=device, dtype=torch.int32)
    k_orig, v_orig, k_seen, v_seen = [], [], [], []
    cursor = 0
    cached = cell.s_kv - cell.s_q if cell.fresh_frac else cell.s_kv
    for b in range(cell.batch):
        pages = perm[cursor : cursor + per_seq_pages]
        cursor += per_seq_pages
        block_table[b] = torch.tensor(pages, device=device, dtype=torch.int32)
        k = torch.randn(cell.s_kv, H_KV, D, device=device, dtype=torch.bfloat16) * 0.5
        v = torch.randn(cell.s_kv, H_KV, D, device=device, dtype=torch.bfloat16) * 0.5
        kp, kn = _compress(k, vq=vq, table=k_table, bw=cell.k_bw)
        vp, vn = _compress(v, vq=vq, table=v_table, bw=cell.v_bw)
        idx = torch.arange(cell.s_kv, device=device)
        slot = (torch.tensor(pages, device=device)[idx // PAGE] * PAGE + (idx % PAGE)).long()
        flat = cache.view(-1, cache.shape[-1])
        flat[slot, : H_KV * k_pd] = kp.reshape(cell.s_kv, -1)
        flat[slot, lay["k_norm_off"] : lay["k_norm_off"] + H_KV * 2] = (
            kn.to(torch.bfloat16).view(torch.uint8).reshape(cell.s_kv, -1)
        )
        flat[slot, lay["v_packed_off"] : lay["v_packed_off"] + H_KV * v_pd] = vp.reshape(
            cell.s_kv, -1
        )
        flat[slot, lay["v_norm_off"] : lay["v_norm_off"] + H_KV * 2] = (
            vn.to(torch.bfloat16).view(torch.uint8).reshape(cell.s_kv, -1)
        )
        k_orig.append(k)
        v_orig.append(v)
        # What the kernel can actually see: dequantised past, and for the
        # hybrid route the fresh chunk exactly as handed in.
        kd = _dequant(kp, kn.to(torch.bfloat16).float(), vq=vq, table=k_table, bw=cell.k_bw)
        vd = _dequant(vp, vn.to(torch.bfloat16).float(), vq=vq, table=v_table, bw=cell.v_bw)
        if cell.fresh_frac:
            kd = torch.cat((kd[:cached], k[cached:]), 0)
            vd = torch.cat((vd[:cached], v[cached:]), 0)
        k_seen.append(kd)
        v_seen.append(vd)
    q = torch.randn(cell.batch * cell.s_q, H_Q, D, device=device, dtype=torch.bfloat16) * 0.5
    return dict(
        q=q,
        cache=cache,
        block_table=block_table,
        seq_lens=torch.full((cell.batch,), cell.s_kv, device=device, dtype=torch.int32),
        cu_q=torch.arange(
            0, (cell.batch + 1) * cell.s_q, cell.s_q, device=device, dtype=torch.int32
        ),
        k_table=k_table.reshape(-1).contiguous(),
        v_table=v_table.reshape(-1).contiguous(),
        vq=vq,
        k_orig=k_orig,
        v_orig=v_orig,
        k_seen=k_seen,
        v_seen=v_seen,
        cached=cached,
        k_pd=k_pd,
        v_pd=v_pd,
    )


def _bypass_build(cell: Cell, device):
    """bf16 bypass: no codec, so the paged K/V IS the ground truth up to
    the kernel's own bf16→fp32 accumulation."""
    torch.manual_seed(20260905 + cell.s_kv)
    per_seq_pages = (cell.s_kv + PAGE - 1) // PAGE
    npage = per_seq_pages * cell.batch
    k = torch.randn(npage, PAGE, H_KV, D, device=device, dtype=torch.bfloat16) * 0.5
    v = torch.randn_like(k)
    table = torch.arange(npage, device=device, dtype=torch.int32).reshape(cell.batch, -1)
    q = torch.randn(cell.batch * cell.s_q, H_Q, D, device=device, dtype=torch.bfloat16) * 0.5
    flat_k = k.reshape(npage * PAGE, H_KV, D)
    flat_v = v.reshape(npage * PAGE, H_KV, D)
    tok = torch.arange(cell.s_kv, device=device)
    seen_k, seen_v = [], []
    for b in range(cell.batch):
        rows = (table[b].long()[tok // PAGE] * PAGE + (tok % PAGE)).long()
        seen_k.append(flat_k[rows])
        seen_v.append(flat_v[rows])
    return dict(
        q=q,
        k=k,
        v=v,
        block_table=table,
        cu_q=torch.arange(
            0, (cell.batch + 1) * cell.s_q, cell.s_q, device=device, dtype=torch.int32
        ),
        cu_k=torch.arange(
            0, (cell.batch + 1) * cell.s_kv, cell.s_kv, device=device, dtype=torch.int32
        ),
        k_orig=seen_k,
        v_orig=seen_v,
        k_seen=seen_k,
        v_seen=seen_v,
    )


# ── fp32 ground truth ────────────────────────────────────────────────


def _visible(cell: Cell, s: int, e: int, off: int, device, ancestor=None) -> torch.Tensor:
    """(m, S_kv) additive mask for query rows ``[s, e)`` of one sequence."""
    j = torch.arange(cell.s_kv, device=device)[None, :]
    i = torch.arange(s, e, device=device)[:, None] + off
    ok = torch.ones_like(j.expand(e - s, -1), dtype=torch.bool)
    if cell.causal:
        ok &= j <= i
    if cell.window:
        ok &= j > i - cell.window
    if ancestor is not None:
        trailing = j - (cell.s_kv - cell.s_q)
        local = trailing.clamp(min=0)
        keep = ancestor[torch.arange(s, e, device=device)[:, None], local].bool()
        ok &= torch.where(trailing >= 0, keep, torch.ones_like(keep))
    return torch.where(ok, 0.0, float("-inf"))


def _reference(cell: Cell, k, v, q_seq, device, ancestor=None, q_block=128):
    """fp32 attention of one sequence's query rows over ``k``/``v``."""
    rep = H_Q // H_KV
    kf = k.float().transpose(0, 1).repeat_interleave(rep, dim=0)
    vf = v.float().transpose(0, 1).repeat_interleave(rep, dim=0)
    off = cell.s_kv - cell.s_q
    out = torch.empty(cell.s_q, H_Q, D, dtype=torch.float32, device=device)
    lse = torch.empty(cell.s_q, H_Q, dtype=torch.float32, device=device)
    for s in range(0, cell.s_q, q_block):
        e = min(s + q_block, cell.s_q)
        qb = q_seq[s:e].float().transpose(0, 1)  # (H_q, m, D)
        mask = _visible(cell, s, e, off, device, ancestor)
        scores = torch.matmul(qb, kf.transpose(1, 2)) * SCALE + mask
        out[s:e] = torch.softmax(scores, dim=-1).matmul(vf).transpose(0, 1)
        lse[s:e] = torch.logsumexp(scores, dim=-1).transpose(0, 1)
        del scores
    return out, lse


def _takes_fresh_s8(cell: Cell) -> bool:
    "Whether the cell uses the s8 fresh-diagonal launch."
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags

    return (
        bool(cell.fresh_frac)
        and cell.batch == 1
        and cell.num_splits == 1
        and bool(launch_flags().prefill_int8_fresh_s8)
    )


def _budget(
    floor: float, *, pv: bool = False, route: Route | None = None, fresh_s8: bool = False
) -> float:
    "Return the error tolerance for a cell and route."
    cap = FRESH_S8_ABS_CAP if fresh_s8 else ROUTE_ABS_CAP
    guard = MEASURED_CAP_PV if pv else MEASURED_CAP
    if route is not None and route.measured_cap is not None:
        guard = route.measured_cap
    if fresh_s8:
        guard = max(guard, cap)  # the s8 diagonal's cap IS its guard (see FRESH_S8_ABS_CAP)
    return min(guard, cap, max(FLOOR_FRACTION * floor, cap))


def _rel_l2(out: torch.Tensor, ref: torch.Tensor) -> float:
    """Mean per-(token, head) relative L2 — the phase-1 statistic."""
    o, r = out.float(), ref.float()
    return ((o - r).norm(dim=-1) / r.norm(dim=-1).clamp_min(1e-30)).mean().item()


# ── driving one cell ─────────────────────────────────────────────────


def _ancestor_mask(m: int, device) -> torch.Tensor:
    "Build an ancestor mask with two branches sharing the root."
    mask = torch.zeros(m, m, dtype=torch.int32, device=device)
    mask[:, 0] = 1
    half = (m - 1) // 2
    for i in range(1, m):
        branch = 0 if i - 1 < half else 1
        for j in range(1, i + 1):
            if (0 if j - 1 < half else 1) == branch:
                mask[i, j] = 1
    return mask


def _call(cell: Cell, built, device, ancestor=None):
    lse_out = (
        torch.zeros(cell.batch * cell.s_q, H_Q, device=device, dtype=torch.float32)
        if cell.lse
        else None
    )
    if cell.loader == "bypass":
        from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
        from tkv.kernels.loaders import BypassLoader

        loader = BypassLoader.from_bf16(
            built["k"],
            built["v"],
            is_paged=True,
            paged_block_size=PAGE,
            page_table=built["block_table"],
        )
        out = turbo_prefill(
            built["q"].unsqueeze(0),
            loader=loader,
            causal=cell.causal,
            softmax_scale=SCALE,
            cu_seqlens_q=built["cu_q"],
            cu_seqlens_k=built["cu_k"],
            window_size_left=(cell.window - 1) if cell.window else None,
            window_size_right=0 if cell.window else None,
            lse_out=lse_out,
            num_splits=cell.num_splits,
            ancestor_mask=ancestor,
        )
    else:
        from tkv.runtime.attend.turbo_prefill_paged_loader import (
            turbo_prefill_from_paged_cache_varlen,
        )

        extra = {}
        if cell.fresh_frac:
            fresh_n = cell.s_q
            extra = dict(
                fresh_key=torch.cat(
                    [built["k_seen"][b][-fresh_n:] for b in range(cell.batch)], 0
                ).contiguous(),
                fresh_value=torch.cat(
                    [built["v_seen"][b][-fresh_n:] for b in range(cell.batch)], 0
                ).contiguous(),
                fresh_cached_len=torch.full(
                    (cell.batch,), built["cached"], device=device, dtype=torch.int32
                ),
                fresh_off=(
                    built["cu_q"][: cell.batch].to(torch.int32) - int(built["cached"])
                ).contiguous(),
            )
        out = turbo_prefill_from_paged_cache_varlen(
            built["q"],
            built["cache"],
            seq_lens=built["seq_lens"],
            block_table=built["block_table"],
            cu_seqlens_q=built["cu_q"],
            num_kv_heads=H_KV,
            head_dim=D,
            k_packed_dim=built["k_pd"],
            v_packed_dim=built["v_pd"],
            k_centroids=built["k_table"],
            v_centroids=built["v_table"],
            k_bit_width=cell.k_bw,
            v_bit_width=cell.v_bw,
            causal=cell.causal,
            softmax_scale=SCALE,
            window_size_left=(cell.window - 1) if cell.window else None,
            window_size_right=0 if cell.window else None,
            lse_out=lse_out,
            num_splits=cell.num_splits,
            ancestor_mask=ancestor,
            vq_mode_k=built["vq"],
            vq_mode_v=built["vq"],
            **extra,
        )
    torch.cuda.synchronize(device)
    return out.reshape(cell.batch * cell.s_q, H_Q, D), lse_out


# ── the OFF/ON/OFF drive, and what it asserts ────────────────────────


def _run_cell(route: Route, cell: Cell, monkeypatch, capfd) -> dict:
    "Run one cell with the route off, on, then off."
    dispatch = _dispatch()
    device = torch.device("cuda")
    dispatch._kernel_cache.clear()
    # The dispatcher prints a fallback reason once per distinct reason per
    # PROCESS. That is right for a serving log and wrong for a matrix: the
    # second cell to decline for the same reason would look like a silent
    # fallback. Forget what has been said so each cell answers for itself.
    for name, value in vars(dispatch).items():
        if name.endswith("_FALLBACKS_SEEN") and isinstance(value, set):
            value.clear()

    built = _bypass_build(cell, device) if cell.loader == "bypass" else _build(cell, device)
    ancestor = _ancestor_mask(cell.s_q, device) if cell.ancestor else None

    _set_route(monkeypatch, route, False)
    keys0 = set(dispatch.kernel_cache_keys())
    try:
        off1, lse_off1 = _call(cell, built, device, ancestor)
    except (ValueError, NotImplementedError) as err:
        # A shape the kernel refuses on BOTH arms is not a route defect,
        # but it is also not a cell this file has validated — say which,
        # and in the kernel's own words, rather than passing quietly.
        pytest.xfail(f"{cell.label}: the prefill kernel refuses this shape: {err}")
    keys_off = set(dispatch.kernel_cache_keys())

    capfd.readouterr()  # drop the OFF path's noise; only the ON call's counts
    _set_route(monkeypatch, route, True)
    with _entry_counter(route) as calls:
        on, lse_on = _call(cell, built, device, ancestor)
        entry_calls = None if calls is None else calls[0]
    keys_on = set(dispatch.kernel_cache_keys())
    said = capfd.readouterr()

    _set_route(monkeypatch, route, False)
    off2, lse_off2 = _call(cell, built, device, ancestor)
    keys_back = set(dispatch.kernel_cache_keys())

    # (1) OFF is inert under the flag's existence.
    assert torch.equal(off1, off2), (
        f"{cell.label}: the OFF path is not bit-identical across a toggle of "
        f"{route.env} — the route perturbs the path it is supposed to leave alone"
    )
    if cell.lse:
        assert torch.equal(lse_off1, lse_off2), f"{cell.label}: OFF lse_out moved under a toggle"
    assert keys_back == keys_on, (
        f"{cell.label}: the OFF call after the toggle compiled a NEW kernel "
        f"{sorted(keys_back - keys_on)!r}; the OFF path's cache key must not "
        f"depend on whether the route was ever enabled"
    )

    # (3) the route ran, or said why not — and on the bypass, that it did
    #     NOT run, because the bf16 bypass is out of the route's scope.
    # A route that intercepts before the dispatcher never touches its
    # kernel cache, so the cache delta would read "declined" for every
    # cell it in fact served. Where the route names its entry point, that
    # is the signal; the delta is the fallback for routes inside the
    # dispatcher.
    engaged = bool(entry_calls) if entry_calls is not None else bool(keys_on - keys_off)
    fallback = "\n".join(
        line
        for line in (said.out + said.err).splitlines()
        if "int8" in line.lower() or route.env.lower() in line.lower()
    )
    if not cell.covered_by_route:
        assert not engaged, (
            f"{cell.label}: {route.env}=1 ran the int8 route on the raw bf16 "
            f"BypassLoader (entry calls {entry_calls!r}, new kernels "
            f"{sorted(keys_on - keys_off)!r}), which the route never covers. "
            "Not a variant — a scope violation."
        )
    inert = not cell.has_int8_work or (cell.fresh_frac == 1.0 and route.fresh_is_bf16)
    if inert:
        why = (
            "the bf16 bypass"
            if cell.loader == "bypass"
            else "an all-fresh chunk, whose whole KV range is the bf16 diagonal "
            f"on the {route.name} route"
        )
        assert torch.equal(on, off1), (
            f"{cell.label}: the output MOVED when {route.env} was set, on {why}. "
            "No KV position goes through int8 here, so the flag must be inert "
            "byte for byte."
        )
        if cell.lse:
            assert torch.equal(lse_on, lse_off1), (
                f"{cell.label}: lse_out moved when {route.env} was set, on {why}"
            )
    elif not engaged:
        assert fallback, (
            f"{cell.label}: {route.env}=1 did not run the route (entry calls "
            f"{entry_calls!r}; {len(keys_off) - len(keys0)} kernel(s) from OFF, 0 "
            "added by ON) and printed no reason. A route that silently falls back "
            "makes every numeric assertion in this file vacuous."
        )

    # (2) what ON adds, against the floor measured in this same cell.
    ref_o, ref_l = [], []
    for b in range(cell.batch):
        q_seq = built["q"][b * cell.s_q : (b + 1) * cell.s_q]
        o, ls = _reference(cell, built["k_orig"][b], built["v_orig"][b], q_seq, device, ancestor)
        ref_o.append(o)
        ref_l.append(ls)
    ref = torch.cat(ref_o, 0)
    floor = _rel_l2(off1, ref)
    total = _rel_l2(on, ref)
    added = _rel_l2(on, off1.float())
    fresh_s8 = route.name == "turbo_attn_int8" and _takes_fresh_s8(cell)
    budget = _budget(floor, pv=route.pv_always, route=route, fresh_s8=fresh_s8)
    stats = dict(
        route=route.name,
        cell=cell.label,
        pv_int8=route.pv_always,
        int8_work=not inert,
        engaged=engaged,
        entry_calls=entry_calls,
        floor=round(floor, 6),
        total_on=round(total, 6),
        added=round(added, 6),
        budget=round(budget, 6),
        fallback=fallback[:200],
    )
    if cell.lse:
        stats["lse_floor"] = round(
            _rel_l2(lse_off1.unsqueeze(-1), torch.cat(ref_l, 0).unsqueeze(-1)), 6
        )
        stats["lse_added"] = round(_rel_l2(lse_on.unsqueeze(-1), lse_off1.float().unsqueeze(-1)), 6)
    # Outside the capture, so the matrix is readable from a plain run and
    # not only from a failure: the numbers are this file's report, and a
    # budget nobody can see the margin on is a budget nobody can tighten.
    with capfd.disabled():
        print("[int8qk] " + repr(stats), flush=True)
    cell.stats = stats
    if inert:
        assert added == 0.0, (
            f"{cell.label}: the output differs from flag-off by {added:.6f} rel-L2 "
            "on a cell where no KV position goes through int8. That means "
            "bit-identical, and torch.equal above should already have caught it."
        )
    elif engaged:
        assert added <= budget, (
            f"{cell.label}: int8 Q·K^T adds {added:.5f} rel-L2 over the same call "
            f"with the route off, above this cell's budget {budget:.5f} "
            f"(codec floor measured in this same cell: {floor:.5f}; the published "
            f"cap is {FRESH_S8_ABS_CAP if fresh_s8 else ROUTE_ABS_CAP}"
            f"{' (s8 fresh diagonal)' if fresh_s8 else ''}, the measured guard {MEASURED_CAP}). "
            f"Total error against fp32 went {floor:.5f} -> {total:.5f}."
        )
        assert added > 0.0, (
            f"{cell.label}: the route reports engaged (it compiled its own kernel) "
            f"but its output is bit-identical to the bf16 Q·K^T — an int8 "
            f"contraction that changes nothing did not run"
        )
    del built, ref, ref_o, ref_l
    torch.cuda.empty_cache()
    return stats


def _cell_or_xfail(route: Route, cell: Cell, monkeypatch, capfd) -> dict:
    reason = _route_absent_reason(route)
    if reason is not None:
        pytest.xfail(f"{route.name}/{cell.label}: {reason}")
    return _run_cell(route, cell, monkeypatch, capfd)


# ── the matrix ───────────────────────────────────────────────────────

#: loader x context. ``s_q`` is the served chunk (max_batched_tokens),
#: so the unified/bypass cells sweep context at a fixed query width.
_CONTEXT = [
    Cell(f"{ldr}/S{s_kv}", ldr, s_kv, min(2048, s_kv))
    for ldr in ("scalar", "vq2", "bypass")
    for s_kv in (2048, 16384, 65536)
]

#: The fresh-diagonal hybrid, swept on the fraction of the KV range that
#: is the current chunk. 100% is a first chunk (nothing cached), 12.5%
#: the steady state of a long prompt.
_HYBRID = [
    Cell(
        f"hybrid/S{s_kv}/fresh{round(100 * s_q / s_kv)}pct",
        "hybrid",
        s_kv,
        s_q,
        fresh_frac=s_q / s_kv,
    )
    for s_kv, s_q in (
        (2048, 2048),
        (2048, 1024),
        (2048, 256),
        (16384, 2048),
        (16384, 8192),
        (65536, 2048),
        (65536, 8192),
    )
]

#: Mask axes, held at one context so the axis is the only thing moving.
_MASK = [
    Cell("scalar/S16384/noncausal", "scalar", 16384, 2048, causal=False),
    Cell("scalar/S16384/sw512", "scalar", 16384, 2048, window=512),
    Cell("hybrid/S16384/sw512", "hybrid", 16384, 2048, window=512, fresh_frac=0.125),
    Cell("bypass/S16384/sw512", "bypass", 16384, 2048, window=512),
]

#: The MTP-verify shape: ``block_m`` rows per sequence, split-KV fan-out,
#: the LSE emit the cold tier needs, and the tree mask. ``num_splits`` is
#: a kernel constexpr, so each count is its own compile on both arms.
_VERIFY_BLOCK_M = 8
_VERIFY = [
    Cell(
        f"verify/{ldr}/B{b}/splits{sp}/{mode}",
        ldr,
        2048 + _VERIFY_BLOCK_M,
        _VERIFY_BLOCK_M,
        batch=b,
        num_splits=sp,
        lse=(mode == "lse"),
        ancestor=(mode == "tree"),
    )
    for ldr in ("scalar",)
    for b in (1, 8)
    for sp in (1, 8)
    for mode in ("plain", "lse", "tree")
    # Split-KV with an LSE output is refused by design, not a numerics cell:
    # test_split_kv_with_lse_is_refused holds that refusal.
    if not (sp > 1 and mode == "lse")
] + [
    Cell(
        "verify/bypass/B8/splits8/plain",
        "bypass",
        2048 + _VERIFY_BLOCK_M,
        _VERIFY_BLOCK_M,
        batch=8,
        num_splits=8,
    ),
]


#: Codec widths per side. The served allocation sizes K and V per layer
#: (2..8 bits each, scalar Lloyd everywhere, vq2 where a pair index fits a
#: byte), and on the native route every pair is its own compiled kernel,
#: so a matrix that stops at 4/4 validates one of the deployment's
#: kernels. The scalar diagonal, the mixed pairs a per-layer allocation
#: produces, and the vq2 rungs, at one context. The widths are the
#: kernel's; the codec floor is the width's own Lloyd table's.
_WIDTH = [
    Cell(f"width/{ldr}/k{k}v{v}/S16384", ldr, 16384, 2048, k_bw=k, v_bw=v)
    for ldr, k, v in (
        ("scalar", 2, 2),
        ("scalar", 3, 3),
        ("scalar", 5, 5),
        ("scalar", 6, 6),
        ("scalar", 7, 7),
        ("scalar", 8, 8),
        ("scalar", 3, 5),
        ("scalar", 6, 2),
        ("scalar", 8, 3),
        ("vq2", 2, 2),
        ("vq2", 3, 3),
        ("vq2", 4, 3),
    )
]


@requires_gpu
@pytest.mark.parametrize("cell", _CONTEXT, ids=lambda c: c.label)
@pytest.mark.parametrize("route", _selected_routes(), ids=lambda r: r.name)
def test_loader_x_context(route, cell, monkeypatch, capfd):

    _cell_or_xfail(route, cell, monkeypatch, capfd)


@requires_gpu
@pytest.mark.parametrize("cell", _WIDTH, ids=lambda c: c.label)
@pytest.mark.parametrize("route", _selected_routes(), ids=lambda r: r.name)
def test_codec_widths(route, cell, monkeypatch, capfd):
    "Validate route behavior across codec width pairs."
    _cell_or_xfail(route, cell, monkeypatch, capfd)


@requires_gpu
@pytest.mark.parametrize("cell", _HYBRID, ids=lambda c: c.label)
@pytest.mark.parametrize("route", _selected_routes(), ids=lambda r: r.name)
def test_fresh_diagonal_fractions(route, cell, monkeypatch, capfd):
    "Validate route behavior across fresh-diagonal fractions."
    _cell_or_xfail(route, cell, monkeypatch, capfd)


@requires_gpu
@pytest.mark.parametrize("cell", _MASK, ids=lambda c: c.label)
@pytest.mark.parametrize("route", _selected_routes(), ids=lambda r: r.name)
def test_mask_axes(route, cell, monkeypatch, capfd):

    _cell_or_xfail(route, cell, monkeypatch, capfd)


@requires_gpu
@pytest.mark.parametrize("cell", _VERIFY, ids=lambda c: c.label)
@pytest.mark.parametrize("route", _selected_routes(), ids=lambda r: r.name)
def test_mtp_verify_shapes(route, cell, monkeypatch, capfd):
    "Validate MTP verification shapes and options."
    _cell_or_xfail(route, cell, monkeypatch, capfd)


#: The verify shape with split-KV AND an LSE output. No served path asks
#: for both (the int8 auto-split stands down on an LSE launch, and the
#: pinned verify split passes no ``lse_out``), so the combination is
#: refused by design rather than implemented.
_SPLIT_LSE = [
    Cell(
        f"verify/scalar/B{b}/splits8/lse",
        "scalar",
        2048 + _VERIFY_BLOCK_M,
        _VERIFY_BLOCK_M,
        batch=b,
        num_splits=8,
        lse=True,
    )
    for b in (1, 8)
]


@requires_gpu
@pytest.mark.parametrize("cell", _SPLIT_LSE, ids=lambda c: c.label)
@pytest.mark.parametrize("route", _selected_routes(), ids=lambda r: r.name)
def test_split_kv_with_lse_is_refused(route, cell, monkeypatch):
    "Verify split-KV with LSE output is rejected on both routes."
    reason = _route_absent_reason(route)
    if reason is not None:
        pytest.xfail(f"{route.name}/{cell.label}: {reason}")
    device = torch.device("cuda")
    built = _build(cell, device)
    for on in (False, True):
        _set_route(monkeypatch, route, on)
        with _entry_counter(route) as calls:
            with pytest.raises(ValueError, match="unsupported by design") as err:
                _call(cell, built, device)
        assert "num_splits > 1 with lse_out" in str(err.value), str(err.value)
        assert not calls or calls[0] == 0, (
            f"{cell.label}: {route.env}={int(on)} reached the int8 launcher, "
            "which must decline split-KV with lse_out before launching"
        )


@requires_gpu
@pytest.mark.parametrize("route", _selected_routes(), ids=lambda r: r.name)
def test_unset_env_takes_the_shipped_route_and_the_flag_is_the_only_way_over(route, monkeypatch):
    "Verify the route default and explicit environment overrides."
    reason = _route_absent_reason(route)
    if reason is not None:
        pytest.xfail(reason)
    from tkv.config import tkv_flags

    monkeypatch.delenv(route.env, raising=False)
    assert getattr(tkv_flags(), route.attr) is route.default_on
    monkeypatch.setenv(route.env, "0")
    assert getattr(tkv_flags(), route.attr) is False
    monkeypatch.setenv(route.env, "1")
    assert getattr(tkv_flags(), route.attr) is True


@requires_gpu
@pytest.mark.parametrize("route", _selected_routes(), ids=lambda r: r.name)
def test_off_path_key_is_stable_across_the_whole_matrix(route, monkeypatch, capfd):
    "Verify that toggling the route preserves its off-path kernel key."
    reason = _route_absent_reason(route)
    if reason is not None:
        pytest.xfail(reason)
    dispatch = _dispatch()
    dispatch._kernel_cache.clear()
    cell = Cell("stability/hybrid/S4096", "hybrid", 4096, 512, fresh_frac=0.125)
    built = _build(cell, torch.device("cuda"))
    _set_route(monkeypatch, route, False)
    _call(cell, built, torch.device("cuda"))
    off_keys = set(dispatch.kernel_cache_keys())
    assert len(off_keys) == 1, f"expected one OFF kernel, got {len(off_keys)}"
    _set_route(monkeypatch, route, True)
    with _entry_counter(route) as calls:
        _call(cell, built, torch.device("cuda"))
        entry_calls = None if calls is None else calls[0]
    _set_route(monkeypatch, route, False)
    _call(cell, built, torch.device("cuda"))
    now = set(dispatch.kernel_cache_keys())
    assert off_keys <= now, (
        f"the OFF kernel disappeared from the cache across the toggle: {sorted(off_keys - now)!r}"
    )
    if entry_calls is not None:
        # A route that intercepts before the dispatcher adds no CuTeDSL
        # kernel at all; for it what must hold is that the OFF arm's
        # kernel survives the toggle — the assertion above — and that the
        # ON arm reached the route.
        assert entry_calls, f"{route.env}=1 did not reach {route.entry[1]}"
    else:
        # Strictly more than the OFF set, but not necessarily exactly one
        # more: the hybrid composes an int8 launch over the cached prefix
        # with a bf16 one over the fresh diagonal, so its ON arm
        # legitimately compiles two. What must hold is that the ON arm
        # ADDS kernels and replaces none.
        assert now > off_keys, (
            f"{route.env}=1 compiled nothing the OFF arm had not: {sorted(now)!r}"
        )


@requires_gpu
@pytest.mark.parametrize("route", _selected_routes(), ids=lambda r: r.name)
def test_the_bypass_is_out_of_scope_and_stays_bf16(route, monkeypatch, capfd):
    "Verify the route leaves the bf16 bypass unchanged."
    reason = _route_absent_reason(route)
    if reason is not None:
        pytest.xfail(reason)
    dispatch = _dispatch()
    dispatch._kernel_cache.clear()
    cell = Cell("scope/bypass/S4096", "bypass", 4096, 512)
    built = _bypass_build(cell, torch.device("cuda"))
    _set_route(monkeypatch, route, False)
    off, _ = _call(cell, built, torch.device("cuda"))
    off_keys = set(dispatch.kernel_cache_keys())
    _set_route(monkeypatch, route, True)
    with _entry_counter(route) as calls:
        on, _ = _call(cell, built, torch.device("cuda"))
        entry_calls = None if calls is None else calls[0]
    assert not entry_calls, (
        f"{route.env}=1 called the route {entry_calls} time(s) on the bf16 "
        "bypass; it covers codec traffic only."
    )
    assert set(dispatch.kernel_cache_keys()) == off_keys, (
        f"{route.env}=1 compiled "
        f"{sorted(set(dispatch.kernel_cache_keys()) - off_keys)!r} on the bf16 "
        "bypass; the int8 route covers codec traffic only."
    )
    assert torch.equal(on, off), f"{route.env}=1 changed the bf16 bypass output"
