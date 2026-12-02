# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Tests equivalence between AOT-loaded and JIT-built prefill kernels."

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
import torch

from tkv.kernels.cute_offline import cuda_images

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="requires CUDA")

_DRIVER = textwrap.dedent(
    """
    import sys, torch
    from tkv.kernels.cuda.prefill.tests.test_prefill_prewarm_closure import (
        HEAD_DIM, K_BW, NUM_KV_HEADS, V_BW, _centroids, _paged_inputs)
    from tkv.runtime.attend.turbo_prefill_paged_loader import turbo_prefill_from_paged_cache_varlen
    import tkv.kernels.cuda.prefill.turbo_prefill_dispatch as D
    from tkv.kernels import cute_aot
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    out, s_kv, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    dev = torch.device("cuda")
    res = {}
    compiles = []
    orig = D.cute.compile
    D.cute.compile = lambda *a, **k: compiles.append(1) or orig(*a, **k)
    for name, s_q, batch, splits in (("prefill", 512, 2, 1), ("verify", 6, 3, 4)):
        torch.manual_seed(1)
        kw = dict(num_kv_heads=NUM_KV_HEADS, head_dim=HEAD_DIM, k_centroids=_centroids(K_BW, dev),
                  v_centroids=_centroids(V_BW, dev), k_bit_width=K_BW, v_bit_width=V_BW, causal=True,
                  softmax_scale=HEAD_DIM ** -0.5, s_kv_py=s_kv,
                  **_paged_inputs(s_q=s_q, s_kv=s_kv, batch=batch, device=dev))
        # Random cache bytes decode to NaN norms; give every slot finite ones
        # so the comparison below is between real attention outputs.
        lay = fused_cs_layout(num_kv_heads=NUM_KV_HEADS, k_packed_dim=kw["k_packed_dim"],
                              v_packed_dim=kw["v_packed_dim"], page_size=1)
        cache = kw["kv_cache"]
        for off, nb in ((lay["k_norm_off"], lay["k_norm_bytes"]), (lay["v_norm_off"], lay["v_norm_bytes"])):
            norms = (torch.rand(*cache.shape[:2], nb // 2, device=dev) + 0.5).to(torch.bfloat16)
            cache[..., off:off + nb] = norms.view(torch.uint8)
        if splits > 1:
            kw["num_splits"] = splits
        o = turbo_prefill_from_paged_cache_varlen(**kw)
        torch.cuda.synchronize()
        res[name] = o.detach().cpu()
    res["compiles"] = len(compiles)
    if mode == "export":
        import os
        d = os.environ["EXPORT_DIR"]
        os.makedirs(d, exist_ok=True)
        for ck, fn in D._kernel_cache.items():
            key = cute_aot.aot_key(ck)
            fn.export_to_c(os.path.join(d, key + ".o"), function_name="tkv_prefill_" + key)
    torch.save(res, out)
    """
)


def _run(tmp: Path, tag: str, s_kv: int, mode: str, env: dict) -> dict:
    script = tmp / "driver.py"
    script.write_text(_DRIVER)
    out = tmp / f"{tag}.pt"
    full = {**os.environ, "TKV_PREFILL_INT8": "0", **env}
    # Bounded: a launch that wedges its CUDA context must fail this test, not hang it.
    subprocess.run(
        [sys.executable, str(script), str(out), str(s_kv), mode], env=full, check=True, timeout=900
    )
    return torch.load(out, weights_only=False)


def _bits(t: torch.Tensor) -> torch.Tensor:
    return t.contiguous().view(torch.uint8)


@pytest.mark.timeout(1800)
def test_aot_kernel_is_the_jit_kernel(tmp_path):
    a_dir, b_dir, c_dir = (tmp_path / n for n in ("a", "b", "c"))
    a = _run(tmp_path, "A", 2048, "jit", {"CUTE_DSL_CACHE_DIR": str(a_dir)})
    assert a["compiles"] == 2
    exported = sorted((a_dir / "aot").glob("*.o"))
    assert len(exported) == 2, exported

    (b_dir / "aot").mkdir(parents=True)
    for p in exported:
        (b_dir / "aot" / p.name).write_bytes(p.read_bytes())
    b = _run(tmp_path, "B", 2048, "jit", {"CUTE_DSL_CACHE_DIR": str(b_dir)})
    assert b["compiles"] == 0, "an exported kernel was traced again"
    for name in ("prefill", "verify"):
        assert torch.isfinite(a[name]).all(), f"{name}: the reference output is not finite"
        assert torch.equal(_bits(a[name]), _bits(b[name])), name

    c = _run(
        tmp_path,
        "C",
        4096,
        "export",
        {
            "CUTE_DSL_CACHE_DIR": str(c_dir),
            "TKV_CUTE_AOT": "0",
            "EXPORT_DIR": str(tmp_path / "c_export"),
        },
    )
    assert c["compiles"] == 2
    for p in exported:
        theirs = tmp_path / "c_export" / p.name
        assert theirs.is_file(), f"C traced a different key set: {p.name} missing"
        mine_imgs, their_imgs = cuda_images(p.read_bytes()), cuda_images(theirs.read_bytes())
        assert mine_imgs, f"no CUDA image found in {p.name}"
        assert mine_imgs == their_imgs, f"{p.name}: AOT cubin differs from the JIT's"
