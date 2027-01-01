"""Golden assembly tests for deterministic Win64 and Linux64 code generation."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import compile_to_asm
from pyfasmc.driver import FasmDriver

SDK_DIR = Path(__file__).resolve().parents[1] / "sdk"
GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)

FIB_SOURCE = """
def fib(n: int) -> int:
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)

def main() -> None:
    print(fib(10))
"""


def _normalize_asm(asm: str) -> str:
    sdk_posix = SDK_DIR.resolve().as_posix()
    return asm.replace(sdk_posix, "<SDK>")


def test_golden_win64_fib_asm() -> None:
    _, emit_res = compile_to_asm(
        FIB_SOURCE,
        filename="fib.py",
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
    )
    actual = _normalize_asm(emit_res.asm)
    golden_path = GOLDEN_DIR / "win64_fib.asm"
    if not golden_path.exists():
        pytest.fail(f"Missing golden file: {golden_path}")
    assert actual == golden_path.read_text(encoding="utf-8")


def test_golden_linux64_fib_asm() -> None:
    _, emit_res = compile_to_asm(
        FIB_SOURCE,
        filename="fib.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
    )
    actual = emit_res.asm
    golden_path = GOLDEN_DIR / "linux64_fib.asm"
    if not golden_path.exists():
        pytest.fail(f"Missing golden file: {golden_path}")
    assert actual == golden_path.read_text(encoding="utf-8")


@pytest.mark.skipif(not HAS_FASM, reason="FASM binary not available in sdk/bin")
def test_linux64_elf64_cross_assembles_cleanly(tmp_path: Path) -> None:
    _, emit_res = compile_to_asm(
        FIB_SOURCE,
        filename="fib.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    out = tmp_path / "fib_linux"
    res = drv.assemble(emit_res.asm, out, source_map=emit_res.source_map, use_cache=False)
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2  # ELFCLASS64
