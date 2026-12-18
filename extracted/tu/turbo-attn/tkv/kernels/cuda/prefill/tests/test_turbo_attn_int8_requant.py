# SPDX-License-Identifier: Apache-2.0
"Tests row-wise requantization in pre-decoded attention kernels."

from __future__ import annotations

import math
import pathlib
import re

import pytest
import torch

from tkv.core import compute_codebook
from tkv.kernels.cuda.prefill import turbo_attn_int8 as _ti8
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import (
    FIDELITY_MAX,
    D,
    _emulate,
    _fresh,
    _per_seq,
    _random_cache,
)
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_predec import _predec_engaged
from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
    DEFAULT_TILE,
    PREDEC_TILE,
    RQ_MIN_BITS,
    build_luts,
    build_tab1d,
    requant_side,
    turbo_attn_int8_paged_varlen,
)
from tkv.kernels.cuda_compress_store import fused_cs_layout

_CU = (pathlib.Path(__file__).resolve().parents[1] / "_turbo_attn_int8.cu").read_text()
_GPU = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")
IN_LOOP = {**DEFAULT_TILE, "predec": 0, "stages": 2}


def _distinct_codes(bw: int, head_dim: int) -> int:
    cent = torch.tensor(compute_codebook(bw, head_dim)[0])
    _, _, unit = build_luts(cent, vq_mode=False, bit_width=bw)
    return torch.round(cent / unit).clamp(-127, 127).unique().numel()


def test_rq_min_bits_is_the_kernels():
    (cu,) = re.findall(r"constexpr int RQ_MIN_BITS = (\d+);", _CU)
    assert int(cu) == RQ_MIN_BITS


@pytest.mark.parametrize("head_dim", [128, 256])
def test_requant_covers_every_collapsed_table(head_dim):
    "Checks requantization thresholds across codebook tables."
    for bw in range(2, 9):
        n = _distinct_codes(bw, head_dim)
        assert (n < 2**bw) == (bw >= 7), (bw, n)
        if n < 2**bw:
            assert requant_side(bw, False), bw
        assert requant_side(bw, False) == (bw >= RQ_MIN_BITS)
    assert RQ_MIN_BITS == 6
    for bw in (2, 3, 4):
        assert not requant_side(bw, True)


def test_cell_table_is_the_centroids_in_lut_units():
    cent = torch.tensor(compute_codebook(8, 128)[0])
    _, _, unit = build_luts(cent, vq_mode=False, bit_width=8)
    cells, kind = build_tab1d(cent, vq_mode=False, bit_width=8, unit=unit)
    assert kind == _ti8.DEC_LUT and cells.dtype == torch.float32 and cells.numel() == 256
    torch.testing.assert_close(cells, cent / unit, rtol=0, atol=0)
    assert build_tab1d(cent[::8].contiguous(), vq_mode=False, bit_width=5, unit=unit) == (
        None,
        _ti8.DEC_LUT,
    )


def _launch(q, cache, table, cu_q, cu_k, H_kv, kc, vc, k_bw, v_bw, tile, head_dim, **kw):
    return turbo_attn_int8_paged_varlen(
        q,
        cache,
        table,
        cu_q,
        cu_k,
        num_kv_heads=H_kv,
        layout=fused_cs_layout(H_kv, head_dim * k_bw // 8, head_dim * v_bw // 8, page_size=1),
        k_centroids=kc,
        v_centroids=vc,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(head_dim),
        k_bit_width=k_bw,
        v_bit_width=v_bw,
        tile=tile,
        **kw,
    )


@pytest.fixture
def _bf16_fresh(monkeypatch):
    monkeypatch.setenv("TKV_PREFILL_INT8_FRESH_S8", "0")
    _ti8.refresh_env_cache()
    yield
    monkeypatch.undo()
    _ti8.refresh_env_cache()


@_GPU
@pytest.mark.parametrize(
    ("k_bw", "v_bw", "hybrid"),
    [
        (8, 8, False),
        (7, 7, False),
        (6, 6, False),
        (8, 3, False),
        (3, 8, False),
        (5, 7, False),
        (7, 5, False),
        (8, 8, True),
    ],
)
def test_requant_matches_its_emulation(_bf16_fresh, k_bw, v_bw, hybrid):
    "Checks pre-decoded requantization against its emulation."
    device = torch.device("cuda")
    from tkv.runtime.attend.prewarm import probe_codebook

    kc = probe_codebook(k_bw, False).to(device).contiguous().float()
    vc = probe_codebook(v_bw, False).to(device).contiguous().float()
    H_q, H_kv, s_q, total = 24, 4, 72, 72 + 520
    cache, table = _random_cache(17 + k_bw * 8 + v_bw, H_kv, k_bw, v_bw, total, device)
    torch.manual_seed(9)
    q = torch.randn(s_q, H_q, D, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
    seq_lens = torch.tensor([total], device=device, dtype=torch.int32)
    cu_k = torch.tensor([0, total], device=device, dtype=torch.int32)
    fresh = _fresh(q, cu_q, seq_lens, H_kv, device) if hybrid else {}
    with _predec_engaged(f"k{k_bw}v{v_bw}"):
        new = _launch(
            q, cache, table, cu_q, cu_k, H_kv, kc, vc, k_bw, v_bw, PREDEC_TILE, D, **fresh
        )
    old = _launch(q, cache, table, cu_q, cu_k, H_kv, kc, vc, k_bw, v_bw, IN_LOOP, D, **fresh)
    emu_kw = dict(k_bw=k_bw, v_bw=v_bw, v_cent=vc, fresh=fresh or None)
    emu = _emulate(q, cache, table, seq_lens, cu_q, H_kv, kc, predec=True, **emu_kw)
    emu_lut = _emulate(q, cache, table, seq_lens, cu_q, H_kv, kc, **emu_kw)
    ((_, fid),) = _per_seq(emu, new, cu_q)
    ((_, fid_lut),) = _per_seq(emu_lut, old, cu_q)
    ((_, cross),) = _per_seq(emu_lut, new, cu_q)
    print(f"k{k_bw}v{v_bw} hybrid={hybrid}: fidelity {fid:.5f} (in-loop vs LUT {fid_lut:.5f}, "
          f"predec vs LUT {cross:.5f})")  # fmt: skip
    assert fid <= FIDELITY_MAX, fid
    assert fid_lut <= FIDELITY_MAX, fid_lut
    # The emulation must tell the two decodes apart, or the requant path did
    # not run and this compared the LUT with itself.
    assert fid < cross, (fid, cross)


def _codec_cache(k_bw, v_bw, T, H_q, H_kv, head_dim, device, seed=3):
    "Builds a codec-stored cache and returns its decoded rows."
    from tkv import TkvCodec
    from tkv.core import packed_dim
    from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import _unpack
    from tkv.runtime.attention import TKVCore

    # Draw on CPU so every GPU architecture (different SM counts -> different
    # CUDA Philox grids) exercises the exact same deterministic dataset.
    g = torch.Generator().manual_seed(seed)
    k = torch.randn(T, H_kv, head_dim, generator=g).to(device)
    k[..., :: head_dim // 8] *= 6.0
    v = torch.randn(T, H_kv, head_dim, generator=g).to(device)
    q = torch.randn(T, H_q, head_dim, generator=g).to(device)
    q[..., :: head_dim // 8] *= 3.0
    k, v, q = (x.to(torch.bfloat16) for x in (k, v, q))
    codec = TkvCodec(head_dim=head_dim, k_bit_width=k_bw, v_bit_width=v_bw, device="cuda")
    core = TKVCore(codec, head_dim, H_kv, H_q, k_bw, v_bw, (), device=device)
    kpd, vpd = packed_dim(k_bw, head_dim), packed_dim(v_bw, head_dim)
    lay = fused_cs_layout(H_kv, kpd, vpd, page_size=1)
    pages = (T + 15) // 16
    cache = torch.zeros(pages, 16, lay["total_bytes"], device=device, dtype=torch.uint8)
    core.compress_store(k, v, cache, torch.arange(T, device=device, dtype=torch.int64))
    rows = cache.reshape(pages * 16, -1)[:T]

    def decoded(off_p, off_n, pd, bw, cent):
        codes = _unpack(rows[:, off_p : off_p + H_kv * pd].reshape(T, H_kv, pd), bw, head_dim)
        norm = rows[:, off_n : off_n + H_kv * 2].contiguous().view(torch.bfloat16)
        return cent.double()[codes] * norm.reshape(T, H_kv, 1).double()

    kc, vc = codec.k_centroids.float().to(device), codec.v_centroids.float().to(device)
    kd = decoded(lay["k_packed_off"], lay["k_norm_off"], kpd, k_bw, kc)
    vd = decoded(lay["v_packed_off"], lay["v_norm_off"], vpd, v_bw, vc)
    table = torch.arange(pages, device=device, dtype=torch.int32).view(1, -1)
    return codec.rotate_query(q), cache, table, kc, vc, kd, vd


def _fp64_attention(q, k, v, causal_off):
    M, H_q, head_dim = q.shape
    G = H_q // k.shape[1]
    keys = torch.arange(k.shape[0], device=q.device)[None, :]
    mask = keys > torch.arange(M, device=q.device)[:, None] + causal_off
    out = torch.empty(q.shape, dtype=torch.float64, device=q.device)
    for h in range(H_q):
        s = (q[:, h].double() @ k[:, h // G].T) / math.sqrt(head_dim)
        out[:, h] = torch.softmax(s.masked_fill(mask, -math.inf), -1) @ v[:, h // G]
    return out


def _rel(a, b):
    a, b = a.double().flatten(), b.double().flatten()
    return float((a - b).norm() / b.norm())


@_GPU
@pytest.mark.parametrize(
    ("k_bw", "v_bw", "head_dim"),
    [(8, 8, 128), (7, 7, 128), (8, 4, 128), (8, 8, 256), (6, 6, 128), (6, 4, 128), (5, 5, 128)],
)
def test_requant_is_closer_to_the_decoded_cache(k_bw, v_bw, head_dim):
    "Compares pre-decoded and in-loop attention against decoded-cache reference attention."
    device = torch.device("cuda")
    T, M, H_q, H_kv = 1536, 512, 16, 4
    q, cache, table, kc, vc, kd, vd = _codec_cache(k_bw, v_bw, T, H_q, H_kv, head_dim, device)
    q = q[T - M :].contiguous()
    cu_q = torch.tensor([0, M], device=device, dtype=torch.int32)
    cu_k = torch.tensor([0, T], device=device, dtype=torch.int32)

    def run(tile):
        return _launch(q, cache, table, cu_q, cu_k, H_kv, kc, vc, k_bw, v_bw, tile, head_dim)

    with _predec_engaged(f"k{k_bw}v{v_bw} d{head_dim}"):
        new = run(PREDEC_TILE)
    old = run(IN_LOOP)
    ref = _fp64_attention(q, kd, vd, T - M)
    rel_new, rel_old = _rel(new, ref), _rel(old, ref)
    print(
        f"k{k_bw}v{v_bw} d{head_dim}: vs decoded cache predec {rel_new:.5f} in-loop {rel_old:.5f}"
    )
    if not (requant_side(k_bw, False) or requant_side(v_bw, False)):
        assert torch.equal(new, old)
        return
    # A collapsed table (>= 7 bits) loses whole cells; at 6 bits the row grid
    # is only somewhat finer than the table's, and when only one side is 6-bit
    # (e.g. k6v4) the un-requantized 4-bit side + Q/P/bf16 floor caps the gain.
    both_requant = requant_side(k_bw, False) and requant_side(v_bw, False)
    bound = 0.85 if max(k_bw, v_bw) >= 7 else (0.95 if both_requant else 0.98)
    assert rel_new <= bound * rel_old, (rel_new, rel_old)
