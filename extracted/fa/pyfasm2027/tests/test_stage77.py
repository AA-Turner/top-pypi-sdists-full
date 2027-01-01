"""Stage 77 tests: `--compat` nested `def` defaults referencing enclosing locals."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import PyFasmcError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def test_stage77_strict_requires_annotations_for_local_default() -> None:
    src = """
def outer(flag: bool) -> int:
    base: int = 10 if flag else 20
    def inner(x, add=base):
        return x + add
    return inner(5)

def main() -> None:
    print(outer(True))
"""
    with pytest.raises(PyFasmcError):
        compile_to_asm(
            src,
            filename="s77_strict.py",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage77_nested_local_defaults_compat_win64(tmp_path: Path) -> None:
    src = """
def render(light):
    if light:
        fill = 10
        outline = 2
    else:
        fill = 30
        outline = 4
    w_stroke = 11
    shade = 99
    snap = 7

    def draw_poly(pts, fill_col=fill, line_col=outline, width=w_stroke):
        return pts + fill_col * 100 + line_col * 10 + width

    def draw_base(y=5):
        return draw_poly(y)

    def draw_snap(x, bias=snap):
        return x + bias

    snap = 500
    print(draw_poly(1))
    print(draw_poly(1, fill_col=shade))
    print(draw_base())
    print(draw_snap(3))
    print(draw_snap(3, 20))
    print(snap)

def main():
    render(True)
    render(False)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s77_compat.py"
    exe_path = tmp_path / "s77_compat.exe"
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
    assert proc.stdout.strip().splitlines() == [
        "1032",
        "9932",
        "1036",
        "10",
        "23",
        "500",
        "3052",
        "9952",
        "3056",
        "10",
        "23",
        "500",
    ]


def test_stage77_nested_local_defaults_linux64_asm() -> None:
    src = """
def outer(flag):
    base = 10 if flag else 20
    def inner(x, add=base):
        return x + add
    return inner(5)

def main():
    print(outer(True))
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s77_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm
