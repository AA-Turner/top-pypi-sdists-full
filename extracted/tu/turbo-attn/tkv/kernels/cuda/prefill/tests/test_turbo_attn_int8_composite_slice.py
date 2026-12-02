"Tests int8 prefill on composite-cache slices."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill.predec_scratch import get_predec_scratch
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import (
    COS_MIN,
    FIDELITY_MAX,
    REL_L2_MAX,
    D,
    _emulate,
    _fresh,
    _per_seq,
    _random_cache,
)
from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
    DEFAULT_TILE,
    PREDEC_TILE,
    VERIFY_TILE,
    kv_cache_layout_reason,
    predec_scratch_bytes,
    scale_policy,
    turbo_attn_int8_paged_varlen,
)
from tkv.kernels.cuda_compress_store import fused_cs_layout
from tkv.runtime.attend.turbo_prefill_paged_loader import (
    force_turbo_attn_int8,
    turbo_prefill_from_paged_cache_varlen,
)

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

#: The layers of one composite page, in slot order: mixed K/V widths as a
#: smart-mix allocation promotes single sides of single layers.
LAYERS = ((4, 4), (5, 4), (4, 5), (3, 5), (5, 5))
H_Q, H_KV = 24, 4


def _refresh_launch_flags():
    from tkv.kernels.cuda.prefill import turbo_attn_int8 as ti8

    ti8.refresh_env_cache()


def _composite(total, device, seed=3):
    """One composite cache, each layer's slice filled as a valid packed stream."""
    pieces, spans, start = [], [], 0
    table = None
    for i, (k_bw, v_bw) in enumerate(LAYERS):
        cache, t = _random_cache(seed + i, H_KV, k_bw, v_bw, total, device)
        table = t if table is None else table
        pieces.append(cache)
        spans.append((start, start + cache.shape[2]))
        start += cache.shape[2]
    return torch.cat(pieces, dim=2), table, spans


def _cent(bw, device):
    from tkv.runtime.attend.prewarm import _probe_codebook

    return _probe_codebook(bw, False).to(device).contiguous().float()


def _direct(q, cache, table, cu_q, seq_lens, k_bw, v_bw, **kw):
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    return turbo_attn_int8_paged_varlen(
        q,
        cache,
        table,
        cu_q,
        cu_k,
        num_kv_heads=H_KV,
        layout=fused_cs_layout(H_KV, D * k_bw // 8, D * v_bw // 8, page_size=1),
        k_centroids=_cent(k_bw, q.device),
        v_centroids=_cent(v_bw, q.device),
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(D),
        k_bit_width=k_bw,
        v_bit_width=v_bw,
        causal=True,
        **kw,
    )


def _served(q, cache, table, cu_q, seq_lens, k_bw, v_bw, **kw):
    return turbo_prefill_from_paged_cache_varlen(
        q,
        cache,
        seq_lens=seq_lens,
        block_table=table,
        cu_seqlens_q=cu_q,
        num_kv_heads=H_KV,
        head_dim=D,
        k_packed_dim=D * k_bw // 8,
        v_packed_dim=D * v_bw // 8,
        k_centroids=_cent(k_bw, q.device),
        v_centroids=_cent(v_bw, q.device),
        k_bit_width=k_bw,
        v_bit_width=v_bw,
        causal=True,
        softmax_scale=1.0 / math.sqrt(D),
        **kw,
    )


def _cell(seed=7):
    device = torch.device("cuda")
    s_q, total = 72, 72 + 520
    composite, table, spans = _composite(total, device)
    torch.manual_seed(seed)
    q = torch.randn(s_q, H_Q, D, device=device, dtype=torch.bfloat16) * 0.5
    cu_q = torch.tensor([0, s_q], device=device, dtype=torch.int32)
    seq_lens = torch.tensor([total], device=device, dtype=torch.int32)
    return q, cu_q, seq_lens, composite, table, spans


@pytest.mark.parametrize("layer", range(len(LAYERS)))
def test_slice_is_served_bitwise_as_its_contiguous_copy(layer):
    q, cu_q, seq_lens, composite, table, spans = _cell()
    k_bw, v_bw = LAYERS[layer]
    start, end = spans[layer]
    view = composite[:, :, start:end]
    assert not view.is_contiguous() and kv_cache_layout_reason(view) is None
    flat = view.contiguous()
    for tag, kw in (
        ("default", {}),
        ("verify split-KV", dict(num_splits=8, tile=VERIFY_TILE, max_seqlen_k_bound=592)),
        ("hybrid", _fresh(q, cu_q, seq_lens, H_KV, q.device)),
        ("pre-decoded", dict(tile=PREDEC_TILE, max_seqlen_k_bound=592)),
    ):
        if tag == "pre-decoded":
            # The launcher takes the in-loop build, silently and with the same
            # output, when it gets no scratch; the check must be that the
            # pre-decode producer read the strided slice, not that it was skipped.
            need = predec_scratch_bytes(table, view, H_KV, D, 592)
            assert get_predec_scratch(need, q.device) is not None, "pre-decode would not engage"
        a = _direct(q, view, table, cu_q, seq_lens, k_bw, v_bw, **kw)
        b = _direct(q, flat, table, cu_q, seq_lens, k_bw, v_bw, **kw)
        assert torch.equal(a, b), f"layer {layer} K{k_bw}V{v_bw} {tag}: view != contiguous copy"


@pytest.mark.parametrize("pdown", [0, 1])
@pytest.mark.parametrize("layer", range(len(LAYERS)))
def test_slice_fidelity_and_parity(layer, pdown):

    q, cu_q, seq_lens, composite, table, spans = _cell(seed=11)
    k_bw, v_bw = LAYERS[layer]
    start, end = spans[layer]
    view = composite[:, :, start:end]
    new = _direct(q, view, table, cu_q, seq_lens, k_bw, v_bw, tile={**DEFAULT_TILE, "pdown": pdown})
    emu = _emulate(
        q,
        view.contiguous(),
        table,
        seq_lens,
        cu_q,
        H_KV,
        _cent(k_bw, q.device),
        k_bw=k_bw,
        v_bw=v_bw,
        v_cent=_cent(v_bw, q.device),
        policy=scale_policy({"pdown": pdown}),
    )
    with force_turbo_attn_int8(False):
        ref = _served(q, view, table, cu_q, seq_lens, k_bw, v_bw)
    ((_, fid),) = _per_seq(emu, new, cu_q)
    ((cos, rel),) = _per_seq(ref, new, cu_q)
    print(
        f"composite K{k_bw}V{v_bw} pdown={pdown}: fidelity rel={fid:.4f} | "
        f"vs cutedsl cos={cos:.5f} rel={rel:.4f}"
    )
    assert fid <= FIDELITY_MAX, fid
    assert cos >= COS_MIN and rel <= REL_L2_MAX, (cos, rel)


def test_served_route_takes_the_kernel_for_a_slice(capsys, monkeypatch):
    "Tests that the served route uses the kernel for composite-cache slices."
    q, cu_q, seq_lens, composite, table, spans = _cell(seed=13)
    k_bound = int(table.shape[1]) * int(composite.shape[1])
    for layer, (k_bw, v_bw) in enumerate(LAYERS):
        start, end = spans[layer]
        view = composite[:, :, start:end]
        for splits in (1, 3):
            monkeypatch.setenv("TKV_PREFILL_INT8_SPLIT", str(splits))
            _refresh_launch_flags()  # the launch reads its snapshot
            with force_turbo_attn_int8(True):
                routed = _served(q, view, table, cu_q, seq_lens, k_bw, v_bw)
            kw = {} if splits == 1 else dict(num_splits=splits, partials="eager")
            direct = _direct(
                q, view, table.to(torch.int32), cu_q, seq_lens, k_bw, v_bw,
                max_seqlen_k_bound=k_bound, **kw,
            )  # fmt: skip
            assert torch.equal(routed, direct), (
                f"layer {layer} splits={splits}: served route did not take the kernel"
            )
    assert "[tkv turbo_attn_int8] fallback" not in capsys.readouterr().out
