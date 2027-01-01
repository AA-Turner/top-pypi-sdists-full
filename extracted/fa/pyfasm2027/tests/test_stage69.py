"""Stage 69 tests: local Optional dict records and trailing `x = None` reset narrowing."""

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
def test_stage69_local_opt_dict_record_and_trailing_none_compat_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

class Card:
    def __init__(self, r: int) -> None:
        self.r = r

def main() -> None:
    cells: list[Optional[Card]] = [Card(9)]
    dragging = None
    card = cells[0]
    if card:
        dragging = {
            "src_type": "freecell",
            "src_idx": 2,
            "cards": [card],
            "offset_x": 5,
            "offset_y": 7,
        }
    if dragging:
        print(
            dragging["src_type"],
            dragging["src_idx"],
            dragging["cards"][0].r,
            dragging["offset_x"] + dragging["offset_y"],
        )
        dragging = None
    print(dragging is None)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s69_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "freecell 2 9 12",
        "True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage69_trailing_none_reset_strict_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

def consume(x: Optional[int]) -> int:
    total: int = 0
    if x is not None:
        total = x + 10
        x = None
    if x is None:
        return total + 1
    return -1

def main() -> None:
    print(consume(5))
    print(consume(None))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s69_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == ["16", "1"]


def test_stage69_linux64_asm() -> None:
    src = """
def main() -> None:
    d = None
    d = {"kind": "ok", "count": 3}
    if d:
        print(d["kind"], d["count"])
        d = None
    print(d is None)
"""
    _, emit_res = compile_to_asm(
        src, filename="s69_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm
