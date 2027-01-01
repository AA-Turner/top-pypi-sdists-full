"""Stage 70 tests: `compat_infer` classmethod/staticmethod call propagation."""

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
def test_stage70_compat_classmethod_and_staticmethod_inference_win64(tmp_path: Path) -> None:
    src = """
class Palette:
    @classmethod
    def score(cls, color: tuple, bonus: int = 1):
        return color[0] + color[1] + color[2] + bonus

    @staticmethod
    def scale(val, factor):
        return val * factor

def main() -> None:
    s1 = Palette.score((10, 20, 30), bonus=5)
    s2 = Palette.score((1, 2, 3))
    print(s1, s2)
    print(Palette.scale(6, 7))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s70_cm", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == ["65 7", "42"]


def test_stage70_classmethod_linux64_asm() -> None:
    src = """
class Calc:
    @classmethod
    def add_one(cls, x):
        return x + 1

def main() -> None:
    print(Calc.add_one(41))
"""
    _, emit_res = compile_to_asm(
        src, filename="s70_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm
