# SPDX-License-Identifier: Apache-2.0
"""Verify turbo-attn's real runtime is wired through libtkv.so + _tkv_capi (free-threaded safe)."""

from __future__ import annotations

import os
import sys

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import tkv  # noqa: E402
from tkv import _libtkv  # noqa: E402


def test_discovery_and_gil_metadata():
    paths = tkv.c_api_paths()
    assert paths["header"] and os.path.isfile(paths["header"]), f"missing tkv.h: {paths}"
    assert paths["libtkv"] and os.path.isfile(paths["libtkv"]), f"missing libtkv.so: {paths}"
    assert paths["capi_ext"] and os.path.isfile(paths["capi_ext"]), f"missing _tkv_capi: {paths}"
    capi = _libtkv.load_capi()
    assert capi is not None and _libtkv.available()
    # On Python 3.13+/3.14+, Py_MOD_GIL_NOT_USED must be declared (GIL_NOT_USED == 1)
    if sys.version_info >= (3, 13):
        assert capi.GIL_NOT_USED == 1, "expected Py_MOD_GIL_NOT_USED on Python 3.13+"
    if hasattr(sys, "_is_gil_enabled"):
        print(
            f"[runtime_wired] Python {sys.version.split()[0]} GIL_NOT_USED={capi.GIL_NOT_USED} "
            f"gil_enabled={sys._is_gil_enabled()}"
        )
    else:
        print(f"[runtime_wired] Python {sys.version.split()[0]} GIL_NOT_USED={capi.GIL_NOT_USED}")
    print(f"[runtime_wired] c_api_paths(): {paths}")


def test_gpu_runtime_routing():
    from tkv.runtime.kda import indexed_decode_logits
    from tkv.runtime.mla.output_gate import apply_output_gate
    from tkv.runtime.mla.query_rotation import prepare_query
    from tkv.runtime.mla.rope import try_mla_rope
    from tkv.runtime.sparse_selection import _reference, sparse_topk_ids

    assert _libtkv.get_mla_glue() is not None, "mla_glue fatbin not discovered"
    assert _libtkv.get_kda_mod() is not None, "kda fatbin not discovered"
    assert _libtkv.get_qsa_mod() is not None, "sparse_topk fatbin not discovered"

    torch.manual_seed(2026)

    # 1. MLA output_gate through real tkv.runtime.mla.output_gate
    v = torch.randn(8, 16, 128, dtype=torch.bfloat16, device="cuda")
    lg = torch.randn(8, 16, 128, dtype=torch.bfloat16, device="cuda")
    out_gate = apply_output_gate(v, lg)
    ref_gate = v * torch.sigmoid(lg.float()).to(v.dtype)
    assert (out_gate.float() - ref_gate.float()).abs().max().item() <= 1e-2

    # 2. MLA prepare_query through real tkv.runtime.mla.query_rotation
    x = torch.randn(4, 16, 512, dtype=torch.bfloat16, device="cuda")
    pe = torch.randn(4, 16, 64, dtype=torch.bfloat16, device="cuda")
    sc = torch.randn(512, dtype=torch.float32, device="cuda")
    s_out, r_out = prepare_query(x, pe, sc)
    assert torch.equal(s_out, x.float() * sc) and torch.equal(r_out, pe)

    # 3. MLA rope through real tkv.runtime.mla.rope
    q = torch.randn(6, 16, 192, dtype=torch.bfloat16, device="cuda")
    k = torch.randn(6, 64, dtype=torch.bfloat16, device="cuda")
    pos = torch.randint(0, 512, (6,), dtype=torch.int32, device="cuda")
    cos = torch.randn(512, 64, dtype=torch.float32, device="cuda")
    sin = torch.randn(512, 64, dtype=torch.float32, device="cuda")
    oq, ok = try_mla_rope(q, k, pos, cos, sin, interleaved=True)
    assert oq.shape == q.shape and ok.shape == k.shape

    # 4. QSA sparse_topk_ids through real tkv.runtime.sparse_selection
    scores = torch.randn(8, 1024, dtype=torch.float32, device="cuda")
    ids = sparse_topk_ids(scores, k=32, base=10, order="score")
    ref_ids = _reference(scores, None, k=32, base=10, live=None, order="score")
    assert torch.equal(ids, ref_ids)

    # 5. KDA indexed_decode_logits through real tkv.runtime.kda
    B, H, HV, D, S = 2, 4, 8, 128, 8
    qk = torch.randn(B, 1, H, D, dtype=torch.bfloat16, device="cuda") * 0.5
    vv = torch.randn(B, 1, HV, D, dtype=torch.bfloat16, device="cuda") * 0.5
    gg = torch.randn(B, 1, HV, D, dtype=torch.bfloat16, device="cuda") * 0.5
    bb = torch.randn(B, 1, HV, dtype=torch.bfloat16, device="cuda") * 0.5
    al = torch.randn(HV, dtype=torch.float32, device="cuda") * 0.2
    db = torch.randn(HV, D, dtype=torch.float32, device="cuda") * 0.2
    st = torch.randn(S, HV, D, D, dtype=torch.float32, device="cuda") * 0.1
    slots = torch.tensor([1, 5], dtype=torch.int32, device="cuda")
    out_kda = indexed_decode_logits(
        q=qk,
        k=qk,
        v=vv,
        g=gg,
        beta=bb,
        state=st,
        slots=slots,
        A_log=al,
        dt_bias=db,
        lower_bound=None,
        use_qk_l2norm_in_kernel=True,
    )
    assert out_kda.shape == vv.shape and torch.isfinite(out_kda).all()
    torch.cuda.synchronize()
    print(
        "[runtime_wired] Real turbo-attn runtime (MLA, QSA, KDA) routed through libtkv.so: ALL PASS"
    )


if __name__ == "__main__":
    test_discovery_and_gil_metadata()
    if torch.cuda.is_available():
        test_gpu_runtime_routing()
    print("[runtime_wired] ALL PASS")
