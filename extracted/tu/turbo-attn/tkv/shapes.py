# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Utilities for listing attention shapes and planning their kernel arguments."

from __future__ import annotations

import sys
from pathlib import Path

__all__ = ["SHAPE_STORE", "names", "path", "selector_args"]

#: The shipped store (``tkv.calibrations``) a shape is planned on.
SHAPE_STORE = "gpt-oss-20b"

_DIR = Path(__file__).resolve().parent / "data" / "shapes"


def names() -> list[str]:
    """Every shape that ships, sorted."""
    return sorted(p.parent.name for p in _DIR.glob("*/config.json"))


def path(name: str) -> Path:
    """The directory holding shape ``name``'s config.json."""
    found = _DIR / name
    if not (found / "config.json").is_file():
        raise ValueError(f"no attention shape {name!r}; shapes: {', '.join(names()) or 'none'}")
    return found


def selector_args(name: str, num_spec_tokens: int, *, tp: int = 1, ring: bool = False) -> list[str]:
    """``tkv.kernels.precompile`` arguments that plan shape ``name`` at one MTP depth."""
    if int(num_spec_tokens) < 0:
        raise ValueError(f"num_spec_tokens {num_spec_tokens} < 0")
    args = [
        "--from-store",
        "--uniform-only",
        "--every-codec",
        "--store",
        SHAPE_STORE,
        "--model",
        str(path(name)),
        "--tensor-parallel-size",
        str(int(tp)),
        "--num-spec-tokens",
        str(int(num_spec_tokens)),
    ]
    if ring:
        args.append("--ring")
    return args


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="python -m tkv.shapes", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("names")
    a = sub.add_parser("args", help="print the selector arguments for one shape at one depth")
    a.add_argument("name")
    a.add_argument("num_spec_tokens", type=int)
    a.add_argument("--tp", type=int, default=1)
    a.add_argument("--ring", action="store_true")
    ns = ap.parse_args(argv)
    if ns.cmd == "names":
        print("\n".join(names()))
        return 0
    print(" ".join(selector_args(ns.name, ns.num_spec_tokens, tp=ns.tp, ring=ns.ring)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
