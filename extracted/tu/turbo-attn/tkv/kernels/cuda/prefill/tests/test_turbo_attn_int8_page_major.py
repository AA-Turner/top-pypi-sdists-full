"Tests that paged attention reads one layer's block of a page-major pool."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill.predec_scratch import get_predec_scratch
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_page_tail import (
    CELLS,
    _cell,
    _cent,
    _to_page_tail,
)
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import _fresh
from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
    PREDEC_TILE,
    VERIFY_TILE,
    kv_cache_layout_reason,
    predec_scratch_bytes,
    turbo_attn_int8_paged_varlen,
)
from tkv.kernels.cuda_compress_store import fused_cs_layout
from tkv.runtime.attend.turbo_prefill_paged_loader import (
    force_turbo_attn_int8,
    turbo_prefill_from_paged_cache_varlen,
)

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

#: Bytes of the other layers' blocks before and after this layer's in a page.
BEFORE, AFTER = 4096, 2048


def _page_major(cache: torch.Tensor) -> torch.Tensor:
    """``cache`` as one layer's block of each page of a wider page-major pool."""
    pages, ps, width = cache.shape
    block = ps * width
    pool = torch.randint(
        0, 256, (pages, BEFORE + block + AFTER), dtype=torch.uint8, device=cache.device
    )
    pool[:, BEFORE : BEFORE + block] = cache.reshape(pages, block)
    view = pool[:, BEFORE : BEFORE + block].view(pages, ps, width)
    assert not view.is_contiguous() and view.stride(0) == BEFORE + block + AFTER
    return view


def _layouts(cache, h_kv, k_pd, v_pd):
    tail_cache, row, tail = _to_page_tail(cache, h_kv, k_pd, v_pd)
    return (("row", cache, row), ("page-tail", tail_cache, tail))


@pytest.mark.parametrize("d,h_kv,gqa,k_bw,v_bw", CELLS)
def test_a_page_major_block_is_served_bitwise_as_its_own_tensor(d, h_kv, gqa, k_bw, v_bw):
    q, cu_q, seq_lens, cache, table = _cell(d, h_kv, gqa, k_bw, v_bw)
    k_pd, v_pd = d * k_bw // 8, d * v_bw // 8
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    common = dict(
        num_kv_heads=h_kv,
        k_centroids=_cent(k_bw, q.device),
        v_centroids=_cent(v_bw, q.device),
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(d),
        k_bit_width=k_bw,
        v_bit_width=v_bw,
        causal=True,
    )
    bound = int(seq_lens.max())
    for name, own, layout in _layouts(cache, h_kv, k_pd, v_pd):
        view = _page_major(own)
        assert kv_cache_layout_reason(view, k_pd, v_pd) is None
        for tag, kw in (
            ("default", {}),
            ("verify split-KV", dict(num_splits=8, tile=VERIFY_TILE, max_seqlen_k_bound=bound)),
            ("hybrid", _fresh(q, cu_q, seq_lens, h_kv, q.device)),
            ("pre-decoded", dict(tile=PREDEC_TILE, max_seqlen_k_bound=bound)),
        ):
            if tag == "pre-decoded":
                need = predec_scratch_bytes(table, view, h_kv, d, bound)
                assert get_predec_scratch(need, q.device) is not None, "pre-decode would not engage"
            a = turbo_attn_int8_paged_varlen(
                q, view, table, cu_q, cu_k, layout=layout, **common, **kw
            )
            b = turbo_attn_int8_paged_varlen(
                q, own, table, cu_q, cu_k, layout=layout, **common, **kw
            )
            assert torch.equal(a, b), f"D{d} H{h_kv} K{k_bw}V{v_bw} {name} {tag}: block != own"


@pytest.mark.parametrize("int8", [True, False], ids=["int8", "cutedsl"])
@pytest.mark.parametrize("d,h_kv,gqa,k_bw,v_bw", CELLS)
def test_served_route_reads_a_page_major_block(d, h_kv, gqa, k_bw, v_bw, int8):
    q, cu_q, seq_lens, cache, table = _cell(d, h_kv, gqa, k_bw, v_bw, seed=11)
    k_pd, v_pd = d * k_bw // 8, d * v_bw // 8

    def served(c):
        return turbo_prefill_from_paged_cache_varlen(
            q,
            c,
            seq_lens=seq_lens,
            block_table=table,
            cu_seqlens_q=cu_q,
            num_kv_heads=h_kv,
            head_dim=d,
            k_packed_dim=k_pd,
            v_packed_dim=v_pd,
            k_centroids=_cent(k_bw, q.device),
            v_centroids=_cent(v_bw, q.device),
            k_bit_width=k_bw,
            v_bit_width=v_bw,
            causal=True,
            softmax_scale=1.0 / math.sqrt(d),
        )

    for name, own, _ in _layouts(cache, h_kv, k_pd, v_pd):
        with force_turbo_attn_int8(int8):
            a, b = served(_page_major(own)), served(own)
        assert torch.equal(a, b), f"{name}: the served route read the block wrong"


def test_the_layout_check_admits_a_page_major_block_and_refuses_overlap():
    cache = torch.zeros(
        8, 16, fused_cs_layout(2, 64, 64, page_size=1)["total_bytes"], dtype=torch.uint8
    )
    assert kv_cache_layout_reason(_page_major(cache)) is None
    overlap = cache.as_strided(cache.shape, (16 * cache.shape[2] - 16, cache.shape[2], 1))
    assert "do not each hold" in kv_cache_layout_reason(overlap)
    odd = torch.zeros(8 * (16 * cache.shape[2] + 8), dtype=torch.uint8).as_strided(
        cache.shape, (16 * cache.shape[2] + 8, cache.shape[2], 1)
    )
    assert "not 16-byte aligned" in kv_cache_layout_reason(odd)
