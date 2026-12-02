"Tests split-KV prefill against its arithmetic emulation and reference."

from __future__ import annotations

import math

import pytest
import torch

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
from tkv.runtime.attend.turbo_prefill_paged_loader import turbo_prefill_from_paged_cache_varlen

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

TM, TN = DEFAULT_TILE["tile_m"], DEFAULT_TILE["tile_n"]
TNF = 32  # the kernel's fresh tile (``constexpr int TNF`` in _turbo_attn_int8.cu)
LOG2E = math.log2(math.e)


def _refresh_launch_flags():
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8

    ti8.refresh_env_cache()


def _emulate_split(
    q,
    kv_cache,
    block_table,
    seq_lens,
    cu_q,
    H_kv,
    cent,
    num_splits,
    *,
    fresh,
    fresh_s8=False,
    chunk=None,
    tile_n=None,
):
    """Emulates the split launch arithmetic in fp32.

    ``chunk`` emulates a pooled launch instead: each sequence's walk in partials of
    ``chunk[b]`` key tiles (``verify_splits.pool_chunks``) rather than ``num_splits``.
    """
    TN = tile_n or DEFAULT_TILE["tile_n"]
    H_q = q.shape[1]
    G = H_q // H_kv
    layout = fused_cs_layout(H_kv, D // 2, D // 2, page_size=1)
    scale = 1.0 / math.sqrt(D)
    out = torch.empty_like(q, dtype=torch.float32)
    dev = q.device
    for b in range(len(seq_lens)):
        total = int(seq_lens[b])
        qb = q[int(cu_q[b]) : int(cu_q[b + 1])].float()
        s_q = qb.shape[0]
        if s_q == 0:
            continue
        pages = block_table[b, : (total + BS - 1) // BS].long()
        rows = kv_cache[pages].reshape(-1, layout["total_bytes"])[:total]

        def side(off_packed, off_norm, rows=rows, total=total):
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
        codec_end = int(fresh["fresh_cached_len"][b])
        fo = int(fresh["fresh_off"][b])
        if fresh_s8:
            kc, ks, vc, vn = _fresh_as_codec(fresh, b, codec_end, total, kc, ks, vc, vn, v_unit)
            codec_end = total
        qs = qb.abs().amax(-1, keepdim=True) / 127
        qs = torch.where(qs > 0, qs, torch.ones_like(qs))
        q8 = torch.round(qb / qs).clamp(-127, 127)
        pos = torch.arange(s_q, device=dev)[:, None] + cached
        keys = torch.arange(total, device=dev)[None, :]
        rows_total = s_q * G
        for h in range(H_q):
            kvh, g = h // G, h % G
            s_codec = (
                (q8[:, h] @ kc[:codec_end, kvh].T)
                * (qs[:, h] * scale * LOG2E)
                * ks[:codec_end, kvh][None, :]
            )
            fk = fresh["fresh_key"][codec_end + fo : total + fo, kvh].float()
            fv = fresh["fresh_value"][codec_end + fo : total + fo, kvh].float()
            s = torch.cat((s_codec, (qb[:, h] @ fk.T) * (scale * LOG2E)), dim=1)
            s = s.masked_fill(keys > pos, -1e30)
            vcode = vc[:codec_end, kvh].to(torch.float64)
            vref = float(vn[:codec_end, kvh].max()) if codec_end > 0 else 1.0
            vfk = 255.0 * vn[:codec_end, kvh] / vref
            tok = torch.arange(s_q, device=dev)
            mb_of = (tok * G + g) // TM
            for mb in torch.unique(mb_of).tolist():
                sel = (mb_of == mb).nonzero().squeeze(1)
                rmax = min((mb + 1) * TM, rows_total) - 1
                n_keys = cached + rmax // G + 1
                n_codec_keys = min(codec_end, n_keys)
                n_codec = -(-n_codec_keys // TN)
                n_fresh = -(-max(n_keys - codec_end, 0) // TNF)
                n_tiles = n_codec + n_fresh
                per = chunk[b] if chunk else -(-n_tiles // num_splits)
                ss = s[sel]
                o_parts, lse_parts = [], []
                for sp in range(-(-n_tiles // per) if chunk else num_splits):
                    t0, t1 = sp * per, min((sp + 1) * per, n_tiles)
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
                    # A row whose slice held only its future keys never lifts off
                    # the initial max: the kernel's partial for it is weighted 0.
                    live = m > -1e29
                    lse = torch.where(live, m + torch.log2(l), torch.full_like(m, -float("inf")))
                    o_parts.append(torch.where(live, o / l, torch.zeros_like(o)))
                    lse_parts.append(lse)
                lse_all = torch.cat(lse_parts, dim=1)
                w = torch.softmax(lse_all * math.log(2.0), dim=1)
                o_all = torch.stack(o_parts, dim=1)
                out[int(cu_q[b]) + sel, h] = (w.unsqueeze(-1) * o_all).sum(1)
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
        **fresh,
        **kw,
    )


def _cutedsl(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent):
    "Returns the codec prefill reference with the int8 route disabled."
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
        **fresh,
    )


def _rel(a, b):
    return ((a.float() - b.float()).norm() / b.float().norm()).item()


@pytest.mark.parametrize(
    ("seq_q", "seq_kv", "num_splits"),
    [
        ([128], [128 + 4000], 4),  # served prefill tail: long codec walk, then the fresh diagonal
        (
            [100],
            [100 + 1000],
            16,
        ),  # seam off a tile multiple; later splits start INSIDE the fresh chunk
        ([64], [64], 4),  # first chunk: every tile fresh, so every split is fresh-only
        ([48, 200], [48 + 512, 200 + 96], 3),  # batch, two seams, splits on the flat index
        ([32], [32 + 300], 64),  # more splits than tiles: the grid clip must keep every fresh tile
    ],
)
def test_hybrid_split_matches_its_emulation(seq_q, seq_kv, num_splits):
    "Checks split prefill against its emulation across codec and fresh tiles."
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(41, seq_q, seq_kv, 24, 4, device)
    fresh = _fresh(q, cu_q, seq_lens, 4, device)
    bound = int(seq_lens.max())
    kw = dict(num_splits=num_splits, max_seqlen_k_bound=bound)
    arena = _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, **kw)
    eager = _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, partials="eager", **kw)
    one = _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent)
    assert torch.isfinite(arena.float()).all()
    # 1. bitwise: where the partials live does not change the answer
    assert torch.equal(arena, eager), "partials' home must not change the answer"
    # 2. the kernel against an exact model of the split arithmetic, same band as unsplit
    emu = _emulate_split(q, kv_cache, block_table, seq_lens, cu_q, 4, cent, num_splits, fresh=fresh)
    fid = [r for _, r in _per_seq(emu, arena, cu_q)]
    # 3. no further from CuTeDSL than the unsplit launch is
    ref = _cutedsl(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent)
    d_split = [r for _, r in _per_seq(ref, arena, cu_q)]
    d_one = [r for _, r in _per_seq(ref, one, cu_q)]
    print(
        f"q={seq_q} kv={seq_kv} S={num_splits}: fidelity vs split emulation "
        + ",".join(f"{r:.4f}" for r in fid)
        + " | vs CuTeDSL split "
        + ",".join(f"{r:.4f}" for r in d_split)
        + " unsplit "
        + ",".join(f"{r:.4f}" for r in d_one)
    )
    for r in fid:
        assert r <= FIDELITY_MAX, r
    for ds, do in zip(d_split, d_one, strict=True):
        assert ds <= do, (ds, do)


def test_loader_prefill_split_seam(monkeypatch):
    "Checks served split-launch outputs against equivalent direct launches."
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8
    from tkv.runtime.attend.turbo_prefill_paged_loader import force_turbo_attn_int8

    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(43, [128], [128 + 3000], 24, 4, device)
    fresh = _fresh(q, cu_q, seq_lens, 4, device)
    seen = []
    real = ti8.turbo_attn_int8_paged_varlen

    def spy(*a, **k):
        seen.append((k.get("num_splits"), k.get("partials")))
        return real(*a, **k)

    monkeypatch.setattr(ti8, "turbo_attn_int8_paged_varlen", spy)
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
    served = {}
    with force_turbo_attn_int8(True):
        for pin in ("1", "6"):
            monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", pin)
            _refresh_launch_flags()  # the launch reads its snapshot
            served[pin] = turbo_prefill_from_paged_cache_varlen(q, kv_cache, **common)
    assert seen == [(1, "arena"), (6, "arena")], seen
    monkeypatch.setattr(ti8, "turbo_attn_int8_paged_varlen", real)
    bound = int(seq_lens.max())
    assert torch.equal(
        served["1"],
        _launch(q, kv_cache, block_table, cu_q, seq_lens, fresh, cent, tile=PREDEC_TILE),
    )
    assert torch.equal(
        served["6"],
        _launch(
            q, kv_cache, block_table, cu_q, seq_lens, fresh, cent,
            num_splits=6, max_seqlen_k_bound=bound, partials="eager", tile=PREDEC_TILE,
        ),
    )  # fmt: skip


@pytest.mark.parametrize(
    ("seq_kv", "num_splits"),
    [
        ([5000, 300, 300, 300], 4),  # one long sequence: the pool hands it most CTAs
        ([3000, 3000, 2600, 2900], 3),  # near-uniform: every slot keeps about its own count
        ([4100, 40, 900], 2),  # a one-tile sequence keeps one partial; the rest go long
    ],
)
def test_pooled_verify_split_matches_its_emulation(seq_kv, num_splits):
    """A pooled verify split shares the batch's CTAs out by key tiles: the kernel
    against the split arithmetic over the pooled partials, and against CuTeDSL."""
    from tkv.kernels.cuda.prefill.verify_splits import pool_arena_splits, pool_chunks

    device = torch.device("cuda")
    cent = KCENT.to(device)
    seq_q = [8] * len(seq_kv)
    seq_kv = [kv + q for kv, q in zip(seq_kv, seq_q, strict=True)]
    q, cu_q, kv_cache, block_table, seq_lens = _cell(47, seq_q, seq_kv, 24, 4, device)
    bound = int(seq_lens.max())
    pooled = _launch(
        q, kv_cache, block_table, cu_q, seq_lens, {}, cent,
        num_splits=num_splits, max_seqlen_k_bound=bound, partials="eager",
    )  # fmt: skip
    assert torch.isfinite(pooled.float()).all()
    arena = pool_arena_splits(num_splits, num_seqs=len(seq_kv), num_kv_heads=4, device=device)
    assert arena > num_splits, "the launch is pooled"
    tiles = [-(-int(kv) // TN) for kv in seq_lens.tolist()]
    wave = torch.cuda.get_device_properties(device).multi_processor_count // 4
    chunk = pool_chunks(tiles, seq_q, num_splits, arena, wave)
    codec_only = dict(
        fresh_key=torch.zeros(1, 4, D, device=device, dtype=torch.bfloat16),
        fresh_value=torch.zeros(1, 4, D, device=device, dtype=torch.bfloat16),
        fresh_cached_len=seq_lens.to(torch.int32),
        fresh_off=torch.zeros_like(seq_lens, dtype=torch.int32),
    )
    emu = _emulate_split(
        q, kv_cache, block_table, seq_lens, cu_q, 4, cent, num_splits,
        fresh=codec_only, chunk=chunk,
    )  # fmt: skip
    for _, r in _per_seq(emu, pooled, cu_q):
        assert r <= FIDELITY_MAX, r
    ref = _cutedsl(q, kv_cache, block_table, cu_q, seq_lens, {}, cent)
    one = _launch(q, kv_cache, block_table, cu_q, seq_lens, {}, cent)
    for (_, dp), (_, do) in zip(_per_seq(ref, pooled, cu_q), _per_seq(ref, one, cu_q), strict=True):
        assert dp <= do, (dp, do)
