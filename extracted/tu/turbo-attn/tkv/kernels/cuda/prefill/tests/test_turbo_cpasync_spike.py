"Times turbo_prefill and checks output parity across shapes."

import faulthandler
import statistics
import sys

import pytest
import torch

from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT, tq4_compress
from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
from tkv.kernels.loaders import TkvLoader

#: A driver script, not a pytest module: it holds no test function and needs
#: a CUDA device plus the CuTeDSL toolchain, so the CPU lane cannot run it.
pytestmark = pytest.mark.gpu

faulthandler.enable()
faulthandler.dump_traceback_later(300, repeat=False)

# Spike shapes: non-varlen B=1, GQA-free, D=128, TQ4 both sides.
SHAPES = [
    # (S_q, S_kv)
    (512, 512),
    (2048, 2048),
    (4096, 4096),
    (8192, 8192),
]
B = 1
H_q = 1
H_kv = 1
D = 128
WARMUP = 10
ITERS = 50
DTYPE = torch.bfloat16


def _make_inputs(S_q, S_kv, device):
    torch.manual_seed(0xC0FFEE ^ S_kv)
    q = torch.randn(B, S_q, H_q, D, device=device, dtype=DTYPE)
    k = torch.randn(B, S_kv, H_kv, D, device=device, dtype=DTYPE)
    v = torch.randn(B, S_kv, H_kv, D, device=device, dtype=DTYPE)
    k_packed, k_norms = tq4_compress(k, KCENT)
    v_packed, v_norms = tq4_compress(v, KCENT)
    k_packed = k_packed.to(device)
    v_packed = v_packed.to(device)
    k_norms = k_norms.to(device)
    v_norms = v_norms.to(device)
    k_cent = KCENT.to(device)
    v_cent = KCENT.to(device)
    return q, k_packed, v_packed, k_norms, v_norms, k_cent, v_cent


def _time_kernel(call_fn):
    "Return the median kernel time in microseconds."
    for _ in range(WARMUP):
        call_fn()
    torch.cuda.synchronize()
    samples = []
    for _ in range(ITERS):
        start = torch.cuda.Event(enable_timing=True)
        end = torch.cuda.Event(enable_timing=True)
        start.record()
        call_fn()
        end.record()
        end.synchronize()
        samples.append(start.elapsed_time(end) * 1e3)  # ms → µs
    return statistics.median(samples)


def _run_once(S_q, S_kv, use_staging, device, num_stages=1):
    q, k_packed, v_packed, k_norms, v_norms, k_cent, v_cent = _make_inputs(S_q, S_kv, device)
    loader = TkvLoader.from_compressed(
        k_packed=k_packed,
        v_packed=v_packed,
        k_norms=k_norms,
        v_norms=v_norms,
        k_centroids=k_cent,
        v_centroids=v_cent,
        k_bw=4,
        v_bw=4,
    )

    def call():
        # ``use_staging`` is not a dispatcher kwarg and is not forwarded;
        # the harness keeps it in the signature so the table below has a
        # column per row it prints.
        return turbo_prefill(
            q,
            loader=loader,
            causal=True,
            num_stages=num_stages,
        )

    # Correctness capture
    out = call()
    torch.cuda.synchronize()
    # Timing
    us = _time_kernel(call)
    return out, us


def main():
    assert torch.cuda.is_available(), "need CUDA"
    device = torch.device("cuda")
    print("=" * 72)
    print(f"GPU: {torch.cuda.get_device_name(0)}  CC: {torch.cuda.get_device_capability(0)}")
    print(f"Shapes: B={B} H_q={H_q} H_kv={H_kv} D={D} TQ4 causal=True")
    print(f"Warmup={WARMUP} iters={ITERS}")
    print("=" * 72)

    results = []
    for S_q, S_kv in SHAPES:
        print(f"\n---- S_q={S_q} S_kv={S_kv} ----", flush=True)
        out_sync, t_sync = _run_once(S_q, S_kv, False, device, num_stages=1)
        out_stag, t_stag = _run_once(S_q, S_kv, True, device, num_stages=1)
        # num_stages=2 with cp.async staging — design §3.2 double-buffer experiment
        try:
            out_st2, t_st2 = _run_once(S_q, S_kv, True, device, num_stages=2)
        except Exception as e:
            print(f"  cpasync(ns=2): FAILED ({type(e).__name__})")
            out_st2, t_st2 = None, float("nan")

        max_err = (out_sync.float() - out_stag.float()).abs().max().item()
        mean_err = (out_sync.float() - out_stag.float()).abs().mean().item()
        print(f"  sync        : {t_sync:9.2f} us")
        print(f"  cpasync ns=1: {t_stag:9.2f} us  ratio={t_stag / t_sync:.3f}")
        if out_st2 is not None:
            print(f"  cpasync ns=2: {t_st2:9.2f} us  ratio={t_st2 / t_sync:.3f}")
        print(f"  parity (ns=1): max_err={max_err:.4e} mean_err={mean_err:.4e}")
        assert max_err <= 1e-3, (
            f"PARITY FAIL at S={S_kv}: max_err={max_err} > 1e-3 "
            "(sync vs staging must agree within bf16 tolerance)"
        )
        results.append((S_q, S_kv, t_sync, t_stag, t_stag / t_sync, max_err, t_st2))

    # Final table
    print()
    print("=" * 72)
    print("SPIKE RESULTS")
    print("=" * 72)
    print(
        f"{'shape':<16}{'sync_us':>12}{'cpa_ns1_us':>14}{'ratio':>10}{'cpa_ns2_us':>14}{'max_err':>14}"
    )
    for S_q, S_kv, t_s, t_c, r, e, t_s2 in results:
        tag = f"{S_q}x{S_kv}"
        print(f"{tag:<16}{t_s:>12.2f}{t_c:>14.2f}{r:>10.3f}{t_s2:>14.2f}{e:>14.2e}")

    # Verdict at S=4096
    ratio_4k = next(r[4] for r in results if r[1] == 4096)
    print()
    print("=" * 72)
    if ratio_4k <= 1.05:
        print(f"VERDICT: PROCEED  (S=4096 ratio={ratio_4k:.3f} <= 1.05)")
        print("  → greenlight v2: wire full varlen, stage=2 double-buffer")
        status = 0
    else:
        print(f"VERDICT: SHELF    (S=4096 ratio={ratio_4k:.3f} > 1.05)")
        print("  → barrier floor is real. Triton / CUDA C++ are the real answers.")
        status = 1
    print("=" * 72)
    return status


if __name__ == "__main__":
    sys.exit(main())
