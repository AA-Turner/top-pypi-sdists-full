"""Stage 65 tests: `_infer_none_local_type` tracks inner assignments inside loops/branches."""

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
def test_stage65_none_local_inner_assign_strict_win64(tmp_path: Path) -> None:
    src = """
def best_half(xs: list[int]) -> float:
    best_val = None
    best_seen = -1
    for x in xs:
        if x > best_seen:
            best_seen = x
            half = x * 0.5
            best_val = half + 0.25
    if best_val is not None:
        return best_val
    return -1.0

def swap_first(pairs: list[tuple[int, str]], take: bool) -> str:
    chosen = None
    if take:
        for pair in pairs:
            num, label = pair
            if num > 0:
                chosen = label
    return "none" if chosen is None else chosen

def main() -> None:
    print(best_half([2, 6, 4]))
    print(best_half([]))
    print(swap_first([(0, "z"), (3, "ok")], True))
    print(swap_first([(0, "z")], False))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s65_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "3.25",
        "-1.0",
        "ok",
        "none",
    ]


def test_stage65_none_local_inner_assign_linux64_asm() -> None:
    src = """
def pick(xs: list[int]) -> float:
    best = None
    for x in xs:
        if x > 0:
            ang = x * 1.5
            best = ang + 0.5
    return 0.0 if best is None else best

def main() -> None:
    print(pick([1, 2]))
"""
    _, emit_res = compile_to_asm(
        src, filename="s65_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm
