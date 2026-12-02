"Tests parity between packed-K/V and bf16-bypass Turbo prefill."

from __future__ import annotations

import sys

import pytest
import torch

# The kernels need the CuTeDSL toolchain; CPU-only CI installs (stage 1)
# don't ship it, so probe and skip cleanly instead of failing collection.
cute_dsl_missing = False
try:
    import cutlass.cute  # noqa: F401

    import tkv.kernels.cute  # noqa: F401  - the CuTeDSL support seam
except Exception:  # pragma: no cover
    cute_dsl_missing = True

pytestmark = [
    pytest.mark.gpu,
    pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA GPU not available"),
    pytest.mark.skipif(cute_dsl_missing, reason="cute-DSL toolchain not installed"),
]

DTYPE = torch.bfloat16
H_q_PER_KV = 4  # GQA ratio

# Production-realistic attention cells.
CELLS = [
    # name, B, S, H_kv, D
    ("C1_d128_hkv2", 2, 2048, 2, 128),
    ("C5_d256_hkv1", 2, 2048, 1, 256),
]

BWS = [2, 3, 4, 5, 6, 7, 8]

PASS_COSINE = 0.999
PASS_MAX_DIFF = 1.0e-2


def _build_packed_kv(B: int, S: int, H_kv: int, D: int, bw: int, device: torch.device, seed: int):
    "Builds packed indices and their bf16 dequantized reference."
    from tkv.core import pack_indices

    g = torch.Generator(device=device).manual_seed(seed)
    n_cent = 1 << bw
    # Uniform-Gaussian centroid table — what production uses for K=4 is
    # KCENT; for other widths we just need a stable table for parity.
    # The actual centroid VALUES don't matter for parity (only that
    # both sides see the same table).
    cent = (torch.linspace(-1.85, 1.85, n_cent, device=device)).to(torch.float32)
    indices = torch.randint(
        0, n_cent, (B, S, H_kv, D), generator=g, device=device, dtype=torch.int32
    )
    # Per-row norm scalar in a Gaussian-ish range.
    norms = (
        torch.rand((B, S, H_kv), generator=g, device=device, dtype=torch.float32) * 0.5 + 0.5
    ).to(torch.bfloat16)
    # Pack: indices (B, S, H_kv, D) → packed (B, S, H_kv, packed_dim) uint8.
    packed = pack_indices(indices, bit_width=bw, head_dim=D)  # uint8
    # bf16 reference: centroids[idx] * norm → (B, S, H_kv, D) bf16.
    bf16 = (cent[indices.to(torch.int64)] * norms.to(torch.float32).unsqueeze(-1)).to(
        torch.bfloat16
    )
    return packed, norms, cent, bf16


def _run_cell(B: int, S: int, H_kv: int, D: int, bw: int, device: torch.device):
    """Run one (cell, bw) parity check. Returns (cosine, max_diff)."""
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
    from tkv.kernels.loaders import BypassLoader, TkvLoader

    H_q = H_kv * H_q_PER_KV
    torch.manual_seed(0xC0FFEE ^ (bw * 1009 + S * 13))
    q = torch.randn(B, S, H_q, D, device=device, dtype=DTYPE) * 0.5

    k_packed, k_norms, k_cent, k_bf16 = _build_packed_kv(
        B, S, H_kv, D, bw, device, seed=0xA1A1A1 ^ bw
    )
    v_packed, v_norms, v_cent, v_bf16 = _build_packed_kv(
        B, S, H_kv, D, bw, device, seed=0xB2B2B2 ^ bw
    )

    # ── Arbi-bypass on bf16 reference (the ground truth) ──────────────
    bypass_loader = BypassLoader.from_bf16(k_bf16, v_bf16)
    out_bypass = turbo_prefill(
        q,
        loader=bypass_loader,
        causal=True,
    )

    # ── Arbi-TKV on packed K/V via the bw branch ────────────────────
    tkv_loader = TkvLoader.from_compressed(
        k_packed=k_packed,
        v_packed=v_packed,
        k_norms=k_norms,
        v_norms=v_norms,
        k_centroids=k_cent,
        v_centroids=v_cent,
        k_bw=bw,
        v_bw=bw,
    )
    out_tkv = turbo_prefill(
        q,
        loader=tkv_loader,
        causal=True,
    )

    # ── Compare ──────────────────────────────────────────────────────
    a = out_bypass.to(torch.float32).flatten()
    b = out_tkv.to(torch.float32).flatten()
    cosine = float(
        torch.nn.functional.cosine_similarity(a.unsqueeze(0), b.unsqueeze(0), dim=1).item()
    )
    max_diff = float((a - b).abs().max().item())
    return cosine, max_diff


@pytest.mark.parametrize("bw", BWS)
@pytest.mark.parametrize("cell", CELLS, ids=[c[0] for c in CELLS])
def test_turbo_oddk_fill_vs_bypass_parity(cell, bw):
    "Tests packed-K/V versus bf16-bypass prefill parity."
    _name, B, S, H_kv, D = cell
    cosine, max_diff = _run_cell(B, S, H_kv, D, bw, torch.device("cuda:0"))
    assert cosine >= PASS_COSINE and max_diff <= PASS_MAX_DIFF, (
        f"prefill odd-K parity FAIL ({_name}, bw={bw}): cos={cosine:.6f} "
        f"(gate {PASS_COSINE}), max_diff={max_diff:.4e} (gate "
        f"{PASS_MAX_DIFF:.0e}) — fill vs bypass diverged on the same "
        f"packed indices."
    )


def main() -> int:
    if not torch.cuda.is_available():
        print("CUDA not available — skipping", file=sys.stderr)
        return 0
    device = torch.device("cuda:0")
    fail = False
    rows = []
    for cell_name, B, S, H_kv, D in CELLS:
        for bw in BWS:
            try:
                cosine, max_diff = _run_cell(B, S, H_kv, D, bw, device)
            except Exception as e:
                rows.append((cell_name, bw, "ERROR", str(e)[:80]))
                fail = True
                continue
            ok = cosine >= PASS_COSINE and max_diff <= PASS_MAX_DIFF
            verdict = "OK " if ok else "FAIL"
            if not ok:
                fail = True
            rows.append((cell_name, bw, verdict, f"cos={cosine:.6f} max={max_diff:.4e}"))

    print(f"\n{'cell':<20} {'bw':>3} {'res':<5} info")
    print("-" * 80)
    for r in rows:
        print(f"{r[0]:<20} {r[1]:>3} {r[2]:<5} {r[3]}")

    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
