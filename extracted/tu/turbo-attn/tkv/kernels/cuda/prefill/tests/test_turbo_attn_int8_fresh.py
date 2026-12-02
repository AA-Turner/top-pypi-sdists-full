# SPDX-License-Identifier: Apache-2.0
"Tests fidelity, accuracy, and API behavior of fresh-quantized int8 attention."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import (
    FIDELITY_MAX,
    L_DOWN_FRESH,
    _codec_tiles,
)
from tkv.kernels.cuda.prefill.turbo_attn_int8_fresh import (
    fresh_scratch_bytes,
    turbo_attn_int8_fresh_varlen,
)
from tkv.runtime.attend.fresh_quantized import (
    attend_fresh_quantized,
    attention_reference,
    codec_rows,
    hadamard,
    smoothing_sample,
)

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")
LOG2E = math.log2(math.e)
DEV = "cuda"


def _inputs(lens_q, lens_k, hq, hkv, d=128, seed=0, outliers=True):
    "Creates packed, DiT-like Q/K/V inputs."
    g = torch.Generator().manual_seed(seed)
    nq, nk = sum(lens_q), sum(lens_k)

    def normed(n, h):
        x = torch.randn(n, h, d, generator=g)
        w = torch.ones(d)
        if outliers:
            idx = torch.randperm(d, generator=g)[:6]
            x[..., idx] += torch.randn(h, 6, generator=g) * 3
            w[idx] = torch.linspace(2, 4, 6)
        return torch.nn.functional.rms_norm(x, (d,), w, 1e-6)

    q, k = normed(nq, hq), normed(nk, hkv)
    v = torch.randn(nk, hkv, d, generator=g)
    if outliers:
        v = v * torch.empty(nk, hkv, 1).log_normal_(0.0, 1.0, generator=g)
    cu_q = torch.tensor([0, *torch.tensor(lens_q).cumsum(0).tolist()], dtype=torch.int32)
    cu_k = torch.tensor([0, *torch.tensor(lens_k).cumsum(0).tolist()], dtype=torch.int32)
    return (
        *(x.to(DEV).bfloat16() for x in (q, k, v)),
        cu_q.to(DEV),
        cu_k.to(DEV),
        max(lens_k),
    )


def _s8(x):
    a = x.abs().amax(-1)
    inv = torch.where(a > 0, 127.0 / a, torch.zeros_like(a))
    return torch.round(x * inv[..., None]).clamp(-127, 127), a


def _emulate_fresh(q, k, v, cu_q, cu_k, causal=False, k_bits=4, v_bits=4):
    """The fresh build's arithmetic per segment (module docstring), bf16 out."""
    d = q.shape[-1]
    g = q.shape[1] // k.shape[1]
    h = hadamard(d, q.device)
    rn = 1.0 / math.sqrt(d)
    scale = d**-0.5
    out = torch.zeros(q.shape, dtype=torch.float32, device=q.device)
    bq, bk = cu_q.tolist(), cu_k.tolist()
    for b in range(len(bq) - 1):
        qb, kb, vb = (
            q[bq[b] : bq[b + 1]].float(),
            k[bk[b] : bk[b + 1]].float(),
            v[bk[b] : bk[b + 1]].float(),
        )
        s_q, n = qb.shape[0], kb.shape[0]
        if s_q == 0 or n == 0:
            continue
        sample = smoothing_sample(n, d)
        mean = kb[sample].sum(0) / len(sample)
        # The kernel's unnormalised transform with 1/sqrt(D) in the row scale.
        q8, qa = _s8(qb @ h / rn)
        kc, ks = codec_rows((kb - mean) @ h, k_bits)
        vc, vn = codec_rows(vb @ h, v_bits)
        ks, vn = ks[..., 0], vn[..., 0]
        qs = qa / 127 * rn
        qs = torch.where(qa > 0, qs, torch.full_like(qs, rn / 127))
        pos = torch.arange(s_q, device=q.device)[:, None] + (n - s_q)
        keys = torch.arange(n, device=q.device)[None, :]
        for hh in range(q.shape[1]):
            kv = hh // g
            s = (q8[:, hh] @ kc[:, kv].T) * (qs[:, hh, None] * scale * LOG2E) * ks[None, :, kv]
            if causal:
                s = s.masked_fill(keys > pos, -1e30)
            # The V scale rides in the score: + log2(vn / vref), P = 255 p',
            # and the row sum takes p' * vref / vn.
            vk = vn[:, kv].clamp_min(1e-18)
            vref = float(vk.max())
            s = s + torch.log2(vk / vref)[None, :]
            vfk = torch.full_like(vk, 255.0)
            rows = (bq[b] + torch.arange(s_q, device=q.device, dtype=torch.int64)) * q.shape[1] + hh
            m, l, oi = _codec_tiles(
                s, vc[:, kv].double(), vfk, 0, n, q.device, lw=vref / vk,
                l_down=L_DOWN_FRESH, dither_rows=rows,
            )  # fmt: skip
            o = oi.float() * (vref / 255.0) / l
            out[bq[b] : bq[b + 1], hh] = o @ h
    return out.to(torch.bfloat16)


def _rel(ref, new, cu):
    rows = []
    b = cu.tolist()
    for i in range(len(b) - 1):
        a, c = ref[b[i] : b[i + 1]].float().flatten(), new[b[i] : b[i + 1]].float().flatten()
        if a.numel() == 0:
            continue
        cos = torch.nn.functional.cosine_similarity(a, c, dim=0).item()
        rows.append((cos, ((a - c).norm() / a.norm().clamp_min(1e-12)).item()))
    return rows


CELLS = [
    # (lens_q, lens_k, Hq, Hkv, D, causal)
    ([300], [300], 8, 8, 128, False),  # one segment, partial last tile
    ([80, 1024], [80, 1024], 24, 24, 128, False),  # FLUX per-mode streams
    ([17, 0, 333, 64], [17, 0, 333, 64], 8, 8, 128, False),  # empty and odd segments
    ([200, 50], [700, 50], 8, 2, 128, False),  # cross lengths (queries = last keys), GQA 4
    ([257, 64], [257, 64], 8, 8, 128, True),  # causal
    ([300], [300], 4, 4, 256, False),  # head_dim 256
]


#: (k_bits, v_bits) -> a floor on the cosine to fp32 attention on these
#: synthetic outlier inputs: a gross-failure guard. What holds the kernel to its
#: format is the fidelity gate and "no further from fp32 than its emulation".
WIDTH_COS = {(4, 4): 0.96, (8, 8): 0.999, (6, 4): 0.99, (3, 3): 0.92, (2, 2): 0.75, (5, 7): 0.995}


@pytest.mark.parametrize("lens_q,lens_k,hq,hkv,d,causal", CELLS)
def test_fresh_matches_its_emulation(lens_q, lens_k, hq, hkv, d, causal):
    _check_cell(lens_q, lens_k, hq, hkv, d, causal, 4, 4)


@pytest.mark.parametrize("k_bits,v_bits", [w for w in WIDTH_COS if w != (4, 4)])
def test_every_codec_width(k_bits, v_bits):
    _check_cell([80, 1024], [80, 1024], 8, 8, 128, False, k_bits, v_bits)


def _check_cell(lens_q, lens_k, hq, hkv, d, causal, k_bits, v_bits):
    q, k, v, cu_q, cu_k, mk = _inputs(lens_q, lens_k, hq, hkv, d)
    new = turbo_attn_int8_fresh_varlen(
        q, k, v, cu_q, cu_k, max_seqlen_k=mk, causal=causal, k_bits=k_bits, v_bits=v_bits
    )
    assert torch.isfinite(new.float()).all()
    emu = _emulate_fresh(q, k, v, cu_q, cu_k, causal, k_bits, v_bits)
    ref = attention_reference(q, k, v, cu_seqlens=cu_q, cu_seqlens_k=cu_k, causal=causal)
    fid, acc, fmt = _rel(emu, new, cu_q), _rel(ref, new, cu_q), _rel(ref, emu, cu_q)
    print(
        f"k{k_bits}v{v_bits} fidelity rel {[f'{r:.4f}' for _, r in fid]} | vs fp32 "
        f"{[f'{c:.5f}/{r:.4f}' for c, r in acc]} | emulation vs fp32 {[f'{c:.5f}' for c, _ in fmt]}"
    )
    # At 2 bits a near-tie at one of only 3 cell boundaries flips a whole cell
    # (fp32 rotation order differs between torch and the kernel's butterflies).
    fid_max = FIDELITY_MAX * (2 if min(k_bits, v_bits) == 2 else 1)
    for _, rel in fid:
        assert rel <= fid_max, rel
    for (cos, _), (cos_fmt, _) in zip(acc, fmt, strict=True):
        assert cos >= WIDTH_COS[(k_bits, v_bits)] and cos >= cos_fmt - 1e-3, (
            k_bits,
            v_bits,
            cos,
            cos_fmt,
        )


def test_smoothing_is_exact_under_softmax():
    "Checks that shared key offsets are removed before quantization."
    q, k, v, cu, _, mk = _inputs([512], [512], 8, 8, outliers=False)
    shift = torch.zeros_like(k[:1]).float()
    shift[..., :8] = 40.0
    base = turbo_attn_int8_fresh_varlen(q, k, v, cu, cu, max_seqlen_k=mk)
    # The shifted keys are bf16 too: at 40 their rounding step is 0.25, which moves the
    # exact attention itself, so each run is held against the reference of its own input.
    k_moved = (k.float() + shift).bfloat16()
    moved = turbo_attn_int8_fresh_varlen(q, k_moved, v, cu, cu, max_seqlen_k=mk)
    ref = attention_reference(q, k, v, cu_seqlens=cu)
    ref_moved = attention_reference(q, k_moved, v, cu_seqlens=cu)
    (cb, rb), (cm, rm) = _rel(ref, base, cu)[0], _rel(ref_moved, moved, cu)[0]
    assert cm >= cb - 0.002 and rm <= 1.25 * rb + 0.005, (cb, rb, cm, rm)


def test_out_scratch_replay_and_graph():
    q, k, v, cu, _, mk = _inputs([80, 1024], [80, 1024], 24, 24)
    n = fresh_scratch_bytes(q.shape[0], k.shape[0], 24, 24, 128, 2)
    scratch = torch.empty(n + 64, dtype=torch.uint8, device=DEV)
    out = torch.empty_like(q)
    a = turbo_attn_int8_fresh_varlen(q, k, v, cu, cu, max_seqlen_k=mk, out=out, scratch=scratch)
    assert a.data_ptr() == out.data_ptr()
    b = turbo_attn_int8_fresh_varlen(q, k, v, cu, cu, max_seqlen_k=mk)
    assert torch.equal(a, b), "two runs of the same inputs differ"
    graph_out = torch.empty_like(q)
    s = torch.cuda.Stream()
    s.wait_stream(torch.cuda.current_stream())
    with torch.cuda.stream(s):
        turbo_attn_int8_fresh_varlen(
            q, k, v, cu, cu, max_seqlen_k=mk, out=graph_out, scratch=scratch
        )
    torch.cuda.current_stream().wait_stream(s)
    g = torch.cuda.CUDAGraph()
    with torch.cuda.graph(g):
        turbo_attn_int8_fresh_varlen(
            q, k, v, cu, cu, max_seqlen_k=mk, out=graph_out, scratch=scratch
        )
    graph_out.zero_()
    g.replay()
    torch.cuda.synchronize()
    assert torch.equal(graph_out, a)


def test_public_entry_and_compiled_op():
    import tkv

    q, k, v, cu, _, mk = _inputs([300, 64], [300, 64], 8, 8)
    a = tkv.attend_fresh_quantized(q, k, v, cu_seqlens=cu, max_seqlen=mk, quantized=True)
    b = turbo_attn_int8_fresh_varlen(q, k, v, cu, cu, max_seqlen_k=mk)
    assert torch.equal(a, b)

    def f(q, k, v, cu):
        return (
            torch.ops.tkv.attend_fresh_quantized(q, k, v, cu, cu, mk, mk, False, 128**-0.5, True)
            * 2
        )

    c = torch.compile(f, fullgraph=True)(q, k, v, cu)
    assert torch.equal(c, a * 2)


def test_unsupported_falls_back_to_bypass(caplog):
    """A dtype the build does not serve (fp16) takes the bf16 bypass, logged once."""
    import logging

    q, k, v, cu, _, mk = _inputs([96], [96], 4, 4, outliers=False)
    q, k, v = q.half(), k.half(), v.half()
    with caplog.at_level(logging.INFO, logger="tkv.runtime.attend.fresh_quantized"):
        o = attend_fresh_quantized(q, k, v, cu_seqlens=cu, max_seqlen=mk)
    assert "bf16 bypass" in caplog.text
    ref = attention_reference(q, k, v, cu_seqlens=cu)
    assert _rel(ref, o, cu)[0][0] > 0.9999


def test_route_crossover():
    """Short segments take the bf16 bypass, long ones the int8 build, from host shapes."""
    from tkv.runtime.attend.fresh_quantized import INT8_MIN_MEAN_KEYS, bypass_attention

    n = INT8_MIN_MEAN_KEYS
    q, k, v, cu, _, mk = _inputs([n // 4] * 2, [n // 4] * 2, 4, 4)
    short = attend_fresh_quantized(q, k, v, cu_seqlens=cu, max_seqlen=mk)
    assert torch.equal(short, bypass_attention(q, k, v, cu, cu, mk, mk, False, None, None))
    q, k, v, cu, _, mk = _inputs([n], [n], 4, 4)
    long = attend_fresh_quantized(q, k, v, cu_seqlens=cu, max_seqlen=mk)
    assert torch.equal(long, turbo_attn_int8_fresh_varlen(q, k, v, cu, cu, max_seqlen_k=mk))
