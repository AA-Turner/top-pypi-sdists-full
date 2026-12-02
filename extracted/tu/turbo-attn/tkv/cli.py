# SPDX-License-Identifier: Apache-2.0
"Command-line interface for tkv."

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tkv import __commit_id__, __version__, doctor
from tkv.bundle import schema
from tkv.config import (
    TKV_FLAGS,
    diagnose_unknown_tkv_envs,
    format_unknown_tkv_envs,
    render_doc,
    render_json,
    tkv_flags,
)
from tkv.errors import TkvConfigError

EXIT_OK = 0
EXIT_PROBLEM = 1
EXIT_ERROR = 2

_EPILOG = """\
exit codes:
  0  success, nothing wrong found
  1  a problem was found (a failing doctor check, an invalid TKV_* setting,
     an invalid calibration store, no usable GPU for warmup)
  2  usage error or internal error
"""


def _cmd_version(args: argparse.Namespace) -> int:
    commit = f" (commit {__commit_id__})" if __commit_id__ else ""
    print(f"turbo-attn {__version__}{commit}")
    return EXIT_OK


def _cmd_doctor(args: argparse.Namespace) -> int:
    checks = doctor.diagnose(network=args.network)
    print(doctor.render_json(checks) if args.json else doctor.render(checks))
    return EXIT_PROBLEM if doctor.exit_code(checks) else EXIT_OK


def _check_config() -> list[str]:
    """Every problem with the current ``TKV_*`` environment, one message each."""
    problems = []
    unknown = diagnose_unknown_tkv_envs()
    if unknown:
        problems.append(f"unknown TKV_* variable(s): {format_unknown_tkv_envs(unknown)}")
    try:
        tkv_flags()
    except TkvConfigError as exc:
        problems.append(str(exc))
    return problems


def _cmd_config(args: argparse.Namespace) -> int:
    if args.doc:
        print(render_doc())
        return EXIT_OK
    if args.json:
        print(render_json())
        return EXIT_OK
    if args.check:
        problems = _check_config()
        for problem in problems:
            print(f"tkv config: {problem}", file=sys.stderr)
        if not problems:
            print("tkv config: all TKV_* settings are recognised and valid")
        return EXIT_PROBLEM if problems else EXIT_OK
    known = {spec.env for spec in TKV_FLAGS.values()}
    current = sorted(k for k, v in os.environ.items() if k in known and v.strip())
    if not current:
        print("no TKV_* flag is set; every flag has its default (`tkv config --doc` lists them)")
    for name in current:
        print(f"{name}={os.environ[name]}")
    return EXIT_OK


# ── inspect-store ───────────────────────────────────────────────────────────


def _store_summary(store: dict[str, Any], path: Path) -> dict[str, Any]:
    "Summarize a calibration store for inspection."
    model = store.get("model") or {}
    entries = []
    for key, entry in sorted((store.get("calibrations") or {}).items()):
        blocks = list((entry.get("layers") or {}).values())
        entries.append(
            {
                "entry": key,
                "basis": entry.get("basis"),
                "quantizer": entry.get("quantizer"),
                "layers": len(blocks),
                "k_widths": sorted({w for b in blocks for w in schema.cell_widths(b, "k")}),
                "v_widths": sorted({w for b in blocks for w in schema.cell_widths(b, "v")}),
            }
        )
    return {
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "schema_version": store.get("schema_version"),
        "supported_schema_version": schema.SCHEMA_VERSION,
        "model": {
            "path": model.get("path"),
            "head_dim": model.get("head_dim"),
            "num_kv_heads": model.get("num_kv_heads"),
            "full_attention_layers": schema.served_layers(store),
            "sliding_attention_layers": [
                str(x) for x in model.get("sliding_attention_layers") or []
            ],
        },
        "bases": {k: (v or {}).get("kind") for k, v in sorted((store.get("bases") or {}).items())},
        "entries": entries,
        "allocations": {k: sorted(v) for k, v in sorted((store.get("allocations") or {}).items())},
    }


def _render_store_summary(summary: dict[str, Any], problems: list[str]) -> str:
    model = summary["model"]
    layers = model["full_attention_layers"]
    lines = [
        f"store:    {summary['path']} ({summary['size_bytes']:,} bytes)",
        f"schema:   v{summary['schema_version']} (this tkv reads v{summary['supported_schema_version']})",
        f"model:    {model['path']}: head_dim {model['head_dim']}, {model['num_kv_heads']} KV "
        f"heads, {len(layers)} full-attention layers ({','.join(layers)})",
        "bases:",
    ]
    lines += [f"  {name} ({kind})" for name, kind in summary["bases"].items()] or ["  (none)"]
    lines.append("entries:")
    lines += [
        f"  {e['entry']}: {e['layers']} layers, K widths {e['k_widths']}, V widths {e['v_widths']}"
        for e in summary["entries"]
    ] or ["  (none)"]
    lines.append("allocations: " + (", ".join(summary["allocations"]) or "none"))
    lines.append(f"problems: {len(problems)}")
    lines += [f"  {p}" for p in problems]
    return "\n".join(lines)


def _cmd_inspect_store(args: argparse.Namespace) -> int:
    path = Path(args.path)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"tkv inspect-store: cannot read {path} as JSON: {exc}", file=sys.stderr)
        return EXIT_PROBLEM
    if not schema.is_store(raw):
        print(f"tkv inspect-store: {path} is not a calibration store", file=sys.stderr)
        return EXIT_PROBLEM
    summary = _store_summary(raw, path)
    if raw.get("schema_version") != schema.SCHEMA_VERSION:
        problems = [
            f"schema_version {raw.get('schema_version')!r} is not v{schema.SCHEMA_VERSION}; "
            "there are no migrations, regenerate the store"
        ]
    else:
        problems = schema.store_problems(raw)
    if args.json:
        print(json.dumps({**summary, "problems": problems}, indent=2))
    else:
        print(_render_store_summary(summary, problems))
    return EXIT_PROBLEM if problems else EXIT_OK


def _run_calibrate(calibrate_args: Sequence[str]) -> int:
    from tkv.cli_run import run_calibrate  # loads the kernel stack; see tkv.cli_run

    return run_calibrate(calibrate_args)


def _cmd_warmup(args: argparse.Namespace) -> int:
    from tkv.cli_run import run_warmup  # loads the kernel stack; see tkv.cli_run

    return run_warmup(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tkv",
        description="Inspect, diagnose, calibrate and warm a turbo-attn (tkv) installation.",
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-V", "--version", action="version", version=f"turbo-attn {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>", required=True)

    p_version = sub.add_parser("version", help="print the tkv version and build commit")
    p_version.set_defaults(func=_cmd_version)

    p_doctor = sub.add_parser(
        "doctor",
        help="check this machine: torch, GPUs, CuTeDSL, nvcc, caches, TKV_* settings, engines",
        description=(
            "Report whether this machine can run tkv. Works without a GPU. Exits 1 when a "
            "check fails; warnings and notes do not change the exit code."
        ),
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_doctor.add_argument("--json", action="store_true", help="machine-readable output")
    p_doctor.add_argument(
        "--network",
        action="store_true",
        help="also contact the kernel store (by default only its configuration is reported)",
    )
    p_doctor.set_defaults(func=_cmd_doctor)

    p_config = sub.add_parser(
        "config",
        help="show the TKV_* settings in effect, document every flag, or validate the environment",
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mode = p_config.add_mutually_exclusive_group()
    mode.add_argument("--doc", action="store_true", help="print every TKV_* flag with its doc")
    mode.add_argument("--json", action="store_true", help="every flag as JSON, with its set value")
    mode.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if a TKV_* variable is unknown (with a suggestion) or has an invalid value",
    )
    p_config.set_defaults(func=_cmd_config)

    p_inspect = sub.add_parser(
        "inspect-store",
        help="summarise a calibration store file: schema, basis, shape, entries, size",
        description=(
            "Print what a calibration store holds without loading a model: its schema "
            "version, the model shape, the bases, each entry's layers and K/V widths, the "
            "fractional-budget allocations and the file size. Checks the store against the "
            "schema and exits 1 when it is unreadable or not a valid store."
        ),
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_inspect.add_argument("path", help="calibration store (a .json file)")
    p_inspect.add_argument("--json", action="store_true", help="machine-readable output")
    p_inspect.set_defaults(func=_cmd_inspect_store)

    p_calibrate = sub.add_parser(
        "calibrate",
        help="fit a model's calibration store (runs python -m tkv.auto_calibrate)",
        description=(
            "Hands-off offline calibration. Every argument after `calibrate` goes to "
            "`python -m tkv.auto_calibrate`: `tkv calibrate --help` lists its options. "
            "Needs the calibrate-hf extra: pip install 'turbo-attn[calibrate-hf]'."
        ),
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        add_help=False,
    )
    p_calibrate.set_defaults(func=lambda args: _run_calibrate([]))

    p_warmup = sub.add_parser(
        "warmup",
        help="run the decode autotune warm path for one attention shape on this GPU",
        description=(
            "Sweep and cache the decode split tables and pre-compile the decode kernels for "
            "one attention shape on the current GPU, so a later boot finds them cached. "
            "Refuses with exit 1 when no GPU is visible. TKV_* settings apply "
            "(TKV_AUTOTUNE_SPLITS=0 turns the warm path off)."
        ),
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_warmup.add_argument("--head-dim", type=int, required=True, help="attention head dimension")
    p_warmup.add_argument("--num-kv-heads", type=int, required=True, help="KV heads per rank")
    p_warmup.add_argument("--num-heads", type=int, required=True, help="query heads per rank")
    p_warmup.add_argument(
        "--bits", default="4", help="served widths: an int or k<K>v<V> (default: 4)"
    )
    p_warmup.add_argument(
        "--page-size", type=int, default=16, help="tokens per KV page: 1 or a multiple of 16"
    )
    p_warmup.add_argument(
        "--max-context-len",
        type=int,
        default=0,
        help="longest context to tune for (default 0: the default ladder)",
    )
    p_warmup.add_argument(
        "--o-proj-folded",
        action="store_true",
        help="the served o_proj already absorbed OSCAR's output rotation",
    )
    p_warmup.add_argument(
        "--num-pages", type=int, default=64, help="pages in the scratch cache (default: 64)"
    )
    p_warmup.add_argument("--device", type=int, default=0, help="visible GPU index (default: 0)")
    p_warmup.set_defaults(func=_cmd_warmup)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    "Run the tkv command and return its exit code."
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["calibrate"]:
        # Not parsed here: auto_calibrate's own parser owns its options, --help included.
        return _run_calibrate(arguments[1:])
    parser = build_parser()
    try:
        args = parser.parse_args(arguments)
    except SystemExit as exc:
        # argparse exits 0 for --help/--version and 2 for a usage error.
        return exc.code if isinstance(exc.code, int) else EXIT_ERROR
    try:
        return args.func(args)
    except BrokenPipeError:
        return EXIT_OK
    except Exception as exc:
        print(f"tkv: internal error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
