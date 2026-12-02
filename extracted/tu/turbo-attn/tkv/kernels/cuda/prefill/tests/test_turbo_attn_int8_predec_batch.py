# SPDX-License-Identifier: Apache-2.0
"Tests that batched pre-decoded launches match sequence-wise launches."

from __future__ import annotations

import contextlib
import math

import pytest
import torch

from tkv.kernels.cuda.prefill import predec_scratch as ps
from tkv.kernels.cuda.prefill import turbo_attn_int8 as _ti8
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import _fresh
from tkv.kernels.cuda.prefill.turbo_attn_int8 import PREDEC_TILE, turbo_attn_int8_paged_varlen
from tkv.kernels.cuda_compress_store import fused_cs_layout

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

PAGE = 16
H_Q, H_KV, D = 24, 4, 128
# Ragged: a long sequence, a short one, one under a tile, a one-row chunk.
SEQ_Q = [72, 5, 130, 1, 40]
SEQ_KV = [72 + 900, 5 + 300, 130 + 2000, 1 + 50, 40 + 1500]
#: An arena of two of the longest sequence's slabs (whole tiles each) and a spare tile:
#: a group of more than one sequence, fewer than the batch.
GROUPS_ARENA_KEYS = 2 * ps.predec_tile_keys(max(SEQ_KV)) + ps.WALK_TILE_KEYS
WIDTHS = [(8, 8), (7, 7), (6, 6), (8, 4), (5, 7), (4, 4)]


def _batch_cache(seq_kv, k_bw, v_bw, device, seed=11):
    """Random codes and norms: a valid packed stream at every width."""
    g = torch.Generator(device=device).manual_seed(seed)
    lay = fused_cs_layout(H_KV, D * k_bw // 8, D * v_bw // 8, page_size=1)
    pages = [-(-n // PAGE) for n in seq_kv]
    cache = torch.randint(0, 256, (sum(pages), PAGE, lay["total_bytes"]), device=device,
                          dtype=torch.uint8, generator=g)  # fmt: skip
    norms = torch.rand(sum(pages), PAGE, H_KV, device=device, generator=g) * 2 + 0.25
    norms = norms.to(torch.bfloat16).view(torch.uint8)
    for off in (lay["k_norm_off"], lay["v_norm_off"]):
        cache[:, :, off : off + H_KV * 2] = norms
    perm = torch.randperm(sum(pages), device=device, generator=g).int()
    table = torch.zeros(len(seq_kv), max(pages), dtype=torch.int32, device=device)
    at = 0
    for b, n in enumerate(pages):
        table[b, :n] = perm[at : at + n]
        at += n
    return cache, table, lay


@contextlib.contextmanager
def _plans():
    got = []
    orig = _ti8.acquire_predec_scratch

    def spy(**kw):
        plan = orig(**kw)
        got.append((kw["batch"], plan))
        return plan

    _ti8.acquire_predec_scratch = spy
    try:
        yield got
    finally:
        _ti8.acquire_predec_scratch = orig


@pytest.fixture
def arena(monkeypatch):
    """``arena(keys, window)``: a boot reservation of ``keys`` keys and the window policy."""
    per = ps.predec_bytes_per_key(H_KV, D)

    def set_(keys, window):
        monkeypatch.setenv("TKV_PREFILL_INT8_PREDEC_WINDOW", str(window))
        ps.release_predec_scratch()
        if keys:
            # Keyed as the launcher keys it: the query tensor's own device.
            ps.reserve_predec_scratch(keys * per, torch.device("cuda", torch.cuda.current_device()))

    yield set_
    ps.release_predec_scratch()


@pytest.fixture(params=[True, False], ids=["fresh_s8", "fresh_bf16"])
def fresh_s8(request, monkeypatch):
    monkeypatch.setenv("TKV_PREFILL_INT8_FRESH_S8", "1" if request.param else "0")
    _ti8.refresh_env_cache()
    yield request.param
    monkeypatch.undo()
    _ti8.refresh_env_cache()


#: (name, arena keys, window, expected plan): the arena under test.
MODES = [
    ("one-launch", 0, 0, lambda p, b: p.group == b and p.window == 0),
    ("groups", GROUPS_ARENA_KEYS, 0, lambda p, b: 1 < p.group < b and p.window == 0),
    ("walk", 512, 512, lambda p, b: p.group == 1 and p.window == 512),
    ("walk-groups", 1024, 512, lambda p, b: p.group == 2 and p.window == 512),
]


def _launch(q, cache, table, cu_q, cu_k, lay, kc, vc, k_bw, v_bw, bound, **kw):
    return turbo_attn_int8_paged_varlen(
        q, cache, table, cu_q, cu_k, num_kv_heads=H_KV, layout=lay, k_centroids=kc,
        v_centroids=vc, vq_mode_k=False, vq_mode_v=False, softmax_scale=1.0 / math.sqrt(D),
        k_bit_width=k_bw, v_bit_width=v_bw, tile=PREDEC_TILE, num_splits=1,
        max_seqlen_k_bound=bound, **kw,
    )  # fmt: skip


def _alone(b, q, cache, table, cu_q, cu_k, fresh, lay, kc, vc, k_bw, v_bw, **kw):
    """Sequence ``b`` launched by itself, its fresh chunk read from the batch's rows."""
    q0, q1 = int(cu_q[b]), int(cu_q[b + 1])
    one = {}
    if fresh:
        one = dict(fresh, fresh_cached_len=fresh["fresh_cached_len"][b : b + 1].contiguous(),
                   fresh_off=fresh["fresh_off"][b : b + 1].contiguous())  # fmt: skip
    return _launch(
        q[q0:q1].contiguous(), cache, table[b : b + 1], cu_q[b : b + 2] - q0,
        cu_k[b : b + 2] - cu_k[b], lay, kc, vc, k_bw, v_bw, int(cu_k[b + 1] - cu_k[b]), **one, **kw,
    )  # fmt: skip


def _cell(k_bw, v_bw, device):
    from tkv.runtime.attend.prewarm import probe_codebook

    kc = probe_codebook(k_bw, False).to(device).contiguous().float()
    vc = probe_codebook(v_bw, False).to(device).contiguous().float()
    cache, table, lay = _batch_cache(SEQ_KV, k_bw, v_bw, device, seed=11 + 8 * k_bw + v_bw)
    torch.manual_seed(3)
    q = torch.randn(sum(SEQ_Q), H_Q, D, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, *torch.tensor(SEQ_Q).cumsum(0).tolist()], device=device,
                        dtype=torch.int32)  # fmt: skip
    lens = torch.tensor(SEQ_KV, device=device, dtype=torch.int32)
    cu_k = torch.nn.functional.pad(lens.cumsum(0), (1, 0)).to(torch.int32)
    return q, cache, table, cu_q, cu_k, lens, lay, kc, vc


@pytest.mark.parametrize("hybrid", [False, True], ids=["codec", "hybrid"])
@pytest.mark.parametrize("mode", MODES, ids=[m[0] for m in MODES])
@pytest.mark.parametrize(("k_bw", "v_bw"), WIDTHS, ids=[f"k{k}v{v}" for k, v in WIDTHS])
def test_a_batch_is_its_sequences_alone(arena, fresh_s8, k_bw, v_bw, mode, hybrid):
    name, keys, window, expect = mode
    if not hybrid and not fresh_s8:
        pytest.skip("the fresh phase only differs on a hybrid launch")
    device = torch.device("cuda")
    arena(keys, window)
    q, cache, table, cu_q, cu_k, lens, lay, kc, vc = _cell(k_bw, v_bw, device)
    fresh = _fresh(q, cu_q, lens, H_KV, device) if hybrid else {}
    with _plans() as plans:
        got = _launch(q, cache, table, cu_q, cu_k, lay, kc, vc, k_bw, v_bw, max(SEQ_KV), **fresh)
    (batch, plan), = plans  # fmt: skip
    assert plan.scratch is not None and expect(plan, batch), f"{name}: ran {plan[0]}, {plan[2]}"
    assert torch.isfinite(got.float()).all()
    for b in range(len(SEQ_Q)):
        one = _alone(b, q, cache, table, cu_q, cu_k, fresh, lay, kc, vc, k_bw, v_bw)
        q0, q1 = int(cu_q[b]), int(cu_q[b + 1])
        assert torch.equal(one, got[q0:q1]), (
            f"{name} k{k_bw}v{v_bw} seq {b}: max |batch - alone| = "
            f"{(one.float() - got[q0:q1].float()).abs().max().item()}"
        )


@pytest.mark.parametrize(("k_bw", "v_bw"), [(8, 8), (4, 4)], ids=["k8v8", "k4v4"])
def test_a_sink_and_an_lse_ride_a_grouped_batch(arena, k_bw, v_bw):
    "Tests sink and LSE parity for grouped batches."
    device = torch.device("cuda")
    arena(GROUPS_ARENA_KEYS, 0)
    q, cache, table, cu_q, cu_k, _, lay, kc, vc = _cell(k_bw, v_bw, device)
    sink = torch.randn(H_Q, device=device) * 0.5
    lse = torch.empty(q.shape[0], H_Q, device=device)
    with _plans() as plans:
        got = _launch(q, cache, table, cu_q, cu_k, lay, kc, vc, k_bw, v_bw, max(SEQ_KV),
                      learnable_sink=sink, lse_out=lse)  # fmt: skip
    (batch, plan), = plans  # fmt: skip
    assert 1 < plan.group < batch and plan.window == 0
    for b in range(len(SEQ_Q)):
        q0, q1 = int(cu_q[b]), int(cu_q[b + 1])
        lse_one = torch.empty(q1 - q0, H_Q, device=device)
        one = _alone(b, q, cache, table, cu_q, cu_k, {}, lay, kc, vc, k_bw, v_bw,
                     learnable_sink=sink, lse_out=lse_one)  # fmt: skip
        assert torch.equal(one, got[q0:q1]), b
        assert torch.equal(lse_one, lse[q0:q1]), b


@pytest.mark.parametrize(
    ("k_bw", "v_bw", "min_q", "seam", "want"),
    [
        (8, 8, 1 << 20, False, True),
        (8, 8, 1, False, False),
        (8, 8, None, False, False),
        (4, 4, 1 << 20, False, False),
        (4, 4, 1 << 20, True, True),
        (5, 4, 1 << 20, True, True),
        (4, 4, 1, True, False),
    ],
    ids=[
        "chunks",
        "a-decode-row",
        "unknown",
        "lut-widths",
        "lut-seam",
        "k5v4-seam",
        "lut-seam-decode-row",
    ],  # fmt: skip
)
def test_the_loader_routes_a_batch_by_its_shortest_sequence(
    arena, monkeypatch, k_bw, v_bw, min_q, seam, want
):
    "Tests loader routing for batches with different query lengths and widths."
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        force_turbo_attn_int8,
        turbo_prefill_from_paged_cache_varlen,
    )

    device = torch.device("cuda")
    arena(0, 0)
    # Unsplit: the auto-split would widen this small grid, and a split keeps
    # the in-loop build by design.
    monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", "1")
    monkeypatch.setenv("TKV_PREFILL_INT8_FRESH_S8", "1")
    _ti8.refresh_env_cache()
    q, cache, table, cu_q, cu_k, lens, lay, kc, vc = _cell(k_bw, v_bw, device)
    fresh = _fresh(q, cu_q, lens, H_KV, device) if seam else {}
    with force_turbo_attn_int8(True), _plans() as plans:
        got = turbo_prefill_from_paged_cache_varlen(
            q, cache, lens, table, cu_q, num_kv_heads=H_KV, head_dim=D,
            k_packed_dim=D * k_bw // 8, v_packed_dim=D * v_bw // 8, k_centroids=kc,
            v_centroids=vc, k_bit_width=k_bw, v_bit_width=v_bw, softmax_scale=1.0 / math.sqrt(D),
            s_kv_py=max(SEQ_KV), min_q_py=min_q, **fresh,
        )  # fmt: skip
    monkeypatch.undo()
    _ti8.refresh_env_cache()
    assert bool(plans) == want, plans
    if want:
        b = 2
        q0, q1 = int(cu_q[b]), int(cu_q[b + 1])
        one = _alone(b, q, cache, table, cu_q, cu_k, fresh, lay, kc, vc, k_bw, v_bw)
        assert torch.equal(one, got[q0:q1])


# ── a mixed step: chunks pre-decoded, decode rows in-loop, one output ────


#: (query rows, KV length) per sequence: decode rows (and an MTP-sized one)
#: around two chunks over a cached prefix; and around first chunks, nothing
#: cached: two long enough to cut (the longest 16k rows) and a 2048-row one
#: that is not (``CUT_MIN_KEYS``).
MIXES = {
    "prefix": ([1, 2050, 1, 1, 2100, 3], [700, 2050 + 2100, 1500, 64, 2100 + 2048, 1100]),
    "first": ([1, 4096, 1, 16384, 2048, 3], [700, 4096, 1500, 16384, 2048, 1100]),
}
MIX_CELLS = [
    ("prefix", 8, 8), ("prefix", 7, 7), ("prefix", 8, 4),
    ("first", 8, 8), ("first", 6, 6), ("first", 5, 4), ("first", 4, 4),
]  # fmt: skip


@pytest.mark.parametrize("hybrid", [False, True], ids=["codec", "hybrid"])
@pytest.mark.parametrize(
    ("mix", "k_bw", "v_bw"), MIX_CELLS, ids=[f"{m}-k{k}v{v}" for m, k, v in MIX_CELLS]
)
def test_a_mixed_step_runs_its_chunks_predecoded_and_its_decode_rows_in_loop(
    arena, monkeypatch, mix, k_bw, v_bw, hybrid
):
    "Tests pre-decoded chunk and in-loop decode parity in mixed steps."
    from tkv.kernels.cuda.prefill import int8_served
    from tkv.runtime.attend.prewarm import probe_codebook
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        force_turbo_attn_int8,
        turbo_prefill_from_paged_cache_varlen,
    )

    MIX_Q, MIX_KV = MIXES[mix]
    device = torch.device("cuda")
    arena(0, 0)
    monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", "1")
    monkeypatch.setenv("TKV_PREFILL_INT8_FRESH_S8", "1")
    _ti8.refresh_env_cache()
    kc = probe_codebook(k_bw, False).to(device).contiguous().float()
    vc = probe_codebook(v_bw, False).to(device).contiguous().float()
    cache, table, lay = _batch_cache(MIX_KV, k_bw, v_bw, device, seed=5)
    torch.manual_seed(4)
    q = torch.randn(sum(MIX_Q), H_Q, D, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, *torch.tensor(MIX_Q).cumsum(0).tolist()], device=device,
                        dtype=torch.int32)  # fmt: skip
    lens = torch.tensor(MIX_KV, device=device, dtype=torch.int32)
    cu_k = torch.nn.functional.pad(lens.cumsum(0), (1, 0)).to(torch.int32)
    fresh = _fresh(q, cu_q, lens, H_KV, device) if hybrid else {}

    def served(q_lens):
        with force_turbo_attn_int8(True):
            return turbo_prefill_from_paged_cache_varlen(
                q, cache, lens, table, cu_q, num_kv_heads=H_KV, head_dim=D,
                k_packed_dim=D * k_bw // 8, v_packed_dim=D * v_bw // 8, k_centroids=kc,
                v_centroids=vc, k_bit_width=k_bw, v_bit_width=v_bw,
                softmax_scale=1.0 / math.sqrt(D), s_kv_py=max(MIX_KV), min_q_py=min(MIX_Q),
                q_lens_py=q_lens, kv_lens_py=tuple(MIX_KV), **fresh,
            )  # fmt: skip

    t = _ti8.predec_batch_min_rows(D)
    requant = _ti8.requant_side(k_bw, False) or _ti8.requant_side(v_bw, False)
    runs = int8_served.mixed_runs(
        tuple(MIX_Q), t, requant=requant, kv_lens=tuple(MIX_KV),
        fresh_head_dim=D if hybrid else None,
    )  # fmt: skip
    # each long chunk is a run of its own here; on the fresh-diagonal seam the
    # 2048-row first chunk is cut too (int8_served.CUT_MIN_ROWS_FRESH)
    if mix == "prefix":
        want = [(0, 1, False), (1, 2, True), (2, 4, False), (4, 5, True), (5, 6, False)]
    elif hybrid:
        want = [(0, 1, False), (1, 2, True), (2, 3, False), (3, 5, True), (5, 6, False)]
    else:
        want = [(0, 1, False), (1, 2, True), (2, 3, False), (3, 4, True), (4, 6, False)]
    assert runs == want
    cut = {b for s0, s1, c in runs if c for b in range(s0, s1)}
    today = served(None)
    with _plans() as plans:
        got = served(tuple(MIX_Q))
    assert plans and all(p.scratch is not None for _, p in plans), plans
    for b in range(len(MIX_Q)):
        q0, q1 = int(cu_q[b]), int(cu_q[b + 1])
        if b in cut:
            one = _alone(b, q, cache, table, cu_q, cu_k, fresh, lay, kc, vc, k_bw, v_bw)
            assert torch.equal(one, got[q0:q1]), f"chunk {b}"
        else:
            assert torch.equal(today[q0:q1], got[q0:q1]), f"decode row {b}"
    monkeypatch.undo()
    _ti8.refresh_env_cache()
