"""Stage 80 tests: `--compat` rewrite `cond and truthy_literal or alt` -> `IfExp`."""

from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import PyFasmcError
from pyfasmc.frontend.compat import normalize_compat_ast

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def test_stage80_falsy_mid_not_rewritten() -> None:
    tree = normalize_compat_ast(ast.parse("def f(flag):\n    return flag and 0 or 9\n"))
    fn = tree.body[0]
    assert isinstance(fn, ast.FunctionDef)
    ret = fn.body[0]
    assert isinstance(ret, ast.Return)
    assert isinstance(ret.value, ast.BoolOp)


def test_stage80_strict_rejects_and_or_ternary_mismatch() -> None:
    src = """
def flip(turn: str) -> str:
    return turn == "b" and "w" or "b"

def main() -> None:
    print(flip("w"))
"""
    with pytest.raises(PyFasmcError):
        compile_to_asm(
            src,
            filename="s80_strict.py",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage80_and_or_ternary_compat_win64(tmp_path: Path) -> None:
    src = """
def side(turn, active):
    return turn == "b" and active and "w" or "b"

def pick_num(flag):
    return flag and 42 or 7

def main():
    print(side("b", True))
    print(side("b", False))
    print(side("w", True))
    print(pick_num(True))
    print(pick_num(False))

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s80_ter.py"
    exe_path = tmp_path / "s80_ter.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == ["w", "b", "b", "42", "7"]


def test_stage80_and_or_ternary_linux64_asm() -> None:
    src = """
def flip(turn: str) -> str:
    return turn == "b" and "w" or "b"

def main() -> None:
    print(flip("b"))
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s80_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm
