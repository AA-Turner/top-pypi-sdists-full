"""Stage 46 tests: IfExp truthiness Optional narrowing & list unpacking in for loops."""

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
def test_stage46_ifexp_narrow_and_list_unpack_strict_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

class Player:
    def __init__(self, name: str, score: int) -> None:
        self.name = name
        self.score = score

def describe(winner: Optional[Player], runner: Optional[Player]) -> str:
    label = winner.name if winner else "none"
    pair = f"{winner.name}:{runner.name}" if (winner and runner) else "solo"
    return f"{label}|{pair}"

def main() -> None:
    p1 = Player("Alice", 10)
    p2 = Player("Bob", 8)
    print(describe(p1, p2))
    print(describe(p1, None))
    print(describe(None, p2))

    drops: list[list[float]] = [[1.5, 2.5, 3.0, 4.0], [10.0, 20.0, 30.0, 40.0]]
    total = 0.0
    for dx, dy, _, sz in drops:
        total += dx + dy + sz
    print(f"{total:.1f}")

    bad: list[list[int]] = [[1, 2]]
    try:
        for a, b, c in bad:
            print(a + b + c)
    except ValueError:
        print("len_mismatch_err")

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s46_win64", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "Alice|Alice:Bob",
        "Alice|solo",
        "none|solo",
        "78.0",
        "len_mismatch_err",
    ]


def test_stage46_linux64_asm() -> None:
    src = """
from typing import Optional

class Item:
    def __init__(self, tag: str) -> None:
        self.tag = tag

def show(x: Optional[Item], rows: list[list[int]]) -> str:
    acc = 0
    for a, b in rows:
        acc += a + b
    return f"{x.tag if x else ''}:{acc}"

def main() -> None:
    print(show(Item("ok"), [[1, 2], [3, 4]]))
"""
    _, emit_res = compile_to_asm(
        src, filename="s46_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "unp_bad" in emit_res.asm or "ValueError: unpack length mismatch" in emit_res.asm
