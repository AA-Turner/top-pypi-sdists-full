# SPDX-License-Identifier: Apache-2.0
"Tests that wide and composed wave plans match the narrow plan."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill import turbo_attn_int8 as _ti8
from tkv.kernels.cuda.prefill import wave_plan as wp
from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT
from tkv.kernels.cuda.prefill.tests.test_turbo_attn_int8_parity import _cell, _fresh
from tkv.kernels.cuda.prefill.turbo_attn_int8 import turbo_attn_int8_paged_varlen
from tkv.kernels.cuda_compress_store import fused_cs_layout

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a GPU")

H_Q, H_KV, D, S_Q, CTX = 24, 4, 128, 1400, 1400 + 3000


@pytest.fixture(params=["s8", "bf16"])
def fresh_kind(request, monkeypatch):
    monkeypatch.setenv("TKV_PREFILL_INT8_FRESH_S8", "1" if request.param == "s8" else "0")
    _ti8.refresh_env_cache()
    yield request.param
    monkeypatch.undo()
    _ti8.refresh_env_cache()


def _composable(device):
    sms = torch.cuda.get_device_properties(device).multi_processor_count
    k2 = _ti8.build_ctas_per_sm(D, 4, 4, {**_ti8.PREDEC_WIDE_TILE, "seqgrid": 0}, device)
    m_blocks = math.ceil(S_Q * (H_Q // H_KV) / _ti8.DEFAULT_TILE["tile_m"])
    return wp.composed_wide_m_blocks(m_blocks, H_KV, sms * k2)


@pytest.mark.parametrize("mod", ["plain", "window", "sink"])
@pytest.mark.parametrize("window", [0, 1024])
def test_every_wave_plan_is_the_narrow_grid(fresh_kind, mod, window):
    device = torch.device("cuda")
    assert _composable(device), "the cell must be composable on this card"
    cent = KCENT.to(device)
    q, cu_q, kv_cache, block_table, seq_lens = _cell(95, [S_Q], [CTX], H_Q, H_KV, device, D)
    cu_k = torch.nn.functional.pad(seq_lens.to(torch.int64).cumsum(0), (1, 0)).to(torch.int32)
    extra = {
        "plain": {},
        "window": {"window_size_left": 1500},
        "sink": {"learnable_sink": torch.randn(H_Q, device=device)},
    }[mod]
    args = dict(
        num_kv_heads=H_KV,
        layout=fused_cs_layout(H_KV, D // 2, D // 2, page_size=1),
        k_centroids=cent,
        v_centroids=cent,
        vq_mode_k=False,
        vq_mode_v=False,
        softmax_scale=1.0 / math.sqrt(D),
        predec_window=window,
        **_fresh(q, cu_q, seq_lens, H_KV, device),
        **extra,
    )
    launched = []
    orig = _ti8._wave_parts

    def spy(plan_in, kv_lo, kv_hi):
        parts = orig(plan_in, kv_lo, kv_hi)
        launched.extend(part for _, part in parts)
        return parts

    def run(plan):
        launched.clear()
        _ti8._wave_parts = spy
        try:
            out = turbo_attn_int8_paged_varlen(
                q, kv_cache, block_table, cu_q, cu_k,
                tile={**_ti8.PREDEC_TILE, "wave_plan": plan}, **args,
            )  # fmt: skip
        finally:
            _ti8._wave_parts = orig
        return out, list(launched)

    base, _ = run(wp.NARROW)
    assert torch.isfinite(base.float()).all()
    for plan in (wp.WIDE, wp.COMPOSED):
        got, parts = run(plan)
        label = f"{plan} window={window} {mod} fresh={fresh_kind}"
        if plan == wp.COMPOSED:
            assert any(p > 0 for p in parts) and any(p < 0 for p in parts), label
        assert torch.equal(got, base), (
            f"{label}: max |plan - narrow| = {(got.float() - base.float()).abs().max().item()}"
        )
