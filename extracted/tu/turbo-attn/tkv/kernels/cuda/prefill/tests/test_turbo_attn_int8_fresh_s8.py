# SPDX-License-Identifier: Apache-2.0
"Tests fresh s8 pre-decode parity and bf16 fallback."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill import turbo_attn_int8 as _ti8
from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import (
    BS,
    FIDELITY_MAX,
    D,
    _cell,
    _emulate,
    _fresh,
    _per_seq,
)
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_predec import _predec_engaged
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_split import _emulate_split
from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
    DEFAULT_TILE,
    PREDEC_TILE,
    turbo_attn_int8_paged_varlen,
)
from tkv.kernels.cuda_compress_store import fused_cs_layout

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

CELLS = [
    ([64], [64 + 1000]),  # a chunk over a cached prefix, seam not a tile multiple
    ([2048], [2048 + 3000]),  # the served chunk
    ([128], [128]),  # an all-fresh first chunk: every key quantised here
    ([16, 200, 7, 129], [40, 700, 33, 1000]),  # ragged batch: per-sequence scratch rows
]


def _flag(monkeypatch, on: bool):
    monkeypatch.setenv("TKV_PREFILL_INT8_FRESH_S8", "1" if on else "0")
    _ti8.refresh_env_cache()


@pytest.fixture(autouse=True)
def _restore_flags(monkeypatch):
    yield
    monkeypatch.undo()
    _ti8.refresh_env_cache()


def _run(seq_q, seq_kv, tile, seed=77):
    device = torch.device("cuda")
    cent = KCENT.to(device)
    H_q, H_kv = 24, 4
    q, cu_q, kv_cache, block_table, seq_lens = _cell(seed, seq_q, seq_kv, H_q, H_kv, device)
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    fresh = _fresh(q, cu_q, seq_lens, H_kv, device)
    out = turbo_attn_int8_paged_varlen(
        q,
        kv_cache,
        block_table,
        cu_q,
        cu_k,
        num_kv_heads=H_kv,
        layout=fused_cs_layout(H_kv, D // 2, D // 2, page_size=1),
        k_centroids=cent,
        v_centroids=cent,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(D),
        tile=tile,
        **fresh,
    )
    return out, (q, kv_cache, block_table, seq_lens, cu_q, H_kv, cent, fresh)


@pytest.mark.parametrize(("seq_q", "seq_kv"), CELLS)
def test_fresh_s8_matches_its_emulation(monkeypatch, seq_q, seq_kv):
    _flag(monkeypatch, True)
    with _predec_engaged(f"q={seq_q} kv={seq_kv}"):
        new, (q, kv_cache, block_table, seq_lens, cu_q, H_kv, cent, fresh) = _run(
            seq_q, seq_kv, PREDEC_TILE
        )
    assert torch.isfinite(new.float()).all()
    emu = _emulate(q, kv_cache, block_table, seq_lens, cu_q, H_kv, cent, fresh=fresh, fresh_s8=True)
    for _, rel in _per_seq(emu, new, cu_q):
        assert rel <= FIDELITY_MAX, (seq_q, seq_kv, rel)
    # ...and it is a DIFFERENT arithmetic from the bf16 fresh phase: an
    # emulation of the bf16 hybrid must not fit it as well, or the flag did
    # not reach the kernel and this test compared the hybrid with itself.
    emu_bf16 = _emulate(q, kv_cache, block_table, seq_lens, cu_q, H_kv, cent, fresh=fresh)
    fit_s8 = max(r for _, r in _per_seq(emu, new, cu_q))
    fit_bf16 = max(r for _, r in _per_seq(emu_bf16, new, cu_q))
    assert fit_s8 < fit_bf16, (fit_s8, fit_bf16)


@pytest.mark.parametrize(("seq_q", "seq_kv"), CELLS)
def test_seam_off_is_the_bf16_hybrid(monkeypatch, seq_q, seq_kv):
    "Tests that disabling fresh s8 matches the bf16 hybrid."
    _flag(monkeypatch, False)
    with _predec_engaged(f"q={seq_q} kv={seq_kv}"):
        got, _ = _run(seq_q, seq_kv, PREDEC_TILE)
    base, _ = _run(seq_q, seq_kv, {**DEFAULT_TILE, "predec": 0, "stages": 2})
    assert torch.equal(got, base), (got.float() - base.float()).abs().max().item()


def test_in_loop_build_keeps_the_bf16_phase(monkeypatch):
    "Tests that the in-loop build retains its bf16 fresh phase."
    cell = ([64], [64 + 1000])
    tile = {**DEFAULT_TILE, "predec": 0, "stages": 2}
    _flag(monkeypatch, True)
    on, _ = _run(*cell, tile)
    _flag(monkeypatch, False)
    off, _ = _run(*cell, tile)
    assert torch.equal(on, off)


@pytest.mark.parametrize(
    ("seq_q", "seq_kv", "num_splits"),
    [
        ([128], [128 + 4000], 4),  # the auto split's shape: a prefill tail over a long prefix
        ([512], [512 + 16384], 4),
        ([64], [64], 4),  # all fresh: every split walks only quantised chunk keys
        ([48, 200], [48 + 512, 200 + 96], 3),  # batch, splits on the flat index
        ([32], [32 + 300], 64),  # more splits than tiles: the clip counts codec tiles only
    ],
)
def test_split_fresh_s8_matches_its_emulation(monkeypatch, seq_q, seq_kv, num_splits):
    "Tests split fresh s8 output against its emulation."
    _flag(monkeypatch, True)
    bound = max(seq_kv)
    tile = PREDEC_TILE
    with _predec_engaged(f"q={seq_q} kv={seq_kv} S={num_splits}"):
        device = torch.device("cuda")
        cent = KCENT.to(device)
        q, cu_q, kv_cache, block_table, seq_lens = _cell(41, seq_q, seq_kv, 24, 4, device)
        cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
        fresh = _fresh(q, cu_q, seq_lens, 4, device)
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
            num_splits=num_splits,
            max_seqlen_k_bound=bound,
            **fresh,
        )
    assert torch.isfinite(new.float()).all()
    emu = _emulate_split(
        q, kv_cache, block_table, seq_lens, cu_q, 4, cent, num_splits, fresh=fresh, fresh_s8=True
    )
    for _, rel in _per_seq(emu, new, cu_q):
        assert rel <= FIDELITY_MAX, (seq_q, seq_kv, num_splits, rel)


@pytest.mark.parametrize(
    ("head_dim", "h_q", "h_kv", "cached", "s_q"),
    [
        (128, 16, 2, 64, 64),  # the chunk is the walk's whole last tile
        (128, 16, 2, 1000, 300),
        (256, 24, 4, 64, 64),
        (256, 24, 4, 2000, 500),
    ],
)
@pytest.mark.parametrize("bound", [True, False])
def test_chunk_past_the_block_table(monkeypatch, head_dim, h_q, h_kv, cached, s_q, bound):
    "Tests that the fresh s8 output is unchanged when the block table ends at the cached prefix."
    _flag(monkeypatch, True)
    device = torch.device("cuda")
    cent = KCENT.to(device)
    q, cu_q, kv_cache, table, seq_lens = _cell(
        9, [s_q], [cached + s_q], h_q, h_kv, device, head_dim
    )
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    fresh = _fresh(q, cu_q, seq_lens, h_kv, device)

    def run(block_table):
        return turbo_attn_int8_paged_varlen(
            q,
            kv_cache,
            block_table,
            cu_q,
            cu_k,
            num_kv_heads=h_kv,
            layout=fused_cs_layout(h_kv, head_dim // 2, head_dim // 2, page_size=1),
            k_centroids=cent,
            v_centroids=cent,
            vq_mode_k=False,
            vq_mode_v=False,
            softmax_scale=1.0 / math.sqrt(head_dim),
            tile=PREDEC_TILE,
            max_seqlen_k_bound=cached + s_q if bound else None,
            **fresh,
        )

    prefix = table[:, : -(-cached // BS)].contiguous()
    with _predec_engaged(f"D={head_dim} cached={cached} s_q={s_q}"):
        full = run(table)
        first = run(prefix)
        second = run(prefix)
    assert torch.equal(first, second), (first.float() - second.float()).abs().max().item()
    assert torch.equal(first, full), (first.float() - full.float()).abs().max().item()
