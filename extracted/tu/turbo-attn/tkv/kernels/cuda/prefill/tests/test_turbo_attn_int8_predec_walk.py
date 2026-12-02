# SPDX-License-Identifier: Apache-2.0
"Tests the bounded pre-decoded walk against its emulation and reference."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill import predec_scratch as ps
from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8
from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import (
    BS,
    FIDELITY_MAX,
    D,
    _cell,
    _codec_tiles,
    _cutedsl_reference,
    _fresh,
    _fresh_as_codec,
    _per_seq,
    _side_codes,
)
from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
    DEFAULT_TILE,
    PREDEC_TILE,
    turbo_attn_int8_paged_varlen,
)
from tkv.kernels.cuda_compress_store import fused_cs_layout

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

TM, TN = DEFAULT_TILE["tile_m"], DEFAULT_TILE["tile_n"]
TNF = 32  # the kernel's fresh tile (``constexpr int TNF`` in _turbo_attn_int8.cu)
LOG2E = math.log2(math.e)


@pytest.fixture(params=[True, False], ids=["fresh_s8", "fresh_bf16"])
def fresh_s8(request, monkeypatch):
    monkeypatch.setenv("TKV_PREFILL_INT8_FRESH_S8", "1" if request.param else "0")
    ti8.refresh_env_cache()
    yield request.param
    monkeypatch.undo()
    ti8.refresh_env_cache()


def _emulate_walk(
    q, kv_cache, block_table, seq_lens, cu_q, H_kv, cent, window, bound, *,
    fresh, fresh_s8, wsl=None,
):  # fmt: skip
    "Emulates the bounded pre-decoded walk."
    H_q = q.shape[1]
    G = H_q // H_kv
    layout = fused_cs_layout(H_kv, D // 2, D // 2, page_size=1)
    scale = 1.0 / math.sqrt(D)
    out = torch.empty_like(q, dtype=torch.float32)
    dev = q.device
    pieces = ps.walk_pieces(bound, window)
    b = 0
    total = int(seq_lens[b])
    qb = q[int(cu_q[b]) : int(cu_q[b + 1])].float()
    s_q = qb.shape[0]
    pages = block_table[b, : (total + BS - 1) // BS].long()
    rows = kv_cache[pages].reshape(-1, layout["total_bytes"])[:total]

    def side(off_packed, off_norm):
        packed = rows[:, off_packed : off_packed + H_kv * (D // 2)].reshape(total, H_kv, D // 2)
        code8, unit = _side_codes(packed, 4, D, cent, False)
        norm = (
            rows[:, off_norm : off_norm + H_kv * 2]
            .contiguous()
            .view(torch.bfloat16)
            .reshape(total, H_kv)
            .float()
        )
        return code8, norm, unit

    kc, kn, k_unit = side(layout["k_packed_off"], layout["k_norm_off"])
    vc, vn, v_unit = side(layout["v_packed_off"], layout["v_norm_off"])
    ks = kn * k_unit
    cached = total - s_q
    hybrid = fresh is not None
    codec_end = int(fresh["fresh_cached_len"][b]) if hybrid else total
    fo = int(fresh["fresh_off"][b]) if hybrid else 0
    if hybrid and fresh_s8:
        kc, ks, vc, vn = _fresh_as_codec(fresh, b, codec_end, total, kc, ks, vc, vn, v_unit)
        codec_end = total
    qs = qb.abs().amax(-1, keepdim=True) / 127
    qs = torch.where(qs > 0, qs, torch.ones_like(qs))
    q8 = torch.round(qb / qs).clamp(-127, 127)
    pos = torch.arange(s_q, device=dev)[:, None] + cached
    keys = torch.arange(total, device=dev)[None, :]
    mask = keys > pos
    if wsl is not None:
        mask = mask | (keys < pos - wsl)
    rows_total = s_q * G
    for h in range(H_q):
        kvh, g = h // G, h % G
        s_codec = (
            (q8[:, h] @ kc[:codec_end, kvh].T)
            * (qs[:, h] * scale * LOG2E)
            * ks[:codec_end, kvh][None, :]
        )
        if codec_end < total:
            fk = fresh["fresh_key"][codec_end + fo : total + fo, kvh].float()
            fv = fresh["fresh_value"][codec_end + fo : total + fo, kvh].float()
            s = torch.cat((s_codec, (qb[:, h] @ fk.T) * (scale * LOG2E)), dim=1)
        else:
            s = s_codec
        s = s.masked_fill(mask, -1e30)
        vcode = vc[:codec_end, kvh].to(torch.float64)
        # The P scale's bound per piece: the V-norm max over the codec keys the
        # piece's pre-decode launch decoded, from the first key any query row
        # can see (ni8_window_lo: the first query's window edge).
        win_lo = max(cached - wsl, 0) if wsl is not None else 0
        vref_of = []
        for kv_lo, kv_hi in pieces:
            lo = max(kv_lo, win_lo)
            hi = min(kv_hi if kv_hi > 0 else total, codec_end)
            vref_of.append(float(vn[lo:hi, kvh].max()) if hi > lo else 0.0)
        tok = torch.arange(s_q, device=dev)
        mb_of = (tok * G + g) // TM
        for mb in torch.unique(mb_of).tolist():
            sel = (mb_of == mb).nonzero().squeeze(1)
            r0 = mb * TM
            rmax = min((mb + 1) * TM, rows_total) - 1
            n_keys = cached + rmax // G + 1
            n_codec_keys = min(codec_end, n_keys)
            n_codec = -(-n_codec_keys // TN)
            n_fresh = -(-max(n_keys - codec_end, 0) // TNF)
            n_tiles = n_codec + n_fresh
            t_win = max(cached + r0 // G - wsl, 0) // TN if wsl is not None else 0
            ss = s[sel]
            o_parts, lse_parts = [], []
            for (kv_lo, kv_hi), vref in zip(pieces, vref_of, strict=True):
                last = kv_hi == 0
                hi_t = n_tiles if last else min(kv_hi // TN, n_codec)
                lo_t = max(t_win, min(kv_lo // TN, n_codec) if last else kv_lo // TN)
                vref = max(vref, 1e-30)
                vfk = 255.0 * vn[:codec_end, kvh] / vref
                t0, t1 = lo_t, hi_t
                if t0 >= t1:
                    continue
                c_lo, c_hi = min(t0, n_codec) * TN, min(min(t1, n_codec) * TN, n_codec_keys)
                f_lo = codec_end + max(t0 - n_codec, 0) * TNF
                f_hi = min(codec_end + max(t1 - n_codec, 0) * TNF, n_keys)
                if c_hi > c_lo:
                    m, l, oi = _codec_tiles(ss[:, :codec_end], vcode, vfk, c_lo, c_hi, dev)
                    o = oi.float() * (vref * v_unit / 255.0)
                else:
                    m = torch.full((len(sel), 1), -1e30, device=dev)
                    l = torch.zeros(len(sel), 1, device=dev)
                    o = torch.zeros(len(sel), D, device=dev)
                if f_hi > f_lo:
                    sf = ss[:, f_lo:f_hi]
                    m2 = torch.maximum(m, sf.amax(-1, keepdim=True))
                    alpha = torch.exp2(m - m2)
                    p2 = torch.exp2(sf - m2).to(torch.bfloat16).float()
                    l = l * alpha + torch.exp2(sf - m2).sum(-1, keepdim=True)
                    o = o * alpha + p2 @ fv[f_lo - codec_end : f_hi - codec_end]
                    m = m2
                live = m > -1e29
                lse = torch.where(live, m + torch.log2(l), torch.full_like(m, -float("inf")))
                o_parts.append(torch.where(live, o / l, torch.zeros_like(o)))
                lse_parts.append(lse)
            # The running O lives in out as fp16 between pieces; the last
            # merge is rounded to bf16.
            ninf = -float("inf")
            o_run = torch.zeros_like(o_parts[0])
            lse_run = torch.full_like(lse_parts[0], ninf)
            for i, (o_p, lse_p) in enumerate(zip(o_parts, lse_parts, strict=True)):
                mx = torch.maximum(lse_run, lse_p)
                mx = torch.where(mx == ninf, torch.zeros_like(mx), mx)
                wr = torch.where(lse_run == ninf, torch.zeros_like(mx), torch.exp2(lse_run - mx))
                wn = torch.where(lse_p == ninf, torch.zeros_like(mx), torch.exp2(lse_p - mx))
                tot = wr + wn
                inv = torch.where(tot > 0, 1.0 / tot, torch.zeros_like(tot))
                dt = torch.bfloat16 if i + 1 == len(o_parts) else torch.float16
                o_run = (o_run * (wr * inv) + o_p * (wn * inv)).to(dt).float()
                lse_run = torch.where(tot > 0, mx + torch.log2(tot), torch.full_like(mx, ninf))
            out[int(cu_q[b]) + sel, h] = o_run
    return out.to(torch.bfloat16)


def _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, **kw):
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    return turbo_attn_int8_paged_varlen(
        q,
        kv_cache,
        block_table.to(torch.int32),
        cu_q,
        cu_k,
        num_kv_heads=4,
        layout=fused_cs_layout(4, D // 2, D // 2, page_size=1),
        k_centroids=cent,
        v_centroids=cent,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(D),
        tile=PREDEC_TILE,
        max_seqlen_k_bound=int(seq_lens.max()),
        **(fresh or {}),
        **kw,
    )


def _cutedsl(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, wsl=None):
    return _cutedsl_reference(
        q,
        kv_cache,
        seq_lens=seq_lens,
        block_table=block_table,
        cu_seqlens_q=cu_q,
        num_kv_heads=4,
        head_dim=D,
        k_packed_dim=D // 2,
        v_packed_dim=D // 2,
        k_centroids=cent,
        v_centroids=cent,
        k_bit_width=4,
        v_bit_width=4,
        causal=True,
        softmax_scale=1.0 / math.sqrt(D),
        window_size_left=wsl,
        **(fresh or {}),
    )


@pytest.mark.parametrize(
    ("s_q", "cached", "hybrid", "window", "wsl"),
    [
        # a served chunk over a long prefix
        (128, 4000, True, 1024, None),
        # the chunk's own keys in the paged cache: the causal diagonal crosses
        # pieces, and early m-blocks own no tile of the last piece
        (300, 2500, False, 512, None),
        # a chunk wider than the tail piece: fresh keys cross piece bounds
        # (s8) or all land in the last piece past an empty codec piece (bf16)
        (700, 900, True, 512, None),
        # a window: pieces wholly below it walk nothing
        (256, 3000, True, 512, 700),
        # the last piece is one partial tile
        (64, 1000, True, 512, None),
    ],
)
def test_walk_matches_its_emulation(s_q, cached, hybrid, window, wsl, fresh_s8):
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(71, [s_q], [s_q + cached], 24, 4, device)
    fresh = _fresh(q, cu_q, seq_lens, 4, device) if hybrid else None
    walk = _launch(
        q, kv_cache, block_table, cu_q, seq_lens, fresh, cent,
        predec_window=window, window_size_left=wsl,
    )  # fmt: skip
    one = _launch(
        q, kv_cache, block_table, cu_q, seq_lens, fresh, cent,
        predec_window=0, window_size_left=wsl,
    )  # fmt: skip
    assert torch.isfinite(walk.float()).all()
    # 1. the kernel against an exact model of the walk
    emu = _emulate_walk(
        q, kv_cache, block_table, seq_lens, cu_q, 4, cent, window, int(seq_lens.max()),
        fresh=fresh, fresh_s8=fresh_s8, wsl=wsl,
    )  # fmt: skip
    ((_, fid),) = _per_seq(emu, walk, cu_q)
    # 2. no further from the bf16 route than the one-launch build
    ref = _cutedsl(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, wsl)
    ((_, d_walk),) = _per_seq(ref, walk, cu_q)
    ((_, d_one),) = _per_seq(ref, one, cu_q)
    print(
        f"s_q={s_q} cached={cached} hybrid={hybrid} W={window} wsl={wsl} s8={fresh_s8}: "
        f"vs emulation {fid:.5f} | vs CuTeDSL walk {d_walk:.5f} one {d_one:.5f}"
    )
    assert fid <= FIDELITY_MAX, fid
    assert d_walk <= d_one, (d_walk, d_one)


@pytest.mark.parametrize(
    ("num_splits", "window"),
    [(1, 2048), (3, 2048), (3, 512)],
    ids=["fits", "split-fits", "split-past-the-window"],
)
def test_one_launch_where_the_walk_does_not_apply(num_splits, window):
    "Checks single-launch behavior when the walk does not apply."
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(72, [200], [200 + 1800], 24, 4, device)
    fresh = _fresh(q, cu_q, seq_lens, 4, device)
    kw = dict(num_splits=num_splits, partials="eager")
    one = _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, predec_window=0, **kw)
    got = _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, predec_window=window, **kw)
    assert torch.equal(one, got)


def test_served_entry_walks_under_a_bounded_reservation(monkeypatch):
    "Tests served execution with a bounded pre-decode reservation."
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        force_turbo_attn_int8,
        turbo_prefill_from_paged_cache_varlen,
    )

    # The arena is keyed by the launch's own device, which names its index.
    device = torch.device("cuda", torch.cuda.current_device())
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(73, [256], [256 + 3000], 24, 4, device)
    fresh = _fresh(q, cu_q, seq_lens, 4, device)
    monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", "1")
    monkeypatch.setenv("TKV_PREFILL_INT8_PREDEC_WINDOW", "1024")
    ti8.refresh_env_cache()
    per_key = ps.predec_bytes_per_key(4, D)
    common = dict(
        seq_lens=seq_lens,
        block_table=block_table,
        cu_seqlens_q=cu_q,
        num_kv_heads=4,
        head_dim=D,
        k_packed_dim=D // 2,
        v_packed_dim=D // 2,
        k_centroids=cent,
        v_centroids=cent,
        k_bit_width=4,
        v_bit_width=4,
        causal=True,
        softmax_scale=1.0 / math.sqrt(D),
        s_kv_py=int(seq_lens.max()),
        **fresh,
    )
    try:
        ps.release_predec_scratch()
        assert ps.reserve_predec_scratch_for_deployment(
            max_model_len=1 << 20, num_kv_heads=4, head_dim=D, device=device
        ) == 1024 * per_key  # fmt: skip
        with force_turbo_attn_int8(True):
            served = turbo_prefill_from_paged_cache_varlen(q, kv_cache, **common)
        direct = _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, predec_window=1024)
        assert torch.equal(served, direct)
        ps.release_predec_scratch()
        # A reservation holding the whole walk, in the whole tiles the scratch is carved in.
        ps.reserve_predec_scratch(ps.predec_tile_keys(int(seq_lens.max())) * per_key, device)
        with force_turbo_attn_int8(True):
            served = turbo_prefill_from_paged_cache_varlen(q, kv_cache, **common)
        assert torch.equal(served, direct)
    finally:
        ps.release_predec_scratch()
        monkeypatch.undo()
        ti8.refresh_env_cache()


def test_auto_window_pieces_at_the_width_the_boot_reserved(monkeypatch):
    "Tests auto-window walking under different scratch reservations."
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        force_turbo_attn_int8,
        turbo_prefill_from_paged_cache_varlen,
    )

    device = torch.device("cuda", torch.cuda.current_device())
    cent = KCENT.to(device)
    base = ps.PREDEC_WINDOW_BASE
    q, cu_q, kv_cache, block_table, seq_lens = _cell(74, [256], [256 + base + 7000], 24, 4, device)
    fresh = _fresh(q, cu_q, seq_lens, 4, device)
    monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", "1")
    monkeypatch.delenv("TKV_PREFILL_INT8_PREDEC_WINDOW", raising=False)
    ti8.refresh_env_cache()
    assert ps.predec_window_is_auto()
    per_key = ps.predec_bytes_per_key(4, D)
    keys = int(seq_lens.max())
    common = dict(
        seq_lens=seq_lens,
        block_table=block_table,
        cu_seqlens_q=cu_q,
        num_kv_heads=4,
        head_dim=D,
        k_packed_dim=D // 2,
        v_packed_dim=D // 2,
        k_centroids=cent,
        v_centroids=cent,
        k_bit_width=4,
        v_bit_width=4,
        causal=True,
        softmax_scale=1.0 / math.sqrt(D),
        s_kv_py=keys,
        **fresh,
    )
    try:
        ps.release_predec_scratch()
        ps.reserve_predec_scratch_for_deployment(
            max_model_len=keys, num_kv_heads=4, head_dim=D, device=device
        )
        with force_turbo_attn_int8(True):
            served = turbo_prefill_from_paged_cache_varlen(q, kv_cache, **common)
        walked = _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, predec_window=base)
        assert torch.equal(served, walked)
        ps.release_predec_scratch()
        wide = ps.predec_window_for_spare(
            spare_bytes=1 << 40, max_model_len=keys, bytes_per_key=per_key
        )
        assert wide == ps.predec_tile_keys(keys)
        ps.reserve_predec_scratch(wide * per_key, device, window_keys=wide)
        with force_turbo_attn_int8(True):
            served = turbo_prefill_from_paged_cache_varlen(q, kv_cache, **common)
        one = _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, predec_window=0)
        assert torch.equal(served, one)
        assert not torch.equal(one, walked), "the cell must walk more than one piece"
    finally:
        ps.release_predec_scratch()
        monkeypatch.undo()
        ti8.refresh_env_cache()
