"""Stage 64 tests: `--compat` int-to-float widening for numeric tuple locals."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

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


def test_stage64_strict_rejects_narrow_tuple_reassign() -> None:
    src = """
def main() -> None:
    y: int = 10
    p = (1.5, y)
    p = (2.5, 3.5)
    print(p)
"""
    with pytest.raises(CompileTypeError, match="Expected 'int', got 'float'"):
        compile_to_asm(src, filename="s64_strict.py", sdk_path=SDK_DIR, compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage64_tuple_int_to_float_compat_win64(tmp_path: Path) -> None:
    src = """
TABLE_CY = 382

def pick(flag: bool) -> tuple[float, float]:
    best_pos = (10.5, TABLE_CY)
    if flag:
        cands = [(10.5, TABLE_CY), (22.25, 400.75)]
        for cx, cy in cands:
            best_pos = (cx, cy)
    return best_pos

def main() -> None:
    a = pick(False)
    b = pick(True)
    print(a[0], a[1])
    print(b[0], b[1])

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s64_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "10.5 382.0",
        "22.25 400.75",
    ]


def test_stage64_tuple_widening_linux64_asm() -> None:
    src = """
Y0 = 5

def main() -> None:
    p = (1.0, Y0)
    for cx, cy in [(1.0, Y0), (2.5, 3.5)]:
        p = (cx, cy)
    print(p[0], p[1])
"""
    _, emit_res = compile_to_asm(
        src, filename="s64_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm
