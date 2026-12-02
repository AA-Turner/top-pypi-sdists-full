# SPDX-License-Identifier: Apache-2.0
"Tests split-KV scratch reservation and allocation behavior."

from __future__ import annotations

import os
import sys

import pytest
import torch

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")


def _kwargs(s_q: int, cached: int, device):
    here = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "..")
    sys.path.insert(0, os.path.join(here, "tests", "kernels"))
    from prefill_split_race import build

    return build(s_q, cached, 1, 24, 4, 256, 4, device)


@pytest.fixture
def fresh_arena(monkeypatch):
    from tkv.kernels.cuda.prefill import split_scratch as ss

    monkeypatch.setattr(ss, "_ARENAS", {})
    monkeypatch.setattr(ss, "_BOOT_FLOOR", {})
    monkeypatch.setattr(ss, "_WARNED", set())
    yield ss
    torch.cuda.empty_cache()


_DEPLOY = dict(
    max_num_batched_tokens=512,
    max_model_len=4096,
    max_num_seqs=4,
    num_q_heads=24,
    num_kv_heads=4,
    head_dim=256,
    k_bit_width=4,
    v_bit_width=4,
)


@pytest.fixture
def auto_split(monkeypatch):
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8

    for k in ("TKV_PREFILL_INT8_SPLIT", "TKV_MTP_PREFILL_SPLIT", "TKV_ACCEPT_INVARIANT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("TKV_PREFILL_ROUTE_RECEIPT", "1")
    ti8.refresh_env_cache()
    yield ti8
    ti8.refresh_env_cache()


def _launch(num_seqs: int, total_q: int, max_seqlen_k: int, device):
    """A varlen prefill of ``num_seqs`` sequences, ``total_q`` queries in all,
    whose longest KV extent is ``max_seqlen_k`` -- the three inputs the
    auto-split reads."""
    from tkv.kernels.cuda_compress_store import fused_cs_layout
    from tkv.runtime.attend.prewarm import _probe_codebook

    hq, hkv, d, bw = 24, 4, 256, 4
    pd = d * bw // 8
    layout = fused_cs_layout(hkv, pd, pd, page_size=1)
    page = 16
    q_lens = [total_q // num_seqs] * num_seqs
    q_lens[0] += total_q - sum(q_lens)  # the longest holds ceil(total_q / num_seqs)
    pps = -(-max_seqlen_k // page)
    n_pages = pps * num_seqs
    cache = torch.randint(
        0, 256, (n_pages, page, layout["total_bytes"]), device=device, dtype=torch.uint8
    )
    for off in (layout["k_norm_off"], layout["v_norm_off"]):
        norms = (torch.rand(n_pages, page, hkv, device=device) + 0.5).to(torch.bfloat16)
        cache[:, :, off : off + hkv * 2] = norms.view(torch.uint8)
    table = (
        torch.randperm(n_pages, device=device).to(torch.int32).reshape(num_seqs, pps).contiguous()
    )
    cu_q = torch.tensor([0, *torch.tensor(q_lens).cumsum(0).tolist()], dtype=torch.int32)
    cb = _probe_codebook(bw, False).to(device).contiguous().float()
    return dict(
        q=torch.randn(total_q, hq, d, device=device, dtype=torch.bfloat16) * 0.5,
        kv_cache=cache,
        seq_lens=torch.full((num_seqs,), max_seqlen_k, device=device, dtype=torch.int32),
        block_table=table,
        cu_seqlens_q=cu_q.to(device),
        num_kv_heads=hkv,
        head_dim=d,
        k_packed_dim=pd,
        v_packed_dim=pd,
        k_centroids=cb,
        v_centroids=cb,
        k_bit_width=bw,
        v_bit_width=bw,
        vq_mode_k=False,
        vq_mode_v=False,
        causal=True,
        softmax_scale=d**-0.5,
        s_kv_py=max_seqlen_k,
    )


def test_the_reservation_is_counted_by_the_allocator(fresh_arena, auto_split):
    ss = fresh_arena
    device = torch.device("cuda:0")
    torch.cuda.synchronize()
    before = torch.cuda.memory_allocated(device)
    nbytes = ss.reserve_split_scratch_for_deployment(
        **_DEPLOY, int8_prefill=True, mtp_block_m=4, device=device
    )
    torch.cuda.synchronize()
    assert nbytes > 0
    assert torch.cuda.memory_allocated(device) - before >= nbytes


def test_the_worst_case_launch_runs_its_full_split_inside_the_reservation(
    fresh_arena, auto_split, monkeypatch
):
    "Tests full-split execution within a boot reservation."
    from tkv.kernels.cuda.prefill import split_demand as sd
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        force_turbo_attn_int8,
        turbo_prefill_from_paged_cache_varlen,
    )

    ss, ti8 = fresh_arena, auto_split
    device = torch.device("cuda:0")
    demand = sd.prefill_split_demand(**_DEPLOY, device=device)
    assert demand.rows > 0, f"this deployment never splits on this card: {demand.why}"
    ss.reserve_split_scratch_for_deployment(
        **_DEPLOY, int8_prefill=True, mtp_block_m=1, device=device
    )
    w = demand.witness
    kw = _launch(w["num_seqs"], w["total_q"], w["max_seqlen_k"], device)

    # REQUESTED bytes, not allocated: a request the caching allocator serves
    # from a cached block too small to split is counted at the block's size,
    # so allocated bytes depend on what earlier tests left in the cache.
    def run():
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats(device)
        base = torch.cuda.memory_stats(device)["requested_bytes.all.current"]
        out = turbo_prefill_from_paged_cache_varlen(**kw)
        torch.cuda.synchronize()
        return out, torch.cuda.memory_stats(device)["requested_bytes.all.peak"] - base

    with force_turbo_attn_int8(True):
        run()  # warm: compile
        arena = ss._ARENAS[str(device)]
        where = (arena.o.data_ptr(), arena.o.numel(), arena.lse.numel())
        before = dict(ti8._TILE_RECEIPT)
        out, grew_split = run()
        ran = {k[4] for k, n in ti8._TILE_RECEIPT.items() if n > before.get(k, 0)}
        assert ran == {w["num_splits"]}, (ran, w)
        arena = ss._ARENAS[str(device)]
        assert (arena.o.data_ptr(), arena.o.numel(), arena.lse.numel()) == where
        assert not ss._WARNED  # no launch was told the arena was too small

        monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", "1")
        ti8.refresh_env_cache()
        run()  # warm the unsplit build
        _, grew_unsplit = run()
    assert torch.isfinite(out.float()).all()
    assert grew_split <= grew_unsplit, (grew_split, grew_unsplit)


def test_a_forced_16_way_split_of_a_full_chunk_allocates_nothing(fresh_arena, monkeypatch):
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        force_turbo_attn_int8,
        turbo_prefill_from_paged_cache_varlen,
    )

    ss = fresh_arena
    device = torch.device("cuda:0")
    # a boot reservation sized for a 3-way split of the chunk, far under 16-way
    ss.reserve_split_scratch(
        num_splits=1, num_tokens=3 * 2048, num_heads=24, head_dim=256, device=device, boot=True
    )
    kw = _kwargs(2048, 16384, device)
    monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", "16")
    monkeypatch.setenv("TKV_PREFILL_ROUTE_RECEIPT", "1")
    ti8.refresh_env_cache()
    with force_turbo_attn_int8(True):
        turbo_prefill_from_paged_cache_varlen(**kw)  # warm: compile and cost measurement
        torch.cuda.synchronize()
        arena_ptr = ss._ARENAS[str(device)].o.data_ptr()
        before = dict(ti8._TILE_RECEIPT)
        torch.cuda.reset_peak_memory_stats(device)
        base = torch.cuda.memory_allocated(device)
        out = turbo_prefill_from_paged_cache_varlen(**kw)
        torch.cuda.synchronize()
    grew = torch.cuda.max_memory_allocated(device) - base
    ran = {k[4] for k, n in ti8._TILE_RECEIPT.items() if n > before.get(k, 0)}
    assert ran == {3}, ran  # the widest count the reservation holds, not 16
    assert ss._ARENAS[str(device)].o.data_ptr() == arena_ptr  # the arena never moved
    # no partials were allocated: what the call grows is its output and the
    # launch's own small scratch, far under one split's worth of partials
    one_split = 2048 * 24 * 256 * 4
    assert grew < one_split, (grew, one_split)
    assert torch.isfinite(out.float()).all()
