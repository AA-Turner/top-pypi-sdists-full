"Tests that paged attention reads page-tail cache slots correctly."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill.predec_scratch import get_predec_scratch
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import BS, _fresh, _random_cache
from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
    PREDEC_TILE,
    VERIFY_TILE,
    kv_cache_layout_reason,
    predec_scratch_bytes,
    turbo_attn_int8_paged_varlen,
)
from tkv.kernels.cuda_compress_store import fused_cs_layout, layout_of_cache, slot_section
from tkv.runtime.attend.turbo_prefill_paged_loader import (
    force_turbo_attn_int8,
    turbo_prefill_from_paged_cache_varlen,
)

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

#: (head_dim, H_kv, GQA, K bits, V bits): the shapes whose page-tail slot is
#: narrower than the row slot.
CELLS = ((128, 2, 8, 4, 4), (128, 2, 8, 3, 5), (256, 1, 8, 4, 4))


def _to_page_tail(cache, h_kv, k_pd, v_pd):
    row = fused_cs_layout(h_kv, k_pd, v_pd, page_size=1)
    tail = fused_cs_layout(h_kv, k_pd, v_pd, page_size=cache.shape[1])
    assert tail["norm_stride"] and tail["total_bytes"] < row["total_bytes"]
    out = torch.zeros(*cache.shape[:2], tail["total_bytes"], dtype=torch.uint8, device=cache.device)
    for sec in ("k_packed", "v_packed", "k_norm", "v_norm"):
        nb, norm = row[f"{sec}_bytes"], sec.endswith("norm")
        slot_section(out, tail[f"{sec}_off"], nb, tail["norm_stride"], norm).copy_(
            slot_section(cache, row[f"{sec}_off"], nb, 0, norm)
        )
    assert layout_of_cache(out, h_kv, k_pd, v_pd) == tail
    return out, row, tail


def _cent(bw, device):
    from tkv.runtime.attend.prewarm import _probe_codebook

    return _probe_codebook(bw, False).to(device).contiguous().float()


def _cell(d, h_kv, gqa, k_bw, v_bw, seed=7):
    device = torch.device("cuda")
    s_q, total = 72, 72 + 520
    cache, table = _random_cache(seed, h_kv, k_bw, v_bw, total, device, head_dim=d)
    torch.manual_seed(seed)
    q = torch.randn(s_q, h_kv * gqa, d, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
    seq_lens = torch.tensor([total], device=device, dtype=torch.int32)
    return q, cu_q, seq_lens, cache, table


@pytest.mark.parametrize("d,h_kv,gqa,k_bw,v_bw", CELLS)
def test_page_tail_cache_is_served_bitwise_as_its_row_twin(d, h_kv, gqa, k_bw, v_bw):
    assert BS % 16 == 0
    q, cu_q, seq_lens, cache, table = _cell(d, h_kv, gqa, k_bw, v_bw)
    k_pd, v_pd = d * k_bw // 8, d * v_bw // 8
    tail_cache, row, tail = _to_page_tail(cache, h_kv, k_pd, v_pd)
    assert kv_cache_layout_reason(tail_cache, k_pd, v_pd) is None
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
    for tag, kw in (
        ("default", {}),
        ("verify split-KV", dict(num_splits=8, tile=VERIFY_TILE, max_seqlen_k_bound=bound)),
        ("hybrid", _fresh(q, cu_q, seq_lens, h_kv, q.device)),
        ("pre-decoded", dict(tile=PREDEC_TILE, max_seqlen_k_bound=bound)),
    ):
        if tag == "pre-decoded":
            need = predec_scratch_bytes(table, tail_cache, h_kv, d, bound)
            assert get_predec_scratch(need, q.device) is not None, "pre-decode would not engage"
        a = turbo_attn_int8_paged_varlen(
            q, tail_cache, table, cu_q, cu_k, layout=tail, **common, **kw
        )
        b = turbo_attn_int8_paged_varlen(q, cache, table, cu_q, cu_k, layout=row, **common, **kw)
        assert torch.equal(a, b), f"D{d} H{h_kv} K{k_bw}V{v_bw} {tag}: page tail != row slots"


@pytest.mark.parametrize("int8", [True, False], ids=["int8", "cutedsl"])
@pytest.mark.parametrize("d,h_kv,gqa,k_bw,v_bw", CELLS)
def test_served_route_reads_the_page_tail(d, h_kv, gqa, k_bw, v_bw, int8):
    q, cu_q, seq_lens, cache, table = _cell(d, h_kv, gqa, k_bw, v_bw, seed=11)
    k_pd, v_pd = d * k_bw // 8, d * v_bw // 8
    tail_cache, _, _ = _to_page_tail(cache, h_kv, k_pd, v_pd)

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

    with force_turbo_attn_int8(int8):
        a, b = served(tail_cache), served(cache)
    assert torch.equal(a, b)
