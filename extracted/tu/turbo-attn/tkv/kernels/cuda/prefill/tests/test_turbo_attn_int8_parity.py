"Tests fidelity and route parity for turbo_attn_int8 prefill."

from __future__ import annotations

import math
import pathlib
import re

import pytest
import torch

from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT
from tkv.kernels.cuda.prefill.tests.test_turbo_varlen_parity import _build_vllm_cache
from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
    DEFAULT_TILE,
    PREDEC_TILE,
    build_luts,
    build_tab1d,
    requant_side,
    scale_policy,
    turbo_attn_int8_paged_varlen,
    turbo_attn_int8_unsupported_reason,
)
from tkv.kernels.cuda_compress_store import fused_cs_layout
from tkv.runtime.attend.turbo_prefill_paged_loader import (
    force_turbo_attn_int8,
    turbo_prefill_from_paged_cache_varlen,
)

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")
#: The flush and down-move row-sum bounds, read from the kernel so the
#: emulation cannot model a different constant from the one compiled.
_CU_SRC = (pathlib.Path(__file__).resolve().parents[1] / "_turbo_attn_int8.cu").read_text()
L_FLUSH = float(re.search(r"L_FLUSH\s*=\s*([0-9.]+)f", _CU_SRC).group(1))
L_DOWN = float(re.search(r"L_DOWN\s*=\s*([0-9.]+)f", _CU_SRC).group(1))
L_DOWN_FRESH = float(re.search(r"L_DOWN_FRESH\s*=\s*([0-9.]+)f", _CU_SRC).group(1))
_M32 = 0xFFFFFFFF


def p_dither(rows: torch.Tensor, keys: torch.Tensor) -> torch.Tensor:
    "Returns dither offsets for query rows and keys."
    h = (rows * 0x9E3779B1) & _M32
    h = h ^ (h >> 16)
    h = (h * 0x7FEB352D) & _M32
    h = h ^ (h >> 15)
    h = (h * 0x846CA68B) & _M32
    h = h ^ (h >> 16)
    w = (h[:, None] + keys[None, :] * 0x9E3779B9) & _M32
    return (w >> 8).to(torch.float64) / 16777216.0 - 0.5


D, BS = 256, 16
#: WHICH P-SCALE LIFT THE KERNEL UNDER TEST ACTUALLY HAS, read from the
#: launcher rather than restated here. The emulation below is the kernel's
#: ARITHMETIC, so the lift's default and this reference are ONE FACT; a second
#: copy of it goes stale, and a stale reference does not fail loudly -- it holds
#: the kernel against a kernel nobody ships and PASSES, because FIDELITY_MAX is
#: wider than the difference it stopped modelling. That is not hypothetical: it
#: is what this file did for several hours after #1108 turned the down-move off
#: and left the emulation applying it.
POLICY = scale_policy()

COS_MIN = 0.9995  # vs the bf16 CuTeDSL route (synthetic KCENT codec, see module docstring)
REL_L2_MAX = 0.03
FIDELITY_MAX = 0.004  # vs the torch emulation of the kernel's own arithmetic


def _refresh_launch_flags():
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8

    ti8.refresh_env_cache()


def _cell(seed, seq_q, seq_kv, H_q, H_kv, device, head_dim=D):
    torch.manual_seed(seed)
    B = len(seq_q)
    total_q = sum(seq_q)
    q = torch.randn(total_q, H_q, head_dim, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor(
        [0, *torch.tensor(seq_q).cumsum(0).tolist()], device=device, dtype=torch.int32
    )
    kv_cache, block_table, seq_lens, _, _ = _build_vllm_cache(
        B, seq_kv, H_kv, head_dim, head_dim // 2, head_dim // 2, BS, device
    )
    return q, cu_q, kv_cache, block_table, seq_lens


def _fresh(q, cu_q, seq_lens, H_kv, device, seed=5):
    "Builds hybrid fresh-attention arguments for a batch."
    torch.manual_seed(seed)
    total_q, _, head_dim = q.shape
    s_q = cu_q[1:] - cu_q[:-1]
    cached = (seq_lens - s_q).to(torch.int32)
    fk = torch.randn(total_q, H_kv, head_dim, device=device, dtype=torch.bfloat16) * 0.5
    fv = torch.randn(total_q, H_kv, head_dim, device=device, dtype=torch.bfloat16) * 0.5
    return dict(
        fresh_key=fk,
        fresh_value=fv,
        fresh_cached_len=cached,
        fresh_off=(cu_q[:-1] - cached).to(torch.int32),
    )


class _Int8RouteTaken(AssertionError):
    """The CuTeDSL reference reached the int8 launcher."""


def _int8_tripwire(*_a, **_k):
    raise _Int8RouteTaken(
        "the CuTeDSL parity reference routed through turbo_attn_int8: the gate would "
        "compare the kernel with itself"
    )


def _cutedsl_reference(q, kv_cache, **kw):
    "Runs the served codec prefill with int8 routing disabled."
    from unittest import mock

    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ni8

    with (
        force_turbo_attn_int8(False),
        mock.patch.object(ni8, "turbo_attn_int8_paged_varlen", _int8_tripwire),
    ):
        return turbo_prefill_from_paged_cache_varlen(q, kv_cache, **kw)


def _routes(
    q,
    cu_q,
    kv_cache,
    block_table,
    seq_lens,
    H_kv,
    cent,
    *,
    lse=False,
    vq=False,
    fresh=None,
    k_bw=4,
    v_bw=4,
    v_cent=None,
    **extra,
):
    fresh = fresh or {}
    D = q.shape[2]
    v_cent = cent if v_cent is None else v_cent
    common = dict(
        seq_lens=seq_lens,
        block_table=block_table,
        cu_seqlens_q=cu_q,
        num_kv_heads=H_kv,
        head_dim=D,
        k_packed_dim=D * k_bw // 8,
        v_packed_dim=D * v_bw // 8,
        k_centroids=cent,
        v_centroids=v_cent,
        k_bit_width=k_bw,
        v_bit_width=v_bw,
        causal=extra.pop("causal", True),
        softmax_scale=1.0 / math.sqrt(D),
        vq_mode_k=vq,
        vq_mode_v=vq,
        **extra,
    )
    lse_ref = (
        torch.empty(q.shape[0], q.shape[1], device=q.device, dtype=torch.float32) if lse else None
    )
    ref = _cutedsl_reference(q, kv_cache, lse_out=lse_ref, **common, **fresh)
    layout = fused_cs_layout(H_kv, D * k_bw // 8, D * v_bw // 8, page_size=1)
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    lse_new = torch.empty_like(lse_ref) if lse else None
    new = turbo_attn_int8_paged_varlen(
        q,
        kv_cache,
        block_table.to(torch.int32),
        cu_q,
        cu_k,
        num_kv_heads=H_kv,
        layout=layout,
        k_centroids=cent,
        v_centroids=v_cent,
        vq_mode_k=vq,
        vq_mode_v=vq,
        softmax_scale=1.0 / math.sqrt(D),
        k_bit_width=k_bw,
        v_bit_width=v_bw,
        lse_out=lse_new,
        **fresh,
        **common_native(common),
    )
    return ref, new, lse_ref, lse_new


def common_native(common):
    return {
        k: common[k]
        for k in (
            "causal",
            "window_size_left",
            "window_size_right",
            "learnable_sink",
            "ancestor_mask",
            "num_splits",
        )
        if k in common
    }


def _unpack(packed: torch.Tensor, bw: int, D: int) -> torch.Tensor:
    "Unpacks a packed bit stream into codes."
    *lead, pd = packed.shape
    bits = (packed.unsqueeze(-1).long() >> torch.arange(8, device=packed.device)) & 1
    bits = bits.reshape(*lead, pd * 8)[..., : D * bw].reshape(*lead, D, bw)
    return (bits * (1 << torch.arange(bw, device=packed.device))).sum(-1)


def _side_codes(packed, bw, D, cent, vq):
    """int8 codes the kernel's table produces for one side, and its unit."""
    _, values, unit = build_luts(cent, vq_mode=vq, bit_width=bw)
    tab = torch.round(values / unit).clamp(-127, 127)
    c = _unpack(packed, bw, D)
    if bw <= 4:  # pair table: index = lo | hi << bw
        idx = c[..., 0::2] | (c[..., 1::2] << bw)
        return tab[idx].reshape(*c.shape[:-1], D), unit
    return tab[c], unit


def _side_rows(packed, bw, D, cent, vq, predec):
    "Decodes one side and returns its codes, unit, and row factor."
    if not (predec and requant_side(bw, vq)):
        code8, unit = _side_codes(packed, bw, D, cent, vq)
        return code8, unit, torch.ones(code8.shape[:-1], device=code8.device)
    _, _, unit = build_luts(cent, vq_mode=vq, bit_width=bw)
    cells, _ = build_tab1d(cent, vq_mode=vq, bit_width=bw, unit=unit)
    x = cells.to(packed.device)[_unpack(packed, bw, D)]
    a = x.abs().amax(-1)
    inv = torch.where(a > 0, 127.0 / a, torch.zeros_like(a))
    return torch.round(x * inv[..., None]).clamp(-127, 127), unit, a * (1.0 / 127.0)


def _codec_tiles(
    sc_, vcode, vfk, k_lo, k_hi, device, policy=None, lw=None, l_down=None, dither_rows=None
):
    "Emulates the kernel's online codec walk over a tile range."
    l_down = L_DOWN if l_down is None else l_down
    policy = POLICY if policy is None else policy
    TN = DEFAULT_TILE["tile_n"]  # the kernel's codec tile: the grid moves per tile
    s_q = sc_.shape[0]
    m = torch.full((s_q, 1), -1e30, device=device)
    l = torch.zeros(s_q, 1, device=device)
    oi = torch.zeros(s_q, vcode.shape[1], device=device, dtype=torch.float64)
    for k0 in range(k_lo, k_hi, TN):
        k1 = min(k0 + TN, k_hi)
        st = sc_[:, k0:k1]
        mx = st.amax(-1, keepdim=True)
        up = mx > m
        if policy["jbound"] == 2:
            # The lift lands on the tile max ITSELF, not on
            # ceil(tile max), so the accumulator can no longer
            # follow it with a shift. The kernel's `rescale_q31` is
            # `__mulhi(v, num) << 1` with `num` the ratio in Q31 --
            # integer arithmetic, so it is spelled in int64 here
            # rather than as a float multiply. An emulation that
            # rounded where the kernel truncates would agree with
            # the specification and not with the kernel.
            r = torch.exp2(torch.clamp(m - mx, min=-126.0))
            # The clamp is on the integer, as the kernel's is: in
            # fp32 the literal 2147483647 is 2^31 itself.
            num = torch.floor(r * 2147483648.0 + 0.5).to(torch.int64).clamp(max=2**31 - 1)
            oi_up = (((oi.to(torch.int64) * num) >> 32) * 2).to(torch.float64)
            l_up, m_up = l * r, mx
        else:
            # The integer grid: the lift rounds UP so every rescale
            # of the accumulator is an exact arithmetic right shift.
            # `l` takes the TRUE delta and only the SHIFT is clamped
            # at 31 (#1111) -- they are not the same number, and
            # scaling `l` by the clamped count is what left the row
            # sum 2^(d-31) too large.
            mq = torch.ceil(mx)
            d = mq - m
            k = d.clamp(max=31)
            oi_up = torch.floor(oi * torch.exp2(-k.to(torch.float64)))
            l_up, m_up = l * torch.exp2(torch.clamp(-d, min=-126.0)), mq
        # The flush guard, on the ROW sum -- the kernel quad-reduces
        # its lanes' partials before comparing -- and only where no
        # lift fired this tile.
        fl = ~up & (l > L_FLUSH)
        # The down-move: one bit finer on a tile under half the grid, gated on
        # the row sum as the flush is.
        dn = ~up & ~fl & (mx <= m - 1.0) & (l <= l_down)
        if policy["pdown"] == 2:
            # The whole deficit less one bit, capped where l * 2^k would pass
            # 2 * L_DOWN (the kernel reads it off the row sum's exponent); a
            # tile the mask hid entirely does not move.
            room = torch.floor(torch.log2((2.0 * L_DOWN) / l.clamp_min(1e-38)))
            kd = torch.minimum((torch.floor(m - mx) - 1.0).clamp(0.0, 31.0), room).clamp_min(0.0)
            dn = ~up & ~fl & (kd >= 1.0) & (mx > -1e29)
        else:
            kd = torch.ones_like(m)
            dn = dn & bool(policy["pdown"])
        fd = torch.exp2(kd)
        oi = torch.where(up, oi_up, torch.where(fl, torch.floor(oi * 0.5), oi))
        oi = torch.where(dn, oi * fd, oi)
        l = torch.where(up, l_up, torch.where(fl, l * 0.5, torch.where(dn, l * fd, l)))
        m = torch.where(up, m_up, torch.where(fl, m + 1.0, torch.where(dn, m - kd, m)))
        p = torch.exp2(st - m)
        l = l + (p if lw is None else p * lw[k0:k1][None, :]).sum(-1, keepdim=True)
        if dither_rows is None:
            pu8 = torch.round(p * vfk[k0:k1][None, :]).to(torch.float64)
        else:
            keys = torch.arange(k0, k1, device=device, dtype=torch.int64)
            x = p.double() * vfk[k0:k1][None, :].double() + p_dither(dither_rows, keys)
            pu8 = torch.round(x.clamp_min(0.0))
        oi = oi + pu8 @ vcode[k0:k1]
    return m, l, oi


def _fresh_as_codec(fresh, b, codec_end, total, kc, ks, vc, vn, v_unit):
    "Converts a sequence's fresh chunk into codec-form data."
    fo = int(fresh["fresh_off"][b])

    def s8(x):
        a = x.abs().amax(-1)
        inv = torch.where(a > 0, 127.0 / a, torch.zeros_like(a))
        return torch.round(x * inv[..., None]).clamp(-127, 127), a

    fkc, ka = s8(fresh["fresh_key"][codec_end + fo : total + fo].float())
    fvc, va = s8(fresh["fresh_value"][codec_end + fo : total + fo].float())
    return (
        torch.cat((kc[:codec_end], fkc)),
        torch.cat((ks[:codec_end], ka * (1.0 / 127.0))),
        torch.cat((vc[:codec_end], fvc)),
        torch.cat((vn[:codec_end], va * (1.0 / 127.0) / v_unit)),
    )


def _emulate(
    q,
    kv_cache,
    block_table,
    seq_lens,
    cu_q,
    H_kv,
    cent,
    *,
    vq=False,
    fresh=None,
    k_bw=4,
    v_bw=4,
    v_cent=None,
    policy=None,
    fresh_s8=False,
    predec=False,
):
    "Emulates the kernel's arithmetic for each sequence."
    policy = POLICY if policy is None else policy

    H_q = q.shape[1]
    G = H_q // H_kv
    v_cent = cent if v_cent is None else v_cent
    layout = fused_cs_layout(H_kv, D * k_bw // 8, D * v_bw // 8, page_size=1)
    scale = 1.0 / math.sqrt(D)
    LOG2E = math.log2(math.e)
    out = torch.empty_like(q, dtype=torch.float32)
    for b in range(len(seq_lens)):
        total = int(seq_lens[b])
        qb = q[int(cu_q[b]) : int(cu_q[b + 1])].float()
        s_q = qb.shape[0]
        pages = block_table[b, : (total + BS - 1) // BS].long()
        rows = kv_cache[pages].reshape(-1, layout["total_bytes"])[:total]

        def side(off_packed, off_norm, bw, table, rows=rows, total=total):
            pd = D * bw // 8
            packed = rows[:, off_packed : off_packed + H_kv * pd].reshape(total, H_kv, pd)
            code8, unit, row = _side_rows(packed, bw, D, table, vq, predec)
            norm = (
                rows[:, off_norm : off_norm + H_kv * 2]
                .contiguous()
                .view(torch.bfloat16)
                .reshape(total, H_kv)
                .float()
            )
            return code8, norm * row, unit

        kc, kn, k_unit = side(layout["k_packed_off"], layout["k_norm_off"], k_bw, cent)
        vc, vn, v_unit = side(layout["v_packed_off"], layout["v_norm_off"], v_bw, v_cent)
        ks = kn * k_unit  # the per-key K scale the score reads (the kernel's pd_kn)
        cached = total - s_q
        codec_end = int(fresh["fresh_cached_len"][b]) if fresh else total
        seq_fresh = fresh
        if fresh and fresh_s8:
            kc, ks, vc, vn = _fresh_as_codec(fresh, b, codec_end, total, kc, ks, vc, vn, v_unit)
            codec_end, seq_fresh = total, None
        qs = qb.abs().amax(-1, keepdim=True) / 127
        qs = torch.where(qs > 0, qs, torch.ones_like(qs))
        q8 = torch.round(qb / qs).clamp(-127, 127)
        pos = torch.arange(s_q, device=q.device)[:, None] + cached
        keys = torch.arange(total, device=q.device)[None, :]
        for h in range(H_q):
            g = h // G
            s_codec = (
                (q8[:, h] @ kc[:codec_end, g].T)
                * (qs[:, h] * scale * LOG2E)
                * ks[:codec_end, g][None, :]
            )
            if seq_fresh:
                fo = int(fresh["fresh_off"][b])
                fk = fresh["fresh_key"][codec_end + fo : total + fo, g].float()
                fv = fresh["fresh_value"][codec_end + fo : total + fo, g].float()
                s_fresh = (qb[:, h] @ fk.T) * (scale * LOG2E)
                s = torch.cat((s_codec, s_fresh), dim=1)
            else:
                s = s_codec
            s = s.masked_fill(keys > pos, -1e30)
            sc_ = s[:, :codec_end]
            if codec_end > 0:
                vcode = vc[:codec_end, g].to(torch.float64)
                vref = float(vn[:codec_end, g].max())  # the per-sequence pre-pass bound
                vfk = 255.0 * vn[:codec_end, g] / vref
                m, l, oi = _codec_tiles(sc_, vcode, vfk, 0, codec_end, q.device, policy)
                o = oi.float() * (vref * v_unit / 255.0)
            else:
                m = torch.full((s_q, 1), -1e30, device=q.device)
                l = torch.zeros(s_q, 1, device=q.device)
                o = torch.zeros(s_q, D, device=q.device)
            if seq_fresh and codec_end < total:
                sf = s[:, codec_end:]
                m2 = torch.maximum(m, sf.amax(-1, keepdim=True))
                alpha = torch.exp2(m - m2)
                p2 = torch.exp2(sf - m2).to(torch.bfloat16).float()
                l = l * alpha + torch.exp2(sf - m2).sum(-1, keepdim=True)
                o = o * alpha + p2 @ fv
            out[int(cu_q[b]) : int(cu_q[b + 1]), h] = o / l
    # Return fp32 rather than rounding a second time to bf16: on constant-valued
    # inputs landing near a bf16 halfway tie, opposite-side rounding turns a <1e-5
    # fp32 difference into a full 1.0 bf16 ULP across every element at once.
    return out


def _per_seq(ref, new, cu_q):
    rows = []
    for i in range(len(cu_q) - 1):
        a = ref[int(cu_q[i]) : int(cu_q[i + 1])].float().flatten()
        b = new[int(cu_q[i]) : int(cu_q[i + 1])].float().flatten()
        cos = torch.nn.functional.cosine_similarity(a, b, dim=0).item()
        rel = ((a - b).norm() / a.norm().clamp_min(1e-12)).item()
        rows.append((cos, rel))
    return rows


@pytest.mark.parametrize(
    "seq_q,seq_kv,H_q,H_kv",
    [
        ([64], [64], 24, 4),  # pure diagonal, GQA 6 (packed rows cross token boundaries)
        ([128], [1024 + 128], 24, 4),  # cached prefix + chunk
        ([33], [1000], 24, 4),  # odd lengths, partial last tile, rows_total % TILE_M != 0
        ([16, 200, 7], [16, 700, 300], 24, 4),  # staircase batch, per-seq page tables
        ([64], [64 + 512], 8, 8),  # MHA (G=1)
        ([100], [100 + 2048], 32, 2),  # G=16, long KV
        # TP2 per-rank shard of the served 27B cell: 24/4 splits to 12/2, so
        # the GQA ratio stays 6 but the KV-head grid dimension halves.
        ([128], [1024 + 128], 12, 2),
    ],
)
def test_parity_vs_cutedsl(seq_q, seq_kv, H_q, H_kv):
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(1234, seq_q, seq_kv, H_q, H_kv, device)
    ref, new, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, H_kv, cent)
    assert torch.isfinite(new.float()).all()
    emu = _emulate(q, kv_cache, block_table, seq_lens, cu_q, H_kv, cent)
    fid = _per_seq(emu, new, cu_q)
    rows = _per_seq(ref, new, cu_q)
    print(
        f"cell q={seq_q} kv={seq_kv} Hq/Hkv={H_q}/{H_kv}: fidelity rel="
        + ",".join(f"{r:.4f}" for _, r in fid)
        + " | vs cutedsl "
        + " ".join(f"cos={c:.5f} rel={r:.4f}" for c, r in rows)
    )
    for _, rel in fid:
        assert rel <= FIDELITY_MAX, rel
    for cos, rel in rows:
        assert cos >= COS_MIN and rel <= REL_L2_MAX, (cos, rel)


@pytest.mark.parametrize(
    "seq_q,seq_kv,H_q,H_kv",
    [
        ([64], [64], 24, 4),  # first chunk: cached 0, every tile on the bf16 atom
        ([100], [100 + 1000], 24, 4),  # seam at 1000 (not a tile multiple), codec then fresh
        ([48, 200], [48 + 512, 200 + 96], 24, 4),  # batch: seams at 512 and 96
        ([64], [64 + 128], 8, 8),  # MHA
        ([100], [100 + 1000], 12, 2),  # TP2 per-rank shard, seam off a tile multiple
    ],
)
def test_hybrid_parity_vs_cutedsl(seq_q, seq_kv, H_q, H_kv):
    """Fresh-diagonal tiles run the bf16 atom unquantised; codec tiles int8."""
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(99, seq_q, seq_kv, H_q, H_kv, device)
    fresh = _fresh(q, cu_q, seq_lens, H_kv, device)
    ref, new, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, H_kv, cent, fresh=fresh)
    assert torch.isfinite(new.float()).all()
    emu = _emulate(q, kv_cache, block_table, seq_lens, cu_q, H_kv, cent, fresh=fresh)
    fid = _per_seq(emu, new, cu_q)
    rows = _per_seq(ref, new, cu_q)
    print(
        f"hybrid q={seq_q} kv={seq_kv} Hq/Hkv={H_q}/{H_kv}: fidelity rel="
        + ",".join(f"{r:.4f}" for _, r in fid)
        + " | vs cutedsl "
        + " ".join(f"cos={c:.5f} rel={r:.4f}" for c, r in rows)
    )
    for _, rel in fid:
        assert rel <= FIDELITY_MAX, rel
    for cos, rel in rows:
        assert cos >= COS_MIN and rel <= REL_L2_MAX, (cos, rel)


def test_lse_parity():
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(7, [96], [96 + 640], 24, 4, device)
    ref, new, lse_ref, lse_new = _routes(
        q, cu_q, kv_cache, block_table, seq_lens, 4, cent, lse=True
    )
    assert torch.isfinite(lse_new).all()
    err = (lse_new - lse_ref).abs().max().item()
    print(
        f"lse max abs err {err:.4f} (ref range {lse_ref.min().item():.2f}..{lse_ref.max().item():.2f})"
    )
    assert err < 0.05
    ((cos, rel),) = _per_seq(ref, new, cu_q)
    assert cos >= COS_MIN and rel <= REL_L2_MAX


def test_vq2_parity_random_codes():
    "Tests vq2 pair-index decoding on random codes."
    device = torch.device("cuda")
    from tkv.runtime.attend.prewarm import _probe_codebook

    cent = _probe_codebook(4, True).to(device).contiguous().float()
    torch.manual_seed(3)
    H_q, H_kv, s_q, total = 24, 4, 80, 80 + 400
    layout = fused_cs_layout(H_kv, D // 2, D // 2, page_size=1)
    npage = (total + BS - 1) // BS
    cache = torch.randint(
        0, 256, (npage, BS, layout["total_bytes"]), device=device, dtype=torch.uint8
    )
    norms = (
        (torch.rand(npage, BS, H_kv, device=device) * 2 + 0.25).to(torch.bfloat16).view(torch.uint8)
    )
    for off in (layout["k_norm_off"], layout["v_norm_off"]):
        cache[:, :, off : off + H_kv * 2] = norms
    table = torch.randperm(npage, device=device).int().reshape(1, npage)
    q = torch.randn(s_q, H_q, D, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
    seq_lens = torch.tensor([total], device=device, dtype=torch.int32)
    ref, new, _, _ = _routes(q, cu_q, cache, table, seq_lens, H_kv, cent, vq=True)
    ((cos, rel),) = _per_seq(ref, new, cu_q)
    print(f"vq2 cos={cos:.5f} rel={rel:.4f}")
    assert cos >= COS_MIN and rel <= REL_L2_MAX


def _check(ref, new, cu_q, tag, cos_min=COS_MIN, rel_max=REL_L2_MAX):
    assert torch.isfinite(new.float()).all()
    rows = _per_seq(ref, new, cu_q)
    print(f"{tag}: " + " ".join(f"cos={c:.5f} rel={r:.4f}" for c, r in rows))
    for cos, rel in rows:
        assert cos >= cos_min and rel <= rel_max, (tag, cos, rel)


@pytest.mark.parametrize(
    "wsl,wsr,seq_q,seq_kv",
    [
        (64, 0, [200], [200 + 1000]),  # window narrower than a tile multiple; leading tiles skipped
        (100, 0, [96, 40], [96 + 300, 40 + 500]),  # batch, per-seq skip counts
        (31, 0, [128], [128]),  # first chunk, window inside the diagonal
        (5000, 0, [64], [64 + 700]),  # window wider than the context: no effect
    ],
)
def test_sliding_window_parity(wsl, wsr, seq_q, seq_kv):
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(21, seq_q, seq_kv, 24, 4, device)
    ref, new, _, _ = _routes(
        q,
        cu_q,
        kv_cache,
        block_table,
        seq_lens,
        4,
        cent,
        window_size_left=wsl,
        window_size_right=wsr,
    )
    _check(ref, new, cu_q, f"window ({wsl},{wsr}) q={seq_q} kv={seq_kv}")


def test_non_causal_parity():
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(22, [96], [96 + 400], 24, 4, device)
    ref, new, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, 4, cent, causal=False)
    _check(ref, new, cu_q, "non-causal")


def test_learnable_sink_parity():
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(23, [80], [80 + 600], 24, 4, device)
    sink = (
        torch.randn(24, device=device) * 2
    ).float()  # natural-log logits, a few of them dominant
    ref, new, lse_ref, lse_new = _routes(
        q, cu_q, kv_cache, block_table, seq_lens, 4, cent, lse=True, learnable_sink=sink
    )
    _check(ref, new, cu_q, "sink")
    assert (lse_new - lse_ref).abs().max().item() < 0.05
    # the sink must actually change the answer
    ref0, _, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, 4, cent)
    assert (ref0.float() - ref.float()).norm() / ref.float().norm() > 1e-3


def test_ancestor_mask_parity():
    """Tree verify: M nodes per sequence, mask[i, j] = j is an ancestor of i or i itself."""
    device = torch.device("cuda")
    cent = KCENT.to(device)
    M, B = 8, 3
    q, cu_q, kv_cache, block_table, seq_lens = _cell(
        24, [M] * B, [M + 500, M + 37, M + 1200], 24, 4, device
    )
    # a binary-ish tree: parent(i) = (i - 1) // 2
    mask = torch.zeros(M, M, dtype=torch.int32)
    for i in range(M):
        j = i
        while True:
            mask[i, j] = 1
            if j == 0:
                break
            j = (j - 1) // 2
    mask = mask.to(device)
    ref, new, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, 4, cent, ancestor_mask=mask)
    _check(ref, new, cu_q, "ancestor")
    chain, _, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, 4, cent)
    assert (chain.float() - ref.float()).norm() / ref.float().norm() > 1e-3, "mask must bite"


@pytest.mark.parametrize("pdown", [0, 1])
@pytest.mark.parametrize("num_splits", [2, 4, 16])
def test_split_kv_matches_single(num_splits, pdown):
    "Checks that split-KV output matches the single-CTA walk."
    device = torch.device("cuda")
    cent = KCENT.to(device)
    B, M = 4, 8
    q, cu_q, kv_cache, block_table, seq_lens = _cell(
        25, [M] * B, [M + 2000, M + 300, M + 4100, M + 16], 24, 4, device
    )
    layout = fused_cs_layout(4, D // 2, D // 2, page_size=1)
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    kw = dict(
        num_kv_heads=4,
        layout=layout,
        k_centroids=cent,
        v_centroids=cent,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(D),
    )
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import DEFAULT_TILE, VERIFY_TILE

    tile = {**DEFAULT_TILE, "pdown": pdown}
    one = turbo_attn_int8_paged_varlen(q, kv_cache, block_table, cu_q, cu_k, tile=tile, **kw)
    many = turbo_attn_int8_paged_varlen(
        q, kv_cache, block_table, cu_q, cu_k, num_splits=num_splits, tile=tile, **kw
    )
    rel = ((one.float() - many.float()).norm() / one.float().norm()).item()
    print(f"splits={num_splits}: rel vs single {rel:.5f}")
    assert rel < 2e-3
    ref, _, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, 4, cent)
    _check(ref, many, cu_q, f"splits={num_splits} vs cutedsl")
    # The served verify build (side kernels folded into the prologue) on the
    # same split launch: its P quantisation uses a running V-norm bound, so it
    # is close to, not identical with, the default build.
    verify = turbo_attn_int8_paged_varlen(
        q,
        kv_cache,
        block_table,
        cu_q,
        cu_k,
        num_splits=num_splits,
        tile={**VERIFY_TILE, "pdown": pdown},
        **kw,
    )
    relv = ((verify.float() - one.float()).norm() / one.float().norm()).item()
    print(f"splits={num_splits} verify tile: rel vs default build {relv:.5f}")
    assert relv < 0.01
    _check(ref, verify, cu_q, f"splits={num_splits} verify tile vs cutedsl")


_RAGGED40_Q = [1 + (7 * i) % 97 for i in range(40)]
_RAGGED40_KV = [q + 100 + (13 * i) % 400 for i, q in enumerate(_RAGGED40_Q)]


@pytest.mark.parametrize(
    ("seq_q", "seq_kv", "tile", "kw"),
    [
        # B = 1: the two grid shapes are the same launch, so this is the
        # control — anything that moves here is not the batch axis.
        ([64], [64 + 1000], {}, {}),
        ([64] * 8, [64 + 900] * 8, {}, {}),  # uniform: one m-block level per batch
        ([16, 200, 7, 129], [40, 700, 33, 1000], {}, {}),  # ragged: the cu_q scan
        ([0, 65, 5, 400], [10, 65, 90, 400], {}, {}),  # a sequence with no query rows
        ([13] * 40, [213] * 40, {}, {}),  # B > 32: the scan's second lane group
        (_RAGGED40_Q, _RAGGED40_KV, {}, {}),
        ([8] * 6, [8 + 300] * 6, {}, {"num_splits": 4}),  # split-KV items on the flat index
        ([24, 7, 60], [1024, 300, 60], {"persist": 1}, {}),  # persistent CTAs stride the items
    ],
)
def test_flat_grid_matches_seqgrid(seq_q, seq_kv, tile, kw, monkeypatch):
    "Checks that flat and per-sequence grids produce identical output."
    # Split-KV pooling (ni8_pool_build) runs only on the flat grid (!seqgrid),
    # never on seqgrid=1. Disable pooling so both grids execute the exact same
    # split partition regardless of SM count (64-SM sm_86 vs 128-SM sm_89).
    monkeypatch.setenv("TKV_MTP_PREFILL_SPLIT_POOL", "0")
    _refresh_launch_flags()
    try:
        device = torch.device("cuda")
        cent = KCENT.to(device)
        H_q, H_kv = 24, 4
        q, cu_q, kv_cache, block_table, seq_lens = _cell(77, seq_q, seq_kv, H_q, H_kv, device)
        cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
        args = dict(
            num_kv_heads=H_kv,
            layout=fused_cs_layout(H_kv, D // 2, D // 2, page_size=1),
            k_centroids=cent,
            v_centroids=cent,
            vq_mode_k=False,
            vq_mode_v=False,
            softmax_scale=1.0 / math.sqrt(D),
            **kw,
        )
        # Both arms pin ``seqgrid`` explicitly: the launcher would otherwise pick
        # the per-sequence build back for B = 1 (``served_grid``) and the control
        # would compare that build with itself.
        flat = turbo_attn_int8_paged_varlen(
            q,
            kv_cache,
            block_table,
            cu_q,
            cu_k,
            tile={**DEFAULT_TILE, **tile, "seqgrid": 0},
            **args,
        )
        seqgrid = turbo_attn_int8_paged_varlen(
            q,
            kv_cache,
            block_table,
            cu_q,
            cu_k,
            tile={**DEFAULT_TILE, **tile, "seqgrid": 1},
            **args,
        )
        assert torch.isfinite(flat.float()).all()
        assert torch.equal(flat, seqgrid), (
            f"B={len(seq_q)} tile={tile} kw={kw}: "
            f"max |flat - seqgrid| = {(flat.float() - seqgrid.float()).abs().max().item()}"
        )
    finally:
        monkeypatch.undo()
        _refresh_launch_flags()


@pytest.mark.parametrize(
    "seq_q,seq_kv,H_q,H_kv", [([64], [64 + 1000], 32, 8), ([40, 9], [40 + 300, 9 + 90], 16, 4)]
)
def test_head_dim_128_parity(seq_q, seq_kv, H_q, H_kv):
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(
        26, seq_q, seq_kv, H_q, H_kv, device, head_dim=128
    )
    ref, new, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, H_kv, cent)
    _check(ref, new, cu_q, f"D=128 q={seq_q} kv={seq_kv}")
    fresh = _fresh(q, cu_q, seq_lens, H_kv, device)
    ref, new, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, H_kv, cent, fresh=fresh)
    _check(ref, new, cu_q, f"D=128 hybrid q={seq_q} kv={seq_kv}")


def _exact_attention_fp64(q, k, v, cu_q, seq_lens, causal=True):
    "Computes fp64 attention on the given bf16 inputs."
    import math as _m

    H_q, H_kv = q.shape[1], k.shape[1]
    G = H_q // H_kv
    out = torch.empty(q.shape, dtype=torch.float64, device=q.device)
    for b in range(len(seq_lens)):
        lo, hi = int(cu_q[b]), int(cu_q[b + 1])
        s_q = hi - lo
        total = int(seq_lens[b])
        qb, kb, vb = q[lo:hi].double(), k[lo:hi].double(), v[lo:hi].double()
        for h in range(H_q):
            g = h // G
            s = (qb[:, h] @ kb[:, g].T) / _m.sqrt(q.shape[2])
            pos = torch.arange(s_q, device=q.device)[:, None] + (total - s_q)
            keys = torch.arange(s_q, device=q.device)[None, :] + (total - s_q)
            s = s.masked_fill(keys > pos, -float("inf"))
            out[lo:hi, h] = torch.softmax(s, dim=-1) @ vb[:, g]
    return out


@pytest.mark.parametrize("seq_q,H_q,H_kv", [([64], 24, 4), ([200, 37], 24, 4), ([128], 8, 8)])
def test_fresh_only_adds_no_error(seq_q, H_q, H_kv):
    "Checks fresh-only output against exact attention."
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(31, seq_q, seq_q, H_q, H_kv, device)
    fresh = _fresh(q, cu_q, seq_lens, H_kv, device)
    ref, new, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, H_kv, cent, fresh=fresh)
    exact = _exact_attention_fp64(q, fresh["fresh_key"], fresh["fresh_value"], cu_q, seq_lens)
    e_ref = ((ref.double() - exact).norm() / exact.norm()).item()
    e_new = ((new.double() - exact).norm() / exact.norm()).item()
    e_out = ((exact.to(torch.bfloat16).double() - exact).norm() / exact.norm()).item()
    print(
        f"fresh-only q={seq_q}: err vs fp64 exact: cutedsl={e_ref:.5f} native={e_new:.5f} (bf16 output rounding alone {e_out:.5f})"
    )
    assert e_new <= e_ref * 1.15 + 1e-4, (e_new, e_ref)


@pytest.mark.parametrize(
    "seq_q,seq_kv", [([128], [1024 + 128]), ([16, 200, 7], [16, 700, 300]), ([100], [100 + 2048])]
)
@pytest.mark.parametrize("pdown", [0, 1, 2])
def test_each_down_move_setting_matches_its_own_emulation(seq_q, seq_kv, pdown):
    "Checks each down-move setting against its own emulation."
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(1234, seq_q, seq_kv, 24, 4, device)
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    new = turbo_attn_int8_paged_varlen(
        q,
        kv_cache,
        block_table,
        cu_q,
        cu_k,
        num_kv_heads=4,
        layout=fused_cs_layout(4, D // 2, D // 2, page_size=1),
        k_centroids=cent,
        v_centroids=cent,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(D),
        tile={**DEFAULT_TILE, "pdown": pdown},
    )
    assert torch.isfinite(new.float()).all()
    policy = scale_policy({"pdown": pdown})
    emu = _emulate(q, kv_cache, block_table, seq_lens, cu_q, 4, cent, policy=policy)
    for _, rel in _per_seq(emu, new, cu_q):
        assert rel <= FIDELITY_MAX, (pdown, rel)


@pytest.mark.parametrize("seq_q,seq_kv", [([128], [1024 + 128]), ([100], [100 + 2048])])
@pytest.mark.parametrize("predec", [0, 1])
@pytest.mark.parametrize("jbound", [0, 2])
def test_each_lift_matches_its_own_emulation(seq_q, seq_kv, predec, jbound):
    "Checks each lift setting against its own emulation."
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(4321, seq_q, seq_kv, 24, 4, device)
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    tile = {**(PREDEC_TILE if predec else DEFAULT_TILE), "jbound": jbound}
    new = turbo_attn_int8_paged_varlen(
        q,
        kv_cache,
        block_table,
        cu_q,
        cu_k,
        num_kv_heads=4,
        layout=fused_cs_layout(4, D // 2, D // 2, page_size=1),
        k_centroids=cent,
        v_centroids=cent,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(D),
        tile=tile,
    )
    assert torch.isfinite(new.float()).all()
    emu = _emulate(q, kv_cache, block_table, seq_lens, cu_q, 4, cent, policy=scale_policy(tile))
    for _, rel in _per_seq(emu, new, cu_q):
        assert rel <= FIDELITY_MAX, (jbound, predec, rel)


def test_flush_guard_holds_the_accumulator_on_flat_attention():
    "Checks that the flush guard prevents accumulator overflow."
    device = torch.device("cuda")
    cent = KCENT.to(device)
    total, H_q, H_kv = 8 * 16384, 6, 1
    q, cu_q, kv_cache, block_table, seq_lens = _cell(7, [16], [total], H_q, H_kv, device)
    q = q * 1e-4
    kv_cache[:] = kv_cache[int(block_table[0, 0]), 0]
    # every V code at the codebook's extreme, so each term of O is as large as
    # the LUT allows and they all share a sign
    lay = fused_cs_layout(H_kv, D // 2, D // 2, page_size=1)
    kv_cache[..., lay["v_packed_off"] : lay["v_packed_off"] + H_kv * D // 2] = 0xFF
    ref, new, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, H_kv, cent)
    assert torch.isfinite(new.float()).all()
    # Run the emulation single-threaded on CPU: it multiplies thousands of tiny
    # tiles, and starting the host's entire thread pool for each can exhaust the
    # worker's ten-minute budget.
    previous_threads = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        emu = _emulate(
            q.cpu(), kv_cache.cpu(), block_table.cpu(), seq_lens.cpu(), cu_q.cpu(), H_kv, cent.cpu()
        ).to(device)
    finally:
        torch.set_num_threads(previous_threads)
    ((_, rel),) = _per_seq(emu, new, cu_q)
    ((cos_r, rel_r),) = _per_seq(ref, new, cu_q)
    print(
        f"flat {total} keys: rel vs emulation {rel:.5f}, vs cutedsl cos={cos_r:.5f} rel={rel_r:.5f}"
    )
    # Every output element here is the same constant scalar (no RMS averaging across
    # elements), so bf16 output rounding on `new` alone contributes up to 0.5 bf16 ULP
    # (0.5 / 128 = 0.00390625) on top of fp32 emulation error.
    assert rel <= FIDELITY_MAX + 0.5 / 128, rel
    assert cos_r >= COS_MIN and rel_r <= REL_L2_MAX, (cos_r, rel_r)


def test_flag_routes_and_falls_back(monkeypatch, caplog):
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(11, [40], [40 + 300], 24, 4, device)
    ref, new, _, _ = _routes(q, cu_q, kv_cache, block_table, seq_lens, 4, cent)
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
        causal=True,
        softmax_scale=1.0 / math.sqrt(D),
    )
    monkeypatch.setenv("TKV_PREFILL_INT8", "1")
    _refresh_launch_flags()  # the launch reads its snapshot
    # Like with like: ``new`` is the unsplit direct launch, and the served entry
    # would auto-split this under-filled grid. The split route has its own
    # bitwise routing check (test_turbo_attn_int8_split).
    monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", "1")
    _refresh_launch_flags()  # the launch reads its snapshot
    routed = turbo_prefill_from_paged_cache_varlen(q, kv_cache, **common)
    assert torch.equal(routed, new), "flag on: served entry must hit the native kernel bitwise"
    # unsupported shape (an unserved head_dim, simulated) -> CuTeDSL, bitwise, with the reason logged
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as mod

    caplog.set_level("INFO", logger=mod.__name__)
    monkeypatch.setattr(mod, "HEAD_DIMS", (512,))
    wref = turbo_prefill_from_paged_cache_varlen(q, kv_cache, **common)
    monkeypatch.setenv("TKV_PREFILL_INT8", "0")
    _refresh_launch_flags()  # the launch reads its snapshot
    wref_off = turbo_prefill_from_paged_cache_varlen(q, kv_cache, **common)
    assert torch.equal(wref, wref_off)
    assert any(
        record.name == mod.__name__
        and record.levelname == "INFO"
        and "[tkv turbo_attn_int8] fallback to CuTeDSL prefill:" in record.getMessage()
        for record in caplog.records
    )


def test_reference_cannot_route_through_int8(monkeypatch):
    "Verifies that the parity reference does not use the int8 route."
    from unittest import mock

    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ni8

    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(11, [40], [40 + 300], 24, 4, device)
    kw = dict(
        seq_lens=seq_lens,
        block_table=block_table,
        cu_seqlens_q=cu_q,
        num_kv_heads=4,
        head_dim=D,
        k_packed_dim=D // 2,
        v_packed_dim=D // 2,
        k_centroids=cent,
        v_centroids=cent,
        causal=True,
        softmax_scale=1.0 / math.sqrt(D),
    )
    monkeypatch.setenv("TKV_PREFILL_INT8", "1")
    _refresh_launch_flags()  # the launch reads its snapshot
    with mock.patch.object(ni8, "turbo_attn_int8_paged_varlen", _int8_tripwire):
        with pytest.raises(_Int8RouteTaken):
            turbo_prefill_from_paged_cache_varlen(q, kv_cache, **kw)
    ref = _cutedsl_reference(q, kv_cache, **kw)
    int8 = turbo_prefill_from_paged_cache_varlen(q, kv_cache, **kw)
    assert not torch.equal(ref, int8), "reference and int8 route produced identical bits"


def test_unsupported_reasons_cpu():
    base = dict(
        head_dim=256,
        k_packed_dim=128,
        v_packed_dim=128,
        k_bit_width=4,
        v_bit_width=4,
        causal=True,
        window_size_left=None,
        window_size_right=None,
        learnable_sink=None,
        ancestor_mask=None,
        num_splits=1,
        hybrid=False,
        q_dtype=torch.bfloat16,
    )
    assert turbo_attn_int8_unsupported_reason(**base) is None
    assert "head_dim" in turbo_attn_int8_unsupported_reason(**{**base, "head_dim": 512})
    assert turbo_attn_int8_unsupported_reason(**{**base, "num_splits": 8}) is None
    # A split launch folds the sink at the combine (one extra split, O = 0).
    assert (
        turbo_attn_int8_unsupported_reason(
            **{**base, "num_splits": 8, "learnable_sink": torch.zeros(4)}
        )
        is None
    )
    assert turbo_attn_int8_unsupported_reason(**{**base, "hybrid": True}) is None


def _random_cache(seed, H_kv, k_bw, v_bw, total, device, head_dim=D):
    """Random codes + random norms are a valid packed stream at every width."""
    torch.manual_seed(seed)
    layout = fused_cs_layout(H_kv, head_dim * k_bw // 8, head_dim * v_bw // 8, page_size=1)
    npage = (total + BS - 1) // BS
    cache = torch.randint(
        0, 256, (npage, BS, layout["total_bytes"]), device=device, dtype=torch.uint8
    )
    norms = (
        (torch.rand(npage, BS, H_kv, device=device) * 2 + 0.25).to(torch.bfloat16).view(torch.uint8)
    )
    for off in (layout["k_norm_off"], layout["v_norm_off"]):
        cache[:, :, off : off + H_kv * 2] = norms
    table = torch.randperm(npage, device=device).int().reshape(1, npage)
    return cache, table


@pytest.mark.parametrize(
    "k_bw,v_bw,vq",
    [
        (2, 2, False),
        (3, 3, False),
        (5, 5, False),
        (6, 6, False),
        (7, 7, False),
        (8, 8, False),
        (3, 5, False),
        (6, 2, False),
        (8, 3, False),
        (2, 2, True),
        (3, 3, True),
        (4, 3, True),
        (3, 4, True),
    ],
)
def test_codec_width_parity(k_bw, v_bw, vq):
    "Tests codec-width decoding and arithmetic parity on random codes."
    device = torch.device("cuda")
    from tkv.runtime.attend.prewarm import _probe_codebook

    kc = _probe_codebook(k_bw, vq).to(device).contiguous().float()
    vc = _probe_codebook(v_bw, vq).to(device).contiguous().float()
    H_q, H_kv, s_q, total = 24, 4, 72, 72 + 520
    cache, table = _random_cache(41 + k_bw * 8 + v_bw, H_kv, k_bw, v_bw, total, device)
    torch.manual_seed(5)
    q = torch.randn(s_q, H_q, D, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
    seq_lens = torch.tensor([total], device=device, dtype=torch.int32)
    ref, new, _, _ = _routes(
        q, cu_q, cache, table, seq_lens, H_kv, kc, vq=vq, k_bw=k_bw, v_bw=v_bw, v_cent=vc
    )
    emu = _emulate(
        q, cache, table, seq_lens, cu_q, H_kv, kc, vq=vq, k_bw=k_bw, v_bw=v_bw, v_cent=vc
    )
    ((_, fid),) = _per_seq(emu, new, cu_q)
    ((cos, rel),) = _per_seq(ref, new, cu_q)
    print(
        f"width k{k_bw}v{v_bw} vq={vq}: fidelity rel={fid:.4f} | vs cutedsl cos={cos:.5f} rel={rel:.4f}"
    )
    assert fid <= FIDELITY_MAX, fid
    assert cos >= COS_MIN and rel <= REL_L2_MAX, (cos, rel)


def test_codec_width_hybrid_and_d128():
    device = torch.device("cuda")
    from tkv.runtime.attend.prewarm import _probe_codebook

    for head_dim, k_bw, v_bw in ((128, 5, 5), (256, 6, 3)):
        kc = _probe_codebook(k_bw, False).to(device).contiguous().float()
        vc = _probe_codebook(v_bw, False).to(device).contiguous().float()
        H_q, H_kv, s_q, total = 16, 4, 48, 48 + 300
        cache, table = _random_cache(7 + k_bw, H_kv, k_bw, v_bw, total, device, head_dim=head_dim)
        torch.manual_seed(6)
        q = torch.randn(s_q, H_q, head_dim, device=device, dtype=torch.bfloat16) * 0.5
        cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
        seq_lens = torch.tensor([total], device=device, dtype=torch.int32)
        fresh = _fresh(q, cu_q, seq_lens, H_kv, device)
        ref, new, _, _ = _routes(
            q, cu_q, cache, table, seq_lens, H_kv, kc, k_bw=k_bw, v_bw=v_bw, v_cent=vc, fresh=fresh
        )
        _check(ref, new, cu_q, f"width k{k_bw}v{v_bw} D={head_dim} hybrid")


def test_lut_contract_cpu():
    k_lut, v_lut, unit = build_luts(KCENT, vq_mode=False, bit_width=4)
    assert v_lut.shape == (256, 2)
    # byte 0x3A -> low nibble 0xA, high nibble 0x3
    assert v_lut[0x3A, 0].item() == pytest.approx(KCENT[0xA].item())
    assert v_lut[0x3A, 1].item() == pytest.approx(KCENT[0x3].item())
    bits = int(k_lut[0x3A].item()) & 0xFFFF
    lo = (bits & 0xFF) - 256 * ((bits & 0x80) != 0)
    hi = (bits >> 8) - 256 * ((bits & 0x8000) != 0)
    assert lo == round(KCENT[0xA].item() / unit) and hi == round(KCENT[0x3].item() / unit)
    assert 1.85 / 127 <= unit <= 1.85 / 64  # searched unit, codes stay within int8
