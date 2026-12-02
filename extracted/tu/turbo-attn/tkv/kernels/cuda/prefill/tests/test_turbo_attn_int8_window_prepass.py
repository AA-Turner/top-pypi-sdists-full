# SPDX-License-Identifier: Apache-2.0
"Tests that int8 prefill ignores keys before a sliding window."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8
from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import BS, D, _cell, _fresh
from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
    DEFAULT_TILE,
    PREDEC_TILE,
    VERIFY_TILE,
    turbo_attn_int8_paged_varlen,
)
from tkv.kernels.cuda_compress_store import fused_cs_layout

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

H_Q, H_KV = 24, 4
LAYOUT = fused_cs_layout(H_KV, D // 2, D // 2, page_size=1)

#: (name, tile, predec_window): the builds a sliding layer can take. The walk
#: arm pieces the key range so whole pieces fall behind the window.
BUILDS = [
    ("in-loop", DEFAULT_TILE, 0),
    ("predec", PREDEC_TILE, 0),
    ("predec-walk", PREDEC_TILE, 512),
    ("verify", VERIFY_TILE, 0),
]
PREDEC_BUILDS = {"predec", "predec-walk"}


def _cu_k(seq_lens):
    return torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)


def _run(q, cu_q, kv_cache, block_table, seq_lens, fresh, tile, window, wsl):
    return turbo_attn_int8_paged_varlen(
        q,
        kv_cache,
        block_table,
        cu_q,
        _cu_k(seq_lens),
        num_kv_heads=H_KV,
        layout=LAYOUT,
        k_centroids=KCENT.to(q.device),
        v_centroids=KCENT.to(q.device),
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(D),
        window_size_left=wsl,
        tile=dict(tile),
        max_seqlen_k_bound=int(seq_lens.max()),
        predec_window=window,
        **(fresh or {}),
    )


def _window_lo(cu_q, seq_lens, wsl):
    """Per sequence: the first key any of its query rows can see."""
    s_q = (cu_q[1:] - cu_q[:-1]).tolist()
    return [max(int(n) - s - wsl, 0) for n, s in zip(seq_lens.tolist(), s_q, strict=True)]


def _overwrite_before(kv_cache, block_table, lo_per_seq, kind, gen):
    """A copy of the cache whose slots of keys ``[0, lo)`` of each sequence hold ``kind``."""
    out = kv_cache.clone()
    nbytes = out.shape[-1]
    for b, lo in enumerate(lo_per_seq):
        if lo <= 0:
            continue
        t = torch.arange(lo, device=out.device)
        pages = block_table[b, t // BS].long()
        slots = t % BS
        if kind == "zeros":
            rows = torch.zeros(lo, nbytes, dtype=torch.uint8, device=out.device)
        else:
            rows = torch.randint(0, 256, (lo, nbytes), generator=gen, dtype=torch.uint8).to(
                out.device
            )
        if kind == "large":
            # Every code random, every norm a large finite bf16: a scale taken
            # over these keys would dwarf the window's.
            big = torch.empty(lo, H_KV, dtype=torch.bfloat16).uniform_(2e3, 6e4, generator=gen)
            big = big.view(torch.uint8).reshape(lo, 2 * H_KV).to(out.device)
            for off in (LAYOUT["k_norm_off"], LAYOUT["v_norm_off"]):
                rows[:, off : off + 2 * H_KV] = big
        out[pages, slots] = rows
    return out


@pytest.mark.parametrize(
    ("seq_q", "cached", "wsl", "hybrid"),
    [
        # a served chunk deep into a sliding layer's history
        ([256], [3000], 511, True),
        ([256], [3000], 511, False),
        # the window edge inside a page and inside a tile
        ([96], [1500], 333, True),
        # a ragged batch: each sequence has its own edge, one has none
        ([64, 200, 16], [2000, 900, 100], 255, True),
    ],
)
@pytest.mark.parametrize("kind", ["zeros", "large", "garbage"])
@pytest.mark.parametrize("build", BUILDS, ids=[b[0] for b in BUILDS])
def test_sliding_layer_ignores_keys_behind_the_window(seq_q, cached, wsl, hybrid, kind, build):
    name, tile, window = build
    if kind == "garbage" and name not in PREDEC_BUILDS:
        # The in-loop builds decode a window's first tile whole and mask the
        # keys below the edge; arbitrary bytes there can be a NaN norm, which a
        # masked P of 0 does not cancel. A null page or a finite value does.
        pytest.skip("arbitrary bytes only on the builds that never read those keys")
    device = torch.device("cuda")
    seq_kv = [c + s for c, s in zip(cached, seq_q, strict=True)]
    q, cu_q, kv_cache, block_table, seq_lens = _cell(41, seq_q, seq_kv, H_Q, H_KV, device)
    fresh = _fresh(q, cu_q, seq_lens, H_KV, device) if hybrid else None
    lo = _window_lo(cu_q, seq_lens, wsl)
    assert any(x > 0 for x in lo)
    base = _run(q, cu_q, kv_cache, block_table, seq_lens, fresh, tile, window, wsl)
    assert torch.isfinite(base.float()).all()
    gen = torch.Generator().manual_seed(7)
    spoiled = _overwrite_before(kv_cache, block_table, lo, kind, gen)
    got = _run(q, cu_q, spoiled, block_table, seq_lens, fresh, tile, window, wsl)
    assert torch.equal(got, base), (
        f"{name} {kind}: keys behind the window moved the output, max |d| = "
        f"{(got.float() - base.float()).abs().max().item()}"
    )


@pytest.mark.parametrize("build", BUILDS, ids=[b[0] for b in BUILDS])
def test_full_layer_unchanged(build):
    name, tile, window = build
    device = torch.device("cuda")
    q, cu_q, kv_cache, block_table, seq_lens = _cell(42, [128, 40], [2128, 700], H_Q, H_KV, device)
    fresh = _fresh(q, cu_q, seq_lens, H_KV, device)
    full = _run(q, cu_q, kv_cache, block_table, seq_lens, fresh, tile, window, None)
    # A window wider than any sequence's history is the full layer.
    wide = _run(q, cu_q, kv_cache, block_table, seq_lens, fresh, tile, window, int(seq_lens.max()))
    assert torch.equal(wide, full), name
    # The full layer's scale still covers its earliest keys.
    lo = [
        min(512, int(n) - s)
        for n, s in zip(seq_lens.tolist(), (cu_q[1:] - cu_q[:-1]).tolist(), strict=True)
    ]
    spoiled = _overwrite_before(
        kv_cache, block_table, lo, "large", torch.Generator().manual_seed(8)
    )
    moved = _run(q, cu_q, spoiled, block_table, seq_lens, fresh, tile, window, None)
    assert not torch.equal(moved, full), f"{name}: a full layer ignored its earliest keys"


def test_predec_walk_engages():
    "Tests that the predecode walk arm is engaged."
    device = torch.device("cuda")
    q, cu_q, kv_cache, block_table, seq_lens = _cell(43, [256], [3256], H_Q, H_KV, device)
    seen = []
    orig = ti8.acquire_predec_scratch

    def spy(**kw):
        plan = orig(**kw)
        seen.append(plan)
        return plan

    ti8.acquire_predec_scratch = spy
    try:
        _run(q, cu_q, kv_cache, block_table, seq_lens, None, PREDEC_TILE, 512, 511)
    finally:
        ti8.acquire_predec_scratch = orig
    assert seen and all(p.scratch is not None and p.window == 512 for p in seen), seen
