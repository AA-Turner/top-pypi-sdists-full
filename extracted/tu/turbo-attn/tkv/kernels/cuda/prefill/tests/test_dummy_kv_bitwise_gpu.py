"Test that dummy K/V payloads do not affect prefill outputs."

from __future__ import annotations

import math

import pytest
import torch

from tkv.kernels.cuda.prefill import turbo_prefill_dispatch as disp
from tkv.kernels.cuda.prefill.tests.test_turbo_varlen_parity import (
    KCENT,
    _make_case,
    _run_varlen,
)

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="needs a CUDA device")


def _backed_poisoned(donor: torch.Tensor, shape: tuple[int, ...]) -> torch.Tensor:
    "Create a NaN-filled tensor with the requested shape."
    buf = torch.empty(shape, dtype=donor.dtype, device=donor.device)
    buf.fill_(float("nan"))
    return buf


@pytest.mark.parametrize(
    ("label", "sq", "sk"),
    [
        ("B=1 S_q=512 S_kv=512", [512], [512]),
        ("B=3 chunked", [512, 1024, 2048], [512, 1024, 2048]),
        ("B=4 lm-eval", [1, 1, 1, 1], [200, 500, 1500, 3800]),
    ],
)
def test_dummy_payload_never_reaches_the_output(label, sq, sk, monkeypatch):
    device = torch.device("cuda")
    centroids = KCENT.to(device)
    BS, H_q, H_kv, D = 16, 4, 4, 128
    args = _make_case(42, sq, sk, H_q, H_kv, D, BS, device)
    q_all, q_starts, kv_cache, block_table, seq_lens, k_pd, v_pd = args

    def run():
        return _run_varlen(
            q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
        )

    shipped = run().clone()
    with monkeypatch.context() as m:
        m.setattr(disp, "_dummy_kv_like", _backed_poisoned)
        poisoned = run().clone()

    assert torch.equal(shipped, poisoned), (
        f"{label}: the dummy K/V payload reached the output — a NaN-backed mK/mV "
        f"changed the result, so aliasing it onto the output tensor is NOT sound."
    )
    assert not torch.isnan(shipped).any()
    assert math.isfinite(float(shipped.float().abs().max()))
