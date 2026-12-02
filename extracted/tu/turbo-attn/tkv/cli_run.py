# SPDX-License-Identifier: Apache-2.0
"Implement the calibration and warmup CLI commands."

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

import torch

from tkv import auto_calibrate
from tkv.cli import EXIT_OK, EXIT_PROBLEM
from tkv.codec import TkvCodec
from tkv.config import parse_tkv_bits, tkv_flags
from tkv.errors import TkvConfigError, TkvError
from tkv.runtime import autotune
from tkv.runtime.layout import page_layout


def run_calibrate(calibrate_args: Sequence[str]) -> int:
    """Run :func:`tkv.auto_calibrate.main` on the arguments after ``calibrate``."""
    try:
        auto_calibrate.main(list(calibrate_args))
    except SystemExit as exc:
        if exc.code is None:
            return EXIT_OK
        if isinstance(exc.code, int):
            return exc.code
        print(f"tkv calibrate: {exc.code}", file=sys.stderr)
        return EXIT_PROBLEM
    except TkvError as exc:
        print(f"tkv calibrate: {exc}", file=sys.stderr)
        return EXIT_PROBLEM
    return EXIT_OK


def warm_spec(args: argparse.Namespace, device: str) -> autotune.WarmLayerSpec:
    """One served layer of the requested shape: its codec, byte layout and an empty cache."""
    bits = parse_tkv_bits(args.bits)
    if bits.k_bits is None or bits.v_bits is None:
        raise TkvConfigError(
            f"--bits {args.bits!r}: a fractional budget serves several width pairs; "
            "warm each pair with --bits <K> or --bits k<K>v<V>"
        )
    codec = TkvCodec(
        head_dim=args.head_dim, k_bit_width=bits.k_bits, v_bit_width=bits.v_bits, device=device
    )
    slot = page_layout(
        args.num_kv_heads, args.head_dim, [(bits.k_bits, bits.v_bits)], args.page_size
    ).layers[0]
    kv_cache = torch.zeros(
        (args.num_pages, args.page_size, slot.stride), dtype=torch.uint8, device=device
    )
    return autotune.WarmLayerSpec(
        k_bw=bits.k_bits,
        v_bw=bits.v_bits,
        ops=codec,
        layout_offsets=slot.offsets,
        kv_cache=kv_cache,
        head_size=args.head_dim,
        num_kv_heads=args.num_kv_heads,
        num_heads=args.num_heads,
        o_proj_folded=args.o_proj_folded,
    )


def run_warmup(args: argparse.Namespace) -> int:
    """Warm the decode autotune for the shape in ``args`` on GPU ``args.device``."""
    if not torch.cuda.is_available():
        print(
            "tkv warmup: no usable GPU (torch.cuda.is_available() is False: there is no "
            "card, or CUDA_VISIBLE_DEVICES hides every one). The autotune tables are "
            "measured on the device that will serve, so warmup cannot run elsewhere.",
            file=sys.stderr,
        )
        return EXIT_PROBLEM
    if not 0 <= args.device < torch.cuda.device_count():
        print(
            f"tkv warmup: --device {args.device} is out of range, "
            f"{torch.cuda.device_count()} GPU(s) visible",
            file=sys.stderr,
        )
        return EXIT_PROBLEM
    device = f"cuda:{args.device}"
    try:
        spec = warm_spec(args, device)
        with torch.cuda.device(args.device):
            result = autotune.warm_autotune_layers(
                [spec],
                device=device,
                label="tkv-warmup",
                max_context_len=args.max_context_len,
            )
    except (TkvError, ValueError, autotune.WarmCompileError) as exc:
        print(f"tkv warmup: {exc}", file=sys.stderr)
        return EXIT_PROBLEM
    if not tkv_flags().autotune_splits:
        print("tkv warmup: TKV_AUTOTUNE_SPLITS is off; nothing was warmed")
        return EXIT_OK
    print(
        f"warmed {len(result.combos)} width combination(s) on "
        f"{torch.cuda.get_device_name(args.device)}: {result.swept} autotune fingerprint(s) "
        "freshly swept (0 means every table was already cached)"
    )
    return EXIT_OK
