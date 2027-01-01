"""Command-line interface for pyfasmc."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from pyfasmc import __version__
from pyfasmc.compiler import build_file
from pyfasmc.errors import PyFasmcError
from pyfasmc.frontend import parse_and_validate
from pyfasmc.ir import build_ir, optimize_module


def _add_lib_path_flag(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--lib-path",
        action="append",
        type=Path,
        default=[],
        help="Additional directory containing pure-Python libraries to compile (repeatable).",
    )
    p.add_argument(
        "--override-path",
        action="append",
        type=Path,
        default=[],
        help=(
            "Optional directory searched before local/stdlib/--lib-path modules to substitute "
            "your own pure-FASM stubs for ctypes/C-extension helpers (repeatable; not needed "
            "for ordinary projects)."
        ),
    )
    p.add_argument(
        "--compat",
        action="store_true",
        help=(
            "Enable opt-in compatibility AST rewrites (e.g., unused dataclasses.field, "
            "Tuple[int, ...] color hints, local forwarding helpers) while preserving "
            "strict pure-FASM output."
        ),
    )


def _add_common_build_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--target",
        choices=("win64", "linux64"),
        default="win64",
        help="Target platform ABI (default: win64).",
    )
    p.add_argument(
        "--opt",
        type=int,
        choices=(0, 1, 2),
        default=1,
        help="Optimization level (default: 1).",
    )
    p.add_argument(
        "--sdk",
        type=Path,
        default=None,
        help="Explicit path to FASM Modern SDK root directory.",
    )
    p.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable SHA-256 build cache.",
    )
    _add_lib_path_flag(p)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyfasmc",
        description=(
            "Compile a strict static Python subset into native executables via FASM Modern SDK."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    b = sub.add_parser("build", help="Compile a Python file into a native executable.")
    b.add_argument("source", type=Path, help="Input Python source file.")
    b.add_argument("-o", "--output", type=Path, default=None, help="Output executable path.")
    b.add_argument(
        "--emit-asm",
        action="store_true",
        help="Keep generated .asm and write .pyfasm.map.json source map.",
    )
    b.add_argument(
        "--report-deps",
        action="store_true",
        help="Print every .py module/library compiled into the pure FASM output.",
    )
    b.add_argument(
        "--icon",
        type=Path,
        default=None,
        help="Optional .ico file embedded into the PE64 .rsrc section for Win64 GUI apps.",
    )
    _add_common_build_flags(b)

    c = sub.add_parser("check", help="Validate types and IR without invoking FASM.")
    c.add_argument("source", type=Path, help="Input Python source file.")
    c.add_argument(
        "--target",
        choices=("win64", "linux64"),
        default="win64",
        help="Target platform ABI (default: win64).",
    )
    c.add_argument(
        "--opt",
        type=int,
        choices=(0, 1, 2),
        default=1,
        help="Optimization level (default: 1).",
    )
    c.add_argument(
        "--report-deps",
        action="store_true",
        help="Print every .py module/library compiled into the pure FASM output.",
    )
    _add_lib_path_flag(c)

    r = sub.add_parser("run", help="Compile to a temporary executable and run it.")
    r.add_argument("source", type=Path, help="Input Python source file.")
    _add_common_build_flags(r)
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    src: Path = args.source
    if not src.is_file():
        print(f"error: source file not found: {src}", file=sys.stderr)
        raise SystemExit(1)

    if args.command == "check":
        try:
            source_text = src.resolve().read_text(encoding="utf-8-sig")
            parsed = parse_and_validate(
                source_text,
                filename=str(src.resolve()),
                module_name=src.stem,
                lib_paths=args.lib_path,
                override_paths=args.override_path,
                target=args.target,
                compat=args.compat,
            )
            opt_ir = optimize_module(build_ir(parsed), opt_level=args.opt)
        except PyFasmcError as exc:
            print(f"error: {exc}", file=sys.stderr)
            raise SystemExit(1) from exc
        print(f"OK {src} ({len(opt_ir.functions)} functions, {len(opt_ir.classes)} classes)")
        if args.report_deps:
            print(f"Compiled {len(parsed.dependencies)} dependency module(s) into pure FASM:")
            for dep in parsed.dependencies:
                print(f"  - {dep}")
        return

    if args.command == "run":
        if args.target == "linux64" and not sys.platform.startswith("linux"):
            print(
                "error: cannot run linux64 ELF64 binary natively on this platform",
                file=sys.stderr,
            )
            raise SystemExit(1)
        if args.target == "win64" and os.name != "nt":
            print(
                "error: cannot run win64 PE64 binary natively on this platform",
                file=sys.stderr,
            )
            raise SystemExit(1)
        suffix = ".exe" if args.target == "win64" else ""
        with tempfile.TemporaryDirectory(prefix="pyfasmc_run_") as tmp:
            out = Path(tmp) / f"{src.stem}{suffix}"
            try:
                res = build_file(
                    src,
                    out,
                    target=args.target,
                    opt_level=args.opt,
                    sdk_path=args.sdk,
                    use_cache=not args.no_cache,
                    lib_paths=args.lib_path,
                    override_paths=args.override_path,
                    compat=args.compat,
                )
            except PyFasmcError as exc:
                print(f"error: {exc}", file=sys.stderr)
                raise SystemExit(1) from exc
            proc = subprocess.run([str(res.assemble_result.output_path)], check=False)
            raise SystemExit(proc.returncode)

    if args.command == "build":
        default_suffix = ".exe" if args.target == "win64" else ""
        out_path: Path = (
            args.output if args.output is not None else src.with_suffix(default_suffix)
        )
        try:
            res = build_file(
                src,
                out_path,
                target=args.target,
                opt_level=args.opt,
                emit_asm=args.emit_asm,
                sdk_path=args.sdk,
                use_cache=not args.no_cache,
                lib_paths=args.lib_path,
                override_paths=args.override_path,
                compat=args.compat,
                icon_path=args.icon,
            )
        except PyFasmcError as exc:
            print(f"error: {exc}", file=sys.stderr)
            raise SystemExit(1) from exc

        cache_tag = " [cached]" if res.assemble_result.from_cache else ""
        print(f"Built {res.assemble_result.output_path}{cache_tag}")
        if args.emit_asm:
            print(f"ASM: {res.assemble_result.asm_path}")
            if res.source_map_path is not None:
                print(f"Map: {res.source_map_path}")
        if args.report_deps:
            print(f"Compiled {len(res.dependencies)} dependency module(s) into pure FASM:")
            for dep in res.dependencies:
                print(f"  - {dep}")
