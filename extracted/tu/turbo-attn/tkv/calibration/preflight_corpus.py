# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Check that the calibration corpus can supply real prompts."

from __future__ import annotations

import argparse
import sys

from tkv.config import tkv_flags


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True)
    p.add_argument("--num-prompts", dest="num_prompts", type=int, required=True)
    p.add_argument("--target-tokens", dest="target_tokens", type=int, required=True)
    p.add_argument(
        "--min-unique",
        dest="min_unique",
        type=int,
        default=tkv_flags().calib_min_unique_tokens,
    )
    args = p.parse_args(argv)

    # Only rank-0 needs to check (torchrun launches N ranks); others no-op OK.
    import os

    if int(os.environ.get("RANK", "0")) != 0:
        return 0

    from transformers import AutoTokenizer

    from tkv.calibration.prompt_basket import build_balanced_basket
    from tkv.calibration.real_corpus import corpus_fingerprint

    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    try:
        ids, labels = build_balanced_basket(
            tokenizer=tok,
            target_tokens=int(args.target_tokens),
            num_prompts=int(args.num_prompts),
            device="cpu",
            domains=None,
            require_real=True,
            min_unique_tokens=int(args.min_unique),
        )
    except Exception as e:  # noqa: BLE001 — preflight must fail loud
        print(f"PREFLIGHT FAIL: {type(e).__name__}: {e}", file=sys.stderr)
        return 2

    unique_positions = int(ids.shape[0]) * int(ids.shape[1])
    distinct_rows = len({tuple(r.tolist()) for r in ids})
    if distinct_rows != ids.shape[0]:
        print(
            f"PREFLIGHT FAIL: only {distinct_rows}/{ids.shape[0]} distinct rows (tiling detected).",
            file=sys.stderr,
        )
        return 2
    if unique_positions < int(args.min_unique):
        print(
            f"PREFLIGHT FAIL: {unique_positions} unique real tokens < {args.min_unique} floor.",
            file=sys.stderr,
        )
        return 2

    fp = corpus_fingerprint()
    from collections import Counter

    print(
        f"PREFLIGHT OK: {ids.shape[0]} distinct real prompts × {ids.shape[1]} tok "
        f"= {unique_positions} unique real tokens (>= {args.min_unique})"
    )
    print(f"  domain mix: {dict(sorted(Counter(labels).items()))}")
    token_count = (
        f"total_real_tokens={fp['total_tokens']}"
        if fp["total_tokens"] is not None
        else f"cached_chars={fp['total_chars']} (token count is model-specific)"
    )
    print(f"  corpus_id={fp['corpus_id'][:16]} {token_count} distinct_vocab={fp['distinct_vocab']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
