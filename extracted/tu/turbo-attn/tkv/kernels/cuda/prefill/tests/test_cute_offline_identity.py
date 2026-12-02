# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Tests that offline CUDA kernels match device JIT compilation."

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
import torch

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="requires CUDA")

_VARIANTS = ["--format", "bypass", "tkv", "hybrid", "--head-dim", "64", "512"]

_JIT = textwrap.dedent(
    """
    import json, sys, torch
    from pathlib import Path
    from tkv.kernels import cute_aot, cute_offline
    import tkv.kernels.cuda.prefill.turbo_prefill_dispatch as D

    out = Path(sys.argv[1])
    for v in cute_offline.variants(formats=("bypass", "tkv", "hybrid"), head_dims=(64, 512)):
        before = set(D._kernel_cache)
        loader = cute_offline.drive(v, torch.device("cuda"))
        torch.cuda.synchronize()
        for ck in [k for k in D._kernel_cache if k not in before]:
            key = cute_aot.aot_key(ck, D.fill_modules(loader))
            assert cute_aot.publish(key, D._kernel_cache[ck], directory=out / "aot")
    """
)


def _run(argv: list[str], env: dict) -> None:
    # Bounded: a launch that wedges its CUDA context must fail this test, not hang it.
    subprocess.run(argv, env={**os.environ, **env}, check=True, timeout=900)


def test_offline_target_matches_this_device():
    from tkv.kernels import cute_offline

    cap = torch.cuda.get_device_capability()
    target = cute_offline.target_for(cute_offline.device_arch(cap))
    assert target.capability == tuple(cap)
    props = torch.cuda.get_device_properties(0)
    assert target.smem_optin == props.shared_memory_per_block_optin


@pytest.mark.timeout(1800)
def test_offline_kernel_is_the_device_kernel(tmp_path: Path):
    from tkv.kernels import cute_offline

    arch = cute_offline.device_arch(torch.cuda.get_device_capability())
    off, jit = tmp_path / "offline", tmp_path / "jit"
    common = {"TKV_PREFILL_INT8": "0", "TKV_CUTE_AOT": "0"}
    _run(
        [
            sys.executable,
            "-m",
            "tkv.kernels.cute_offline",
            "--arch",
            arch,
            "--out",
            str(off),
            *_VARIANTS,
        ],
        {
            **common,
            "CUDA_VISIBLE_DEVICES": "",
            "CUTE_DSL_CACHE_DIR": str(off),
            "CUTE_DSL_ARCH": arch,
        },
    )
    script = tmp_path / "jit.py"
    script.write_text(_JIT)
    env = {k: v for k, v in os.environ.items() if k != "CUTE_DSL_ARCH"}
    subprocess.run(
        [sys.executable, str(script), str(jit)],
        env={**env, **common, "CUTE_DSL_CACHE_DIR": str(jit)},
        check=True,
        timeout=900,
    )
    manifest = json.loads((off / f"manifest-{arch}.json").read_text())
    offline = {r["aot_key"] for r in manifest}
    device = {p.stem for p in (jit / "aot").glob("*.o")}
    assert offline and offline == device, "the offline AOT keys are not the device's"
    for key in offline:
        mine = cute_offline.cuda_images((off / "aot" / f"{key}.o").read_bytes())
        theirs = cute_offline.cuda_images((jit / "aot" / f"{key}.o").read_bytes())
        assert mine and mine == theirs, f"{key}: offline cubin differs from the device JIT's"
