# SPDX-License-Identifier: Apache-2.0
"""Compare BF16 and TQ KV-cache context capacity on a GPU."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_REPO = _HERE.parent

DEFAULT_MODEL = "Qwen/Qwen3.5-0.8B"
DEFAULT_GPU_UTIL = 0.92
DEFAULT_BITS = 4
DEFAULT_CTX_MIN = 4096
DEFAULT_CTX_MAX = 1_500_000

REFERENCE_CSV = _REPO / "benchmarks" / "baselines" / "qwen3.5-0.8b" / "memory_ceiling.csv"


def _check_gpu() -> None:
    """Exit if a supported CUDA GPU is unavailable."""
    try:
        import torch
    except ImportError:
        print(
            "ERROR: PyTorch is not installed. See the README's hardware-support "
            "table for required dependencies.",
            file=sys.stderr,
        )
        sys.exit(1)
    if not torch.cuda.is_available():
        print(
            "ERROR: CUDA is not available. This demo requires an SM80+ NVIDIA GPU. "
            "See the README's hardware-support table.",
            file=sys.stderr,
        )
        sys.exit(1)
    cap = torch.cuda.get_device_capability(0)
    sm = cap[0] * 10 + cap[1]
    if sm < 80:
        name = torch.cuda.get_device_name(0)
        print(
            f"ERROR: GPU {name!r} has compute capability sm_{sm}; tkv requires "
            f"sm_80+ (Ampere or newer). See the README's hardware-support table.",
            file=sys.stderr,
        )
        sys.exit(1)


def _load_reference(path: Path) -> dict[str, int]:
    """Load available BF16 and TQ4 capacity references from a CSV file."""
    if not path.exists():
        return {}
    out: dict[str, int] = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            kv = row.get("kv_dtype", "")
            try:
                m = int(row.get("max_model_len", "0"))
            except ValueError:
                continue
            if kv == "auto":
                out["bf16"] = m
            elif kv == "tkv" and str(row.get("bits", "")) == "4":
                out["tq4"] = m
    return out


def _diff_pct(a: int, b: int) -> str:
    if not b:
        return "n/a"
    return f"{(a - b) / b * 100:+.1f}%"


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument(
        "--model", default=DEFAULT_MODEL, help=f"HuggingFace model id (default: {DEFAULT_MODEL})"
    )
    ap.add_argument(
        "--gpu-util",
        type=float,
        default=DEFAULT_GPU_UTIL,
        help=f"vLLM gpu_memory_utilization (default: {DEFAULT_GPU_UTIL})",
    )
    ap.add_argument(
        "--bits",
        type=int,
        default=DEFAULT_BITS,
        help=f"TQ bit width for arm B (default: {DEFAULT_BITS})",
    )
    ap.add_argument(
        "--ctx-min",
        type=int,
        default=DEFAULT_CTX_MIN,
        help=f"Lower bound for the bisection (must fit on the GPU). Default: {DEFAULT_CTX_MIN}",
    )
    ap.add_argument(
        "--ctx-max",
        type=int,
        default=DEFAULT_CTX_MAX,
        help=f"Upper bound for the bisection (default: {DEFAULT_CTX_MAX})",
    )
    ap.add_argument(
        "--output",
        default=None,
        help="Write a JSON result file at this path. The script prints "
        "the same numbers either way.",
    )
    args = ap.parse_args()

    _check_gpu()

    # Lazy import: keeps `--help` working in worktrees that haven't built tkv.
    sys.path.insert(0, str(_REPO / "benchmarks"))
    from lib.memory_sweep import bisect_max_context  # noqa: E402

    print(f"[capacity-demo] {args.model} at gpu_util={args.gpu_util}", flush=True)

    print("[capacity-demo] arm A: BF16 KV cache", flush=True)
    arm_a = bisect_max_context(
        args.model,
        kv_dtype="auto",
        gpu_util=args.gpu_util,
        low=args.ctx_min,
        high=args.ctx_max,
    )

    print(f"[capacity-demo] arm B: TQ{args.bits} KV cache (bits={args.bits})", flush=True)
    arm_b = bisect_max_context(
        args.model,
        kv_dtype="tkv",
        gpu_util=args.gpu_util,
        low=args.ctx_min,
        high=args.ctx_max,
        bits=args.bits,
    )

    bf16 = arm_a.max_model_len
    tq4 = arm_b.max_model_len
    ratio = (tq4 / bf16) if bf16 else 0.0

    print()
    print(f"BF16: {bf16:,} tokens | TQ{args.bits}: {tq4:,} tokens | ratio: {ratio:.2f}x")
    print()

    ref = _load_reference(REFERENCE_CSV)
    if "bf16" in ref and "tq4" in ref:
        ref_ratio = (ref["tq4"] / ref["bf16"]) if ref["bf16"] else 0.0
        print(
            f"Reference (committed):  BF16={ref['bf16']:,}  "
            f"TQ4={ref['tq4']:,}  ratio={ref_ratio:.2f}x"
        )
        print(f"Your run:               BF16={bf16:,}  TQ4={tq4:,}  ratio={ratio:.2f}x")
        print(
            f"Diff vs reference:      BF16={_diff_pct(bf16, ref['bf16'])}  "
            f"TQ4={_diff_pct(tq4, ref['tq4'])}  "
            f"ratio={_diff_pct(int(ratio * 1000), int(ref_ratio * 1000))}"
        )
        print()
    else:
        print(
            f"[capacity-demo] no committed reference at {REFERENCE_CSV} "
            f"(or it lacks BF16+TQ4 rows); skipping reference diff."
        )
        print()

    print(
        f">>> capacity demo complete: TQ{args.bits} gives {ratio:.1f}x more "
        f"context than BF16 on {args.model} at gpu_util={args.gpu_util}"
    )

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        result = {
            "model": args.model,
            "gpu_util": args.gpu_util,
            "bits": args.bits,
            "arm_a_bf16": asdict(arm_a),
            "arm_b_tq": asdict(arm_b),
            "ratio": ratio,
            "reference": ref or None,
        }
        out_path.write_text(json.dumps(result, indent=2))
        print(f"[capacity-demo] wrote {out_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
