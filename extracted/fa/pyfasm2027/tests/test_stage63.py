"""Stage 63 tests: 1-argument `next(generator_expr)` raising StopIteration when exhausted."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str, *, compat: bool = False) -> Path:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage63_next_genexpr_one_arg_strict_win64(tmp_path: Path) -> None:
    src = """
class Ball:
    def __init__(self, kind: str, val: int) -> None:
        self.kind = kind
        self.val = val

def main() -> None:
    balls: list[Ball] = [Ball("red", 1), Ball("black", 7), Ball("red", 2)]
    blk = next(b for b in balls if b.kind == "black")
    first_red = next(b for b in balls if b.kind == "red")
    print(blk.kind, blk.val)
    print(first_red.kind, first_red.val)

    missing_msg = "none"
    try:
        _ = next(b for b in balls if b.kind == "blue")
    except ValueError as e:
        missing_msg = str(e)
    print(missing_msg)

    fallback = next((b.val for b in balls if b.kind == "pink"), -1)
    opt_hit = next((b for b in balls if b.val == 7), None)
    print(fallback, opt_hit is not None)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s63_next", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "black 7",
        "red 1",
        "StopIteration",
        "-1 True",
    ]


def test_stage63_next_genexpr_one_arg_linux64_asm() -> None:
    src = """
def main() -> None:
    xs: list[int] = [3, 6, 9]
    first = next(x for x in xs if x > 4)
    print(first)
"""
    _, emit_res = compile_to_asm(
        src, filename="s63_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm
