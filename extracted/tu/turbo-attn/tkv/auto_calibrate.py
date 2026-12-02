#!/usr/bin/env python3
"Offline calibration CLI for writing a model's calibration store."

from __future__ import annotations

import argparse
import logging
import time
from argparse import Namespace
from pathlib import Path

from tkv import calibrations
from tkv.bit_allocator import EXTENDED_BITS
from tkv.calibration.backend import BACKEND_GROUP, installed_backends
from tkv.calibration.calibrate_centroids import calibrate_centroids
from tkv.calibration.prompt_basket import (
    POOLED_TOKEN_HEADROOM,
    min_unique_token_floor,
)
from tkv.runtime.calibration import (
    BUNDLE_VERSION_TOKEN,
    peer_scale_coverage,
    peer_scale_violations,
    validate_store,
)

logger = logging.getLogger(__name__)


def default_store_path(model_path: str) -> Path:
    """Auto-discovery path for a model's store (:func:`tkv.calibrations.cache_path`)."""
    return calibrations.cache_path(model_path)


def _stage_banner(stage: str) -> None:
    print(f"\n{'=' * 60}", flush=True)
    print(f"[auto_calibrate] {stage}", flush=True)
    print(f"{'=' * 60}", flush=True)


def assert_centroids_shippable(store: dict, path: Path) -> None:
    "Check peer-scale coverage and validate the calibration store."
    unaudited = [c for c in peer_scale_coverage(store) if c.startswith("UNAUDITED")]
    if unaudited:
        print(
            f"[auto_calibrate] peer-scale guard left {len(unaudited)} group(s) "
            f"in {path} unjudged — a clean scan below does NOT cover these:\n  "
            + "\n  ".join(unaudited)
        )
    violations = peer_scale_violations(store)
    if violations:
        raise SystemExit(
            f"[auto_calibrate] FATAL: {len(violations)} fitted codebook cell(s) "
            f"in {path} are scale outliers vs their peers:\n  " + "\n  ".join(violations)
        )
    validate_store(store, str(path))


#: The ``--backend`` default: the one backend tkv itself ships, so the default
#: resolves in every environment tkv is installed in, whichever engine is
#: present.
DEFAULT_BACKEND = "hf"


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Hands-off offline TKV calibration: fits centroids into the model's "
        "calibration store (serves int / k<K>v<V> TKV_BITS); with --smartmix also "
        "calibrates the per-layer allocation each fractional TKV_BITS budget serves.",
    )
    ap.add_argument("--model", required=True, help="Path to a HuggingFace model directory")
    ap.add_argument(
        "--output",
        default=None,
        help=(
            f"The model's calibration store, created or merged into (default: "
            f"$TKV_CALIBRATION_CACHE/<model>_{BUNDLE_VERSION_TOKEN}.json or "
            f"~/.cache/tkv/allocations/<model>_{BUNDLE_VERSION_TOKEN}.json)"
        ),
    )
    ap.add_argument(
        "--rotation",
        default=None,
        help="OSCAR rotation .pt (scripts/compute_oscar_rotations.py) to fit the "
        "centroids in; the store embeds it as the entry's basis. Omit for the Hadamard.",
    )
    ap.add_argument(
        "--smartmix",
        action="store_true",
        help="Also calibrate smart-mix allocations (stage 2), so the store serves a "
        "fractional TKV_BITS at each of --budgets. The spec, --budgets and race "
        "options apply only with it.",
    )
    ap.add_argument(
        "--backend",
        default=DEFAULT_BACKEND,
        choices=sorted(installed_backends()),
        help="Calibration backend for --smartmix (default: %(default)s). The choices are "
        "the backends installed in this environment: entry points in the "
        f"{BACKEND_GROUP!r} group, each implementing "
        "tkv.calibration.backend.CalibrationBackend and its capture_kv hook. An engine that tkv can drive in process "
        "ships its own backend and registers it there (arbi-serve registers "
        "'arbiserve', the served engine in process). 'hf' is tkv's own, "
        "engine-agnostic (a HuggingFace model with tkv's served attention; needs "
        "pip install 'turbo-attn[calibrate-hf]').",
    )
    ap.add_argument(
        "--basis",
        default=None,
        help="Store basis to calibrate (default: the store's only basis).",
    )
    ap.add_argument(
        "--fit-target",
        default=None,
        help="Served-ladder target file (prompts + forced continuations). Its first "
        "--capture-prompts prompts are captured for the proxy; a winning mix must "
        "replicate its win on the rest. Required with --smartmix.",
    )
    ap.add_argument(
        "--race-target",
        default=None,
        help="Target file of held-out prompts (none shared with --fit-target) each "
        "candidate is raced against the best uniform on. Required with --smartmix.",
    )
    ap.add_argument(
        "--capture-prompts",
        type=int,
        default=12,
        help="Prompts of --fit-target captured for the proxy (default: %(default)s).",
    )
    ap.add_argument(
        "--capture-tokens",
        type=int,
        default=1024,
        help="Tokens of each capture prompt kept (default: %(default)s).",
    )
    ap.add_argument(
        "--budgets",
        default=None,
        help="Comma-separated budgets (bits per element) to calibrate (default: "
        "3.0 to 6.0 in quarter bits).",
    )
    ap.add_argument(
        "--alpha",
        type=float,
        default=0.05,
        help="Two-sided error of each race against uniform (default: %(default)s).",
    )
    ap.add_argument("--prefill-chunk", type=int, default=256, help="Spec prefill chunk.")
    ap.add_argument("--topk", type=int, default=64, help="Spec top-K.")
    ap.add_argument(
        "--max-positions",
        type=int,
        default=None,
        help="Forced positions scored per prompt after position 0 (default: all).",
    )
    ap.add_argument(
        "--score-batch",
        type=int,
        default=1,
        metavar="N",
        help="Teacher-force N prompts per engine step instead of one. A backend that "
        "cannot batch invariantly must refuse N > 1 rather than return "
        "batch-dependent scores (default: %(default)s).",
    )
    # Stage 1 (centroids) knobs — sensible defaults
    ap.add_argument("--corpora", default="c4")
    # Lloyd pools tokens across runs, so num_runs * num_tokens is what the K=8
    # tail-coverage guard measures: one run per unit of headroom, each at the
    # floor, lands the pool on recommended_pooled_tokens(). A lower product
    # trips calibrate_centroids' fail-loud K=8 guard.
    ap.add_argument("--num-runs", type=int, default=POOLED_TOKEN_HEADROOM)
    ap.add_argument("--num-tokens", type=int, default=min_unique_token_floor())
    ap.add_argument(
        "--candidate-bits",
        default=",".join(str(b) for b in EXTENDED_BITS),
        help="Comma-separated bit widths to fit Lloyd centroids for, on both K and V. "
        "Smart-mix allocates over every width 2-8, so --smartmix needs the full ladder.",
    )
    ap.add_argument(
        "--allow-undersampled-k8",
        action="store_true",
        help="Pass-through to calibrate_centroids: disable the pooled-token floor when "
        "calibrating K=8. Diagnostic only — never for production.",
    )
    ap.add_argument(
        "--device",
        default="cuda",
        help="Device for the centroid fit and the calibration backend.",
    )
    ap.add_argument(
        "--device-map",
        default=None,
        help="HF device_map (e.g. 'auto'). Overrides --device for the model load.",
    )
    ap.add_argument(
        "--max-memory-per-gpu",
        default=None,
        help="Per-GPU memory cap under --device-map=auto, e.g. '12GiB'.",
    )
    ap.add_argument(
        "--cpu-max-memory", default="120GiB", help="CPU spill cap under --device-map=auto."
    )
    ap.add_argument(
        "--skip-centroids",
        action="store_true",
        help="Reuse the centroids already in --output; with --smartmix, only "
        "calibrate the allocations.",
    )
    return ap


def main(argv: list[str] | None = None) -> None:
    """CLI entry point: parse args and run the offline calibration pipeline."""
    args = _parser().parse_args(argv)
    if args.skip_centroids and not args.smartmix:
        raise SystemExit("--skip-centroids without --smartmix has nothing to do")
    if args.smartmix and not (args.fit_target and args.race_target):
        raise SystemExit(
            f"--smartmix --backend {args.backend} races on scoring specs: give "
            f"--fit-target and --race-target"
        )
    store_path = Path(args.output) if args.output else default_store_path(args.model)
    store_path.parent.mkdir(parents=True, exist_ok=True)
    budgets = [float(x) for x in args.budgets.split(",") if x.strip()] if args.budgets else None
    candidate_bits = tuple(sorted(set(int(b) for b in args.candidate_bits.split(",") if b.strip())))

    print(f"\n{'#' * 60}", flush=True)
    print("# TKV calibration", flush=True)
    print(f"#   model:    {args.model}", flush=True)
    print(f"#   store:    {store_path}", flush=True)
    print(
        f"#   stages:   centroids + smart-mix allocations (backend {args.backend})"
        if args.smartmix
        else "#   stages:   centroids only (add --smartmix for fractional TKV_BITS)",
        flush=True,
    )
    print(f"{'#' * 60}\n", flush=True)
    t_total = time.time()

    from tkv.runtime.calibration_store import load_store, update_store

    if args.skip_centroids:
        if not store_path.exists():
            raise SystemExit(f"--skip-centroids requires an existing store at {store_path}")
        print(f"[auto_calibrate] reusing centroids in {store_path}", flush=True)
    else:
        _stage_banner("stage 1/2 — calibrate centroids" if args.smartmix else "calibrate centroids")
        t0 = time.time()
        _fit_centroids(args, candidate_bits, store_path)
        print(f"[auto_calibrate] centroids done in {time.time() - t0:.1f}s", flush=True)
    store = load_store(str(store_path))
    assert_centroids_shippable(store, store_path)

    if not args.smartmix:
        usage = "TKV_CALIBRATION_FILE=<file> TKV_BITS=4  vllm serve ...  (int or k<K>v<V>)"
    else:
        _stage_banner("stage 2/2 — smart-mix allocations")
        t0 = time.time()
        box: dict = {}

        def calibrate(st: dict) -> None:
            box["budgets"] = _allocation_stage(st, args, budgets)

        update_store(str(store_path), store["model"], calibrate)
        print(
            f"[auto_calibrate] allocations done in {time.time() - t0:.1f}s; serves "
            f"{', '.join(f'{b:g}' for b in box['budgets'])} bpe",
            flush=True,
        )
        usage = "TKV_CALIBRATION_FILE=<file> TKV_BITS=4.25  vllm serve ..."
    validate_store(load_store(str(store_path)), str(store_path))

    elapsed = time.time() - t_total
    print(f"\n{'#' * 60}", flush=True)
    print(f"# calibration complete  ({elapsed / 60:.1f} min)", flush=True)
    print(f"# store: {store_path}", flush=True)
    print(f"# usage: {usage}", flush=True)
    print(f"{'#' * 60}\n", flush=True)


def _fit_centroids(args, candidate_bits, store_path: Path) -> None:
    "Fit centroids and merge them into the store using the selected basis."
    from tkv.oscar import installed_table, load_rotation_file, rotation_file_meta, set_oscar_table

    before = installed_table()
    set_oscar_table(
        load_rotation_file(args.rotation) if args.rotation else None,
        meta=rotation_file_meta(args.rotation) if args.rotation else None,
    )
    try:
        calibrate_centroids(
            Namespace(
                model=args.model,
                bit_width=4,
                k_bit_width=None,
                v_bit_width=None,
                multi_bits=True,
                extra_bit_widths=",".join(str(b) for b in candidate_bits),
                allow_undersampled_k8=args.allow_undersampled_k8,
                num_tokens=args.num_tokens,
                num_runs=args.num_runs,
                corpora=args.corpora,
                device=args.device.split(",")[0],
                device_map=args.device_map,
                offload_folder=None,
                max_memory_per_gpu=args.max_memory_per_gpu,
                cpu_max_memory=args.cpu_max_memory,
                output=str(store_path),
            )
        )
    finally:
        set_oscar_table(before.pre if before else None, meta=before.meta if before else None)


def _allocation_stage(store: dict, args, budgets) -> list[float]:
    "Calibrate the store's basis allocations and return the calibrated budgets."
    from tkv.bundle.schema import bases
    from tkv.calibration.allocations import DEFAULT_BUDGETS, calibrate_allocations
    from tkv.calibration.backend import ScoringSpec, load_backend
    from tkv.runtime.calibration_store import put_allocations

    have = bases(store)
    basis = args.basis or (have[0] if len(have) == 1 else None)
    if basis not in have:
        raise SystemExit(f"--basis: the store has bases {have}; name the one to calibrate")
    spec_kw = dict(
        prefill_chunk=args.prefill_chunk, topk=args.topk, max_positions=args.max_positions
    )
    fit = ScoringSpec.from_target(args.fit_target, **spec_kw)
    n_cap = int(args.capture_prompts)
    if not 0 < n_cap < len(fit.prompts) - 1:
        raise SystemExit(
            f"--capture-prompts {n_cap} leaves too few of --fit-target's "
            f"{len(fit.prompts)} prompts to replicate on"
        )
    rows = [list(p.prompt_ids)[: args.capture_tokens] for p in fit.prompts[:n_cap]]
    replicate = fit.restrict(p.idx for p in fit.prompts[n_cap:])
    race = ScoringSpec.from_target(args.race_target, **spec_kw)
    out = Path(args.output) if args.output else default_store_path(args.model)
    device = args.device.split(",")[0]
    backend = load_backend(
        args.backend,
        model=args.model,
        store=store,
        basis=basis,
        workdir=str(out.with_suffix(".calibration_work")),
        prefill_chunk=args.prefill_chunk,
        device=device,
        score_batch=args.score_batch,
    )
    try:
        table = calibrate_allocations(
            backend,
            store,
            basis,
            race_spec=race,
            replicate_spec=replicate,
            capture_rows=rows,
            budgets=budgets or DEFAULT_BUDGETS,
            alpha=args.alpha,
            device=device,
        )
    finally:
        close = getattr(backend, "close", None)
        if callable(close):
            close()
    put_allocations(store, basis=basis, table=table)
    return sorted({float(b) for v in table["verdicts"].values() for b in v["bpe"]})


if __name__ == "__main__":
    main()
