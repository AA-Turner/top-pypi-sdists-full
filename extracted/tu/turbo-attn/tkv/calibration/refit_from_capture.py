# SPDX-License-Identifier: Apache-2.0
"Refit a scalar Lloyd calibration ladder from captured K/V activations."

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from tkv.calibration._centroid_fit import fit_centroids_from_captured_kv
from tkv.calibration._scale_policy import MissingQProfileError
from tkv.calibration.calibrate_centroids import get_kv_cache_layers, get_num_kv_heads
from tkv.calibration.vq2_universal import load_captured_activations


def load_captured_kv_by_head(
    capture_dir: str | Path,
    kv_layers: list[tuple[int, str]],
    *,
    num_kv_heads: int,
) -> tuple[dict[int, torch.Tensor], dict[int, torch.Tensor]]:
    "Load captured K/V activations and restore their per-head shape."
    pooled = load_captured_activations(capture_dir, kv_layers)
    captured_k: dict[int, torch.Tensor] = {}
    captured_v: dict[int, torch.Tensor] = {}
    for layer_idx, _ in kv_layers:
        k, v = pooled[layer_idx]["k"], pooled[layer_idx]["v"]
        head_dim = k.shape[-1]
        if k.shape[0] % num_kv_heads != 0:
            raise ValueError(
                f"layer {layer_idx}: captured {k.shape[0]} pooled K rows, not "
                f"divisible by num_kv_heads={num_kv_heads} -- wrong num_kv_heads "
                f"or a truncated/corrupt capture file."
            )
        n = k.shape[0] // num_kv_heads
        captured_k[layer_idx] = k.reshape(n, num_kv_heads, head_dim)
        captured_v[layer_idx] = v.reshape(n, num_kv_heads, head_dim)
    return captured_k, captured_v


def load_captured_q_sqsum(
    capture_dir: str | Path,
    kv_layers: list[tuple[int, str]],
) -> dict[int, torch.Tensor]:
    "Load or compute per-channel Q sums of squares from captures."
    out: dict[int, torch.Tensor] = {}
    for layer_idx, _ in kv_layers:
        f = Path(capture_dir) / f"layer_{layer_idx:02d}.pt"
        if not f.exists():
            continue
        blob = torch.load(f, map_location="cpu")
        if not isinstance(blob, dict):
            continue
        if "q_sqsum" in blob:
            out[layer_idx] = blob["q_sqsum"].float()
        elif "q" in blob:
            q = blob["q"].reshape(-1, blob["q"].shape[-1]).float()
            out[layer_idx] = (q * q).sum(0)
    return out


def refit_scalar_ladder(
    capture_dir: str | Path,
    *,
    kv_layers: list[tuple[int, str]],
    num_kv_heads: int,
    model_name: str,
    bit_widths: list[int] = (2, 3, 4, 5, 6, 7, 8),
    oscar_rotation_path: str | Path | None = None,
) -> dict:
    "Fit a scalar Lloyd ladder from captured K/V activations."
    from tkv.oscar import installed_table, load_rotation_file, rotation_file_meta, set_oscar_table

    # Checked before the K/V load: a capture without Q cannot fit K scales, and
    # finding that out should not cost reading the whole capture first.
    q_sqsum = load_captured_q_sqsum(capture_dir, kv_layers)
    missing = [i for i, _ in kv_layers if i not in q_sqsum]
    if missing:
        raise MissingQProfileError(
            f"{capture_dir}: layer file(s) for {missing} carry no `q_sqsum` or `q`. "
            "The K-side scale exponent is derived from Q's channel profile, so this "
            "capture cannot be refit. Re-capture with Q post-RoPE (QProfile in "
            "tkv/calibration/q_profile.py)."
        )
    captured_k, captured_v = load_captured_kv_by_head(
        capture_dir, kv_layers, num_kv_heads=num_kv_heads
    )
    before = installed_table()
    if oscar_rotation_path is not None:
        set_oscar_table(
            load_rotation_file(str(oscar_rotation_path)),
            meta=rotation_file_meta(str(oscar_rotation_path)),
        )
    else:
        set_oscar_table(None)
    try:
        return fit_centroids_from_captured_kv(
            captured_k,
            captured_v,
            captured_q_sqsum=q_sqsum,
            kv_layers=kv_layers,
            num_kv_heads=num_kv_heads,
            model_name=model_name,
            bit_widths=list(bit_widths),
            diagnostics=False,
        )
    finally:
        set_oscar_table(before.pre if before else None, meta=before.meta if before else None)


# --- CLI ---------------------------------------------------------------------


class _ModelConfig:
    "Adapt model configuration data for the layer helper functions."

    def __init__(self, fields: dict) -> None:
        self._fields = fields

    def to_dict(self) -> dict:
        return self._fields


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--capture-dir",
        required=True,
        help="dir of layer_{idx:02d}.pt K/V captures, each carrying q_sqsum or q",
    )
    p.add_argument(
        "--model",
        default=None,
        help="HF model directory: its config names the KV layers (with their full/sliding "
        "kind) and the KV head count, and its basename is recorded as the store's model path.",
    )
    p.add_argument(
        "--kv-layers",
        default=None,
        help="without --model: comma-separated full-attention layer indices",
    )
    p.add_argument("--num-kv-heads", type=int, default=None, help="without --model")
    p.add_argument("--model-name", default=None, help="without --model: the store's model path")
    p.add_argument("--bit-widths", default="2,3,4,5,6,7,8")
    p.add_argument(
        "--oscar-rotation",
        default=None,
        help="Rotation .pt to fit in (scripts/compute_oscar_rotations.py output); "
        "the store embeds it as the entry's basis. Omit to fit in the Hadamard.",
    )
    p.add_argument("--out", required=True, help="calibration store to merge the fit into")
    args = p.parse_args(argv)

    if args.model:
        config = _ModelConfig(json.loads((Path(args.model) / "config.json").read_text()))
        kv_layers = get_kv_cache_layers(config)
        args.num_kv_heads = get_num_kv_heads(config)
        args.model_name = Path(args.model).name
    elif args.kv_layers and args.num_kv_heads and args.model_name:
        kv_layers = [(int(x), "full_attention") for x in args.kv_layers.split(",")]
    else:
        p.error("give --model, or all of --kv-layers, --num-kv-heads and --model-name")
    fit = refit_scalar_ladder(
        args.capture_dir,
        kv_layers=kv_layers,
        num_kv_heads=args.num_kv_heads,
        model_name=args.model_name,
        bit_widths=[int(x) for x in args.bit_widths.split(",")],
        oscar_rotation_path=args.oscar_rotation,
    )
    from tkv.runtime.calibration_store import merge_store, update_store

    store = update_store(args.out, fit["model"], lambda st: merge_store(st, fit))
    print(f"merged into {args.out} (entries {sorted(store['calibrations'])})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
