"""Stage 102 tests: `--compat` eager lowering for finite `yield` generators."""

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


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
) -> str:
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
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage102_compat_generators_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s102_gen",
        """
from typing import Iterator

class Pair:
    row: int
    col: int

    def __init__(self, row: int, col: int) -> None:
        self.row = row
        self.col = col

    def __iter__(self):
        yield self.row
        yield self.col

def grid_coords(h: int, w: int) -> Iterator[tuple[int, int]]:
    for r in range(h):
        for c in range(w):
            yield r, c

def take_until_neg(xs: list[int]) -> Iterator[int]:
    for x in xs:
        if x < 0:
            return
        yield x

def main() -> None:
    p = Pair(2, 5)
    vals = p.__iter__()
    coords = grid_coords(2, 3)
    kept = take_until_neg([1, 2, -1, 9])
    print(vals[0], vals[1], len(coords), coords[4][0], coords[4][1], len(kept), kept[1])

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert out == "2 5 6 1 1 2 2"


def test_stage102_strict_and_infinite_generators_rejected() -> None:
    with pytest.raises(PyFasmcError):
        compile_to_asm(
            "from typing import Iterator\ndef g() -> Iterator[int]:\n    yield 1\n",
            filename="strict_gen.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )
    with pytest.raises(PyFasmcError):
        compile_to_asm(
            "from typing import Iterator\n"
            "def inf() -> Iterator[int]:\n"
            "    while True:\n"
            "        yield 1\n",
            filename="inf_gen.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=True,
        )


def test_stage102_linux64_cross_compile() -> None:
    src = """
from typing import Iterator

def rng2(n: int) -> Iterator[tuple[int, int]]:
    for i in range(n):
        yield i, i * 2

def main() -> None:
    xs = rng2(3)
    print(len(xs), xs[2][1])
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s102_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
