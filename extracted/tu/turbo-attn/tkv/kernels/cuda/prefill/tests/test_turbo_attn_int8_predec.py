# SPDX-License-Identifier: Apache-2.0
"Tests bitwise parity between pre-decoded and in-loop attention builds."

from __future__ import annotations

import contextlib
import math

import pytest
import torch

from tkv.kernels.cuda.prefill import turbo_attn_int8 as _ti8
from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import (
    _cell,
    _fresh,
    _random_cache,
)
from tkv.kernels.cuda.prefill.turbo_attn_int8 import DEFAULT_TILE, turbo_attn_int8_paged_varlen
from tkv.kernels.cuda_compress_store import fused_cs_layout

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

RINGS = ({"predec": 1, "stages": 2}, {"predec": 1, "stages": 3})


@pytest.fixture(autouse=True)
def _bf16_fresh_phase(monkeypatch):
    "Ensure hybrid tests use the bf16 fresh phase and identical split partitions."
    monkeypatch.setenv("TKV_PREFILL_INT8_FRESH_S8", "0")
    # Split-KV pooling (ni8_pool_build) only runs on the in-loop flat build (vmax_runs),
    # never on predec=1. On lower-SM cards (e.g. 64-SM sm_86), pooling picks fewer wider
    # splits than unpooled fixed splits, so comparing predec=1 vs predec=0 with pooling
    # enabled would compare two different split reductions.
    monkeypatch.setenv("TKV_MTP_PREFILL_SPLIT_POOL", "0")
    _ti8.refresh_env_cache()
    yield
    monkeypatch.undo()
    _ti8.refresh_env_cache()


@contextlib.contextmanager
def _predec_engaged(label):
    "Fail unless every launch uses the pre-decoded build."
    got = []
    orig = _ti8.acquire_predec_scratch

    def spy(**kw):
        plan = orig(**kw)
        got.append(plan.scratch is not None and plan.window == 0 and plan.group == kw["batch"])
        return plan

    _ti8.acquire_predec_scratch = spy
    try:
        yield
    finally:
        _ti8.acquire_predec_scratch = orig
    assert got and all(got), (
        f"{label}: pre-decode did not engage as one launch (no scratch, or a walk)"
    )


def _assert_identical(run, label, extra=None):
    "Assert identical outputs across in-loop and pre-decoded configurations."
    extra = extra or {}
    base = run({**DEFAULT_TILE, "predec": 0, "stages": 2, **extra})
    assert torch.isfinite(base.float()).all(), label
    for ring in RINGS:
        with _predec_engaged(f"{label} {ring}"):
            got = run({**DEFAULT_TILE, **ring, **extra})
        assert torch.equal(got, base), (
            f"{label} {ring}: max |predec - in-loop| = "
            f"{(got.float() - base.float()).abs().max().item()}"
        )


def _args(H_kv, head_dim, cent, v_cent=None, **kw):
    return dict(
        num_kv_heads=H_kv,
        layout=fused_cs_layout(H_kv, head_dim // 2, head_dim // 2, page_size=1),
        k_centroids=cent,
        v_centroids=cent if v_cent is None else v_cent,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(head_dim),
        **kw,
    )


@pytest.mark.parametrize(
    ("seq_q", "seq_kv", "hybrid", "kw"),
    [
        ([64], [64 + 1000], False, {}),
        ([64], [64 + 1000], True, {}),
        ([2048], [2048 + 3000], True, {}),  # a served chunk over a cached prefix
        ([16, 200, 7, 129], [40, 700, 33, 1000], False, {}),  # ragged batch
        ([16, 200, 7, 129], [40, 700, 33, 1000], True, {}),
        ([0, 65, 5, 400], [10, 65, 90, 400], False, {}),  # a sequence with no query rows
        ([1], [1 + 777], False, {}),  # a one-row sequence: tail tile, one m-block
        ([8] * 6, [8 + 300] * 6, False, {"num_splits": 4}),  # split-KV slices
        ([96], [96 + 900], False, {"window_size_left": 200}),
        ([96], [96 + 900], False, {"causal": False}),
    ],
)
@pytest.mark.parametrize("pdown", [0, 1, 2])
def test_predec_bitwise_equal(seq_q, seq_kv, hybrid, kw, pdown):
    device = torch.device("cuda")
    cent = KCENT.to(device)
    H_q, H_kv = 24, 4
    q, cu_q, kv_cache, block_table, seq_lens = _cell(91, seq_q, seq_kv, H_q, H_kv, device)
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    fresh = _fresh(q, cu_q, seq_lens, H_kv, device) if hybrid else {}
    args = _args(H_kv, q.shape[2], cent, **fresh, **kw)
    _assert_identical(
        lambda tile: turbo_attn_int8_paged_varlen(
            q, kv_cache, block_table, cu_q, cu_k, tile=tile, **args
        ),
        f"q={seq_q} kv={seq_kv} hybrid={hybrid} kw={kw} pdown={pdown}",
        {"pdown": pdown},
    )


def test_predec_bitwise_equal_sink_and_tree():
    device = torch.device("cuda")
    cent = KCENT.to(device)
    H_q, H_kv = 24, 4
    q, cu_q, kv_cache, block_table, seq_lens = _cell(92, [48], [48 + 600], H_q, H_kv, device)
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    sink = torch.randn(H_q, device=device, dtype=torch.float32)
    args = _args(H_kv, q.shape[2], cent, learnable_sink=sink)
    _assert_identical(
        lambda tile: turbo_attn_int8_paged_varlen(
            q, kv_cache, block_table, cu_q, cu_k, tile=tile, **args
        ),
        "sink",
    )
    m = 48
    anc = torch.tril(torch.ones(m, m, device=device, dtype=torch.int32))
    anc[::3, 1::5] = 0
    anc.fill_diagonal_(1)
    args = _args(H_kv, q.shape[2], cent, ancestor_mask=anc)
    _assert_identical(
        lambda tile: turbo_attn_int8_paged_varlen(
            q, kv_cache, block_table, cu_q, cu_k, tile=tile, **args
        ),
        "tree mask",
    )


@pytest.mark.parametrize(
    ("k_bw", "v_bw", "vq", "decode"),
    [
        (2, 2, False, "auto"),
        (3, 3, False, "auto"),
        (4, 4, False, "prmt"),
        (5, 5, False, "auto"),
        (5, 4, False, "auto"),
        (3, 5, False, "auto"),
        (5, 2, False, "auto"),
        (2, 2, True, "auto"),
        (4, 3, True, "auto"),
        (3, 4, True, "auto"),
    ],
)
def test_predec_bitwise_equal_widths(k_bw, v_bw, vq, decode):
    "Test bitwise parity across codec widths and decode paths."
    device = torch.device("cuda")
    from tkv.runtime.attend.prewarm import _probe_codebook

    kc = _probe_codebook(k_bw, vq).to(device).contiguous().float()
    vc = _probe_codebook(v_bw, vq).to(device).contiguous().float()
    H_q, H_kv, s_q, total = 24, 4, 72, 72 + 520
    cache, table = _random_cache(43 + k_bw * 8 + v_bw, H_kv, k_bw, v_bw, total, device)
    torch.manual_seed(7)
    q = torch.randn(s_q, H_q, 256, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
    cu_k = torch.tensor([0, total], device=device, dtype=torch.int32)
    args = dict(
        num_kv_heads=H_kv,
        layout=fused_cs_layout(H_kv, 256 * k_bw // 8, 256 * v_bw // 8, page_size=1),
        k_centroids=kc,
        v_centroids=vc,
        vq_mode_k=vq,
        vq_mode_v=vq,
        softmax_scale=1.0 / 16.0,
        k_bit_width=k_bw,
        v_bit_width=v_bw,
    )
    _assert_identical(
        lambda tile: turbo_attn_int8_paged_varlen(
            q, cache, table, cu_q, cu_k, tile={**tile, "decode": decode}, **args
        ),
        f"k{k_bw}v{v_bw} vq={vq} decode={decode}",
    )


@pytest.mark.parametrize(
    ("k_bw", "v_bw", "vq"),
    [(2, 2, False), (3, 4, True)],
    ids=["k2v2", "vq2-k3v4"],
)
def test_predec_bitwise_equal_one_kv_head(k_bw, v_bw, vq):
    "Test pre-decoded parity with one KV head."
    device = torch.device("cuda")
    from tkv.runtime.attend.prewarm import _probe_codebook

    kc = _probe_codebook(k_bw, vq).to(device).contiguous().float()
    vc = _probe_codebook(v_bw, vq).to(device).contiguous().float()
    H_q, H_kv, s_q, total = 6, 1, 72, 72 + 520
    cache, table = _random_cache(61 + k_bw * 8 + v_bw, H_kv, k_bw, v_bw, total, device)
    torch.manual_seed(11)
    q = torch.randn(s_q, H_q, 256, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
    cu_k = torch.tensor([0, total], device=device, dtype=torch.int32)
    args = dict(
        num_kv_heads=H_kv,
        layout=fused_cs_layout(H_kv, 256 * k_bw // 8, 256 * v_bw // 8, page_size=1),
        k_centroids=kc,
        v_centroids=vc,
        vq_mode_k=vq,
        vq_mode_v=vq,
        softmax_scale=1.0 / 16.0,
        k_bit_width=k_bw,
        v_bit_width=v_bw,
    )
    _assert_identical(
        lambda tile: turbo_attn_int8_paged_varlen(q, cache, table, cu_q, cu_k, tile=tile, **args),
        f"H_kv=1 k{k_bw}v{v_bw} vq={vq}",
    )


def test_predec_bitwise_equal_head_dim_128():
    device = torch.device("cuda")
    cent = KCENT.to(device)
    H_q, H_kv = 32, 8
    q, cu_q, kv_cache, block_table, seq_lens = _cell(
        93, [40, 9], [40 + 300, 9 + 90], H_q, H_kv, device, head_dim=128
    )
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    for hybrid in (False, True):
        fresh = _fresh(q, cu_q, seq_lens, H_kv, device) if hybrid else {}
        args = _args(H_kv, 128, cent, **fresh)
        _assert_identical(
            lambda tile, args=args: turbo_attn_int8_paged_varlen(
                q, kv_cache, block_table, cu_q, cu_k, tile=tile, **args
            ),
            f"D=128 hybrid={hybrid}",
        )


@pytest.mark.parametrize("mod", ["plain", "window", "sink"])
def test_two_mtiles_per_warp_equal_one_head_dim_128(mod):
    "Test parity for two m-tiles per warp at head dimension 128."
    device = torch.device("cuda")
    cent = KCENT.to(device)
    H_q, H_kv = 32, 8
    q, cu_q, kv_cache, block_table, seq_lens = _cell(
        94, [40, 9], [40 + 300, 9 + 90], H_q, H_kv, device, head_dim=128
    )
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    extra = {
        "plain": {},
        # a window lower edge inside a warp's 32 rows (the warp-wide skip test)
        "window": {"window_size_left": 37},
        # per-head sinks: the epilogue's per-m-tile head index
        "sink": {"learnable_sink": torch.randn(H_q, device=device)},
    }[mod]
    assert _ti8._predec_layout(128, dict(_ti8.PREDEC_WIDE_TILE))["warp_mt"] == 2
    for hybrid in (False, True):
        fresh = _fresh(q, cu_q, seq_lens, H_kv, device) if hybrid else {}
        args = _args(H_kv, 128, cent, **fresh, **extra)

        def run(tile, args=args):
            return turbo_attn_int8_paged_varlen(
                q, kv_cache, block_table, cu_q, cu_k, tile=tile, **args
            )

        label = f"D=128 hybrid={hybrid} {mod}"
        with _predec_engaged(f"{label} one m-tile"):
            base = run({**_ti8.PREDEC_TILE, "warp_mt": 1})
        assert torch.isfinite(base.float()).all(), label
        for tile in (
            dict(_ti8.PREDEC_WIDE_TILE),
            {**_ti8.PREDEC_TILE, "warp_mt": 2, "stages": 3},
            {**_ti8.PREDEC_TILE, "warp_mt": 2, "tile_m": 256},
        ):
            with _predec_engaged(f"{label} {tile}"):
                got = run(tile)
            assert torch.equal(got, base), (
                f"{label} {tile}: max |two - one m-tile| = "
                f"{(got.float() - base.float()).abs().max().item()}"
            )
