# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Tests int8 prefill decode equivalence across widths."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill import turbo_attn_int8 as ni8

# ── CPU: tables and kinds ───────────────────────────────────────────────


def test_the_served_kind_per_width():
    assert [ni8.default_decode_kind(b, False) for b in (2, 3, 4, 5, 8)] == [1, 1, 0, 0, 0]
    assert [ni8.default_decode_kind(b, True) for b in (2, 3, 4)] == [2, 2, 0]
    assert ni8.default_decode_kind(3, True, separable=False) == 0, "a 2-D table is LUT-only"
    assert ni8._served_kind(2, False, ni8.DEC_PRMT, "lut") == 0
    assert ni8._served_kind(4, False, ni8.DEC_PRMT, "prmt") == 1, "the bench can force 4-bit prmt"
    assert ni8._served_kind(4, False, ni8.DEC_PRMT, "auto") == 0
    assert ni8._served_kind(2, True, ni8.DEC_LUT, "prmt") == 0, "no tables, no prmt"


def test_pack_tab_lays_low_then_high_channel_little_endian():
    lo = torch.tensor([1, -2, 3, -4], dtype=torch.int32)
    hi = torch.tensor([5, 6, 7, 8], dtype=torch.int32)
    words = ni8._pack_tab(lo, hi).tolist()
    assert words[0] & 0xFFFFFFFF == (1 | (254 << 8) | (3 << 16) | (252 << 24))
    assert words[1:4] == [0, 0, 0], "the low table pads to 16 bytes"
    assert words[4] & 0xFFFFFFFF == (5 | (6 << 8) | (7 << 16) | (8 << 24))


def test_scalar_tab_rounds_with_the_luts_unit():
    cent = torch.linspace(-1.0, 1.0, 8)
    lut, _values, unit = ni8.build_luts(cent, vq_mode=False, bit_width=3)
    tab, kind = ni8.build_tab1d(cent, vq_mode=False, bit_width=3, unit=unit)
    assert kind == ni8.DEC_PRMT
    codes = torch.round(cent / unit).clamp(-127, 127).to(torch.int32).tolist()
    b = tab.tolist()
    got = [((b[i // 4] >> (8 * (i % 4))) & 0xFF) for i in range(8)]
    assert got == [c & 0xFF for c in codes]
    # the pair LUT's entries are the same codes, pairwise
    pair = lut.to(torch.int32).tolist()
    assert (pair[3 | (5 << 3)] & 0xFF) == (codes[3] & 0xFF)
    assert ((pair[3 | (5 << 3)] >> 8) & 0xFF) == (codes[5] & 0xFF)


def test_vq2_separable_table_gives_two_tables_and_a_product_refuses():
    lo = torch.linspace(-1.0, 1.0, 4)
    hi = torch.linspace(-0.5, 0.5, 4)
    idx = torch.arange(16)
    pairs = torch.stack((lo[idx & 3], hi[idx >> 2]), dim=1)  # pair index = lo | hi << 2
    tab, kind = ni8.build_tab1d(pairs, vq_mode=True, bit_width=2, unit=0.01)
    assert kind == ni8.DEC_PRMT2
    b = tab.tolist()
    assert [(b[0] >> (8 * i)) & 0xFF for i in range(4)] == [
        int(round(v / 0.01)) & 0xFF for v in lo.tolist()
    ]
    assert [(b[4] >> (8 * i)) & 0xFF for i in range(4)] == [
        int(round(v / 0.01)) & 0xFF for v in hi.tolist()
    ]
    twisted = pairs.clone()
    twisted[5, 0] += 0.3  # one entry no longer a function of its low index
    assert ni8.build_tab1d(twisted, vq_mode=True, bit_width=2, unit=0.01) == (None, ni8.DEC_LUT)
    assert ni8.build_tab1d(torch.linspace(-1, 1, 32), vq_mode=False, bit_width=5, unit=0.01) == (
        None,
        ni8.DEC_LUT,
    )


# ── GPU: the two kinds agree bit for bit ────────────────────────────────

# ``(bit_width, vq2, H_q, H_kv)``. The first six walk the width ladder at the
# served TP1 head counts; the next two repeat the served 4-bit width at the TP2
# per-rank shard, where the KV-head grid dimension halves while GQA stays 6 —
# the decode kind is picked off the codebook, so it must not move with the grid.
# The last two take that shard to its end: a TP group as wide as the model's KV
# heads leaves the rank ONE head, so ``gridDim.y`` degenerates to 1 and the
# packed row holds a single head's codes.
WIDTH_CELLS = [
    (2, False, 24, 4),
    (3, False, 24, 4),
    (4, False, 24, 4),
    (2, True, 24, 4),
    (3, True, 24, 4),
    (4, True, 24, 4),
    (4, False, 12, 2),
    (4, True, 12, 2),
    (2, False, 6, 1),
    (3, True, 6, 1),
]


@pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")
@pytest.mark.parametrize(
    "bw,vq,H_q,H_kv",
    WIDTH_CELLS,
    ids=[f"{'vq2' if v else 'scalar'}{b}-q{q}kv{k}" for b, v, q, k in WIDTH_CELLS],
)
def test_prmt_decode_matches_the_lut_bit_for_bit(bw, vq, H_q, H_kv):
    from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import BS, _random_cache
    from tkv.kernels.cuda_compress_store import fused_cs_layout
    from tkv.runtime.attend.prewarm import _probe_codebook

    device = torch.device("cuda")
    D, s_q, total = 256, 96, 96 + 1000
    if vq:
        # A separable vq2 pair table: entry (lo | hi << bw) = (L[lo], H[hi]),
        # two distinct 1-D tables — the shape the prmt kind serves. (The
        # prewarm's probe pairs the scalar table with itself the other way
        # round, entry = (T[hi], T[lo]), which no per-element table can
        # express and which therefore stays on the pair LUT.)
        base = _probe_codebook(bw, False).float()
        n = base.numel()
        idx = torch.arange(n * n)
        cent = torch.stack((base[idx % n], (base * 0.8 + 0.05)[idx // n]), dim=1)
        cent = cent.to(device).contiguous()
        probe = _probe_codebook(bw, True).to(device).contiguous().float()
        assert ni8._luts(probe, vq_mode=True, bit_width=bw)[4] == ni8.DEC_LUT
    else:
        cent = _probe_codebook(bw, vq).to(device).contiguous().float()
    cache, table = _random_cache(1234 + bw, H_kv, bw, bw, total, device)
    torch.manual_seed(9)
    q = torch.randn(s_q, H_q, D, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
    cu_k = torch.tensor([0, total], device=device, dtype=torch.int32)
    layout = fused_cs_layout(H_kv, D * bw // 8, D * bw // 8, page_size=1)
    _, _, _, tab, kind = ni8._luts(cent, vq_mode=vq, bit_width=bw)
    assert kind == (ni8.DEC_PRMT2 if vq else ni8.DEC_PRMT), "the probe tables are separable"
    kw = dict(
        num_kv_heads=H_kv,
        layout=layout,
        k_centroids=cent,
        v_centroids=cent,
        vq_mode_k=vq,
        vq_mode_v=vq,
        softmax_scale=1.0 / math.sqrt(D),
        k_bit_width=bw,
        v_bit_width=bw,
    )
    prmt = ni8.turbo_attn_int8_paged_varlen(
        q, cache, table, cu_q, cu_k, tile={"decode": "prmt"}, **kw
    )
    lut = ni8.turbo_attn_int8_paged_varlen(
        q, cache, table, cu_q, cu_k, tile={"decode": "lut"}, **kw
    )
    served = ni8.turbo_attn_int8_paged_varlen(q, cache, table, cu_q, cu_k, **kw)
    assert torch.equal(prmt, lut), f"decode kinds differ at {bw} bits vq={vq}"
    assert torch.equal(served, lut), "the served kind is one of the two"
    assert torch.isfinite(served.float()).all()
    del BS


# ── GPU: the persistent schedulers reproduce the one-item grid ───────────

SCHED_CELLS = [(1, 0), (1, 1)]


@pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")
@pytest.mark.parametrize("persist,sched", SCHED_CELLS, ids=["static", "atomic"])
def test_persistent_schedulers_match_the_one_item_grid(persist, sched):
    "Tests persistent schedulers against the one-item grid."
    from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import _random_cache
    from tkv.kernels.cuda_compress_store import fused_cs_layout
    from tkv.runtime.attend.prewarm import _probe_codebook

    device = torch.device("cuda")
    D, H_q, H_kv, bw = 256, 24, 4, 4
    cent = _probe_codebook(bw, False).to(device).contiguous().float()
    seq_q = [640, 96, 384]
    seq_kv = [640 + 3000, 96 + 700, 384 + 1500]
    page = 16
    per_seq_pages = [(s + page - 1) // page for s in seq_kv]
    cache, _ = _random_cache(77, H_kv, bw, bw, sum(per_seq_pages) * page, device)
    torch.manual_seed(3)
    npage = cache.shape[0]
    assert npage >= sum(per_seq_pages)
    perm = torch.randperm(npage, device=device).int()
    table = torch.zeros(len(seq_kv), max(per_seq_pages), device=device, dtype=torch.int32)
    cursor = 0
    for b, n in enumerate(per_seq_pages):
        table[b, :n] = perm[cursor : cursor + n]
        cursor += n
    q = torch.randn(sum(seq_q), H_q, D, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor(
        [0, *torch.tensor(seq_q).cumsum(0).tolist()], device=device, dtype=torch.int32
    )
    cu_k = torch.tensor(
        [0, *torch.tensor(seq_kv).cumsum(0).tolist()], device=device, dtype=torch.int32
    )
    layout = fused_cs_layout(H_kv, D * bw // 8, D * bw // 8, page_size=1)
    kw = dict(
        num_kv_heads=H_kv,
        layout=layout,
        k_centroids=cent,
        v_centroids=cent,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(D),
        k_bit_width=bw,
        v_bit_width=bw,
    )
    for splits in (1, 4):
        one = ni8.turbo_attn_int8_paged_varlen(q, cache, table, cu_q, cu_k, num_splits=splits, **kw)
        many = ni8.turbo_attn_int8_paged_varlen(
            q,
            cache,
            table,
            cu_q,
            cu_k,
            num_splits=splits,
            tile={"persist": persist, "sched": sched},
            **kw,
        )
        assert torch.equal(one, many), f"persist={persist} sched={sched} splits={splits} differs"
        assert torch.isfinite(one.float()).all()
