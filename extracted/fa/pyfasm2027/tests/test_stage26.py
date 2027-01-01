"""Stage 26 tests: set algebra (-,|,^,& incl. tuples), sorted(key=lambda), Optional[str] narrow."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str) -> Path:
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
    )
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_set_algebra_sorted_key_and_opt_str_narrow_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass

@dataclass
class Player:
    name: str
    score: int

def use_str(s: str) -> int:
    return len(s)

def main() -> None:
    a: set[int] = {1, 2, 3}
    b: set[int] = {2, 3, 4}
    print("i_sub", len(a - b), 1 in (a - b), 2 in (a - b))
    print("i_or", len(a | b))
    print("i_and", len(a & b))
    print("i_xor", len(a ^ b), 1 in (a ^ b), 4 in (a ^ b), 2 in (a ^ b))

    ta: set[tuple[int, int]] = {(0, 0), (1, 2)}
    tb: set[tuple[int, int]] = {(1, 2), (3, 4)}
    td: set[tuple[int, int]] = ta - tb
    print("t_sub", len(td), (0, 0) in td, (1, 2) in td)

    ps: list[Player] = [Player("a", 5), Player("b", 20), Player("c", 10)]
    top: list[Player] = sorted(ps, key=lambda p: p.score, reverse=True)
    print("sk", top[0].name, top[1].name, top[2].name)

    opt_s: str | None = "hello"
    n: int = 0
    if opt_s:
        n = use_str(opt_s)
    opt_empty: str | None = ""
    e_hit: bool = False
    if opt_empty:
        e_hit = True
    print("opt", n, e_hit)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s26_core", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "i_sub 1 True False"
    assert lines[1] == "i_or 4"
    assert lines[2] == "i_and 2"
    assert lines[3] == "i_xor 2 True True False"
    assert lines[4] == "t_sub 1 True False"
    assert lines[5] == "sk b c a"
    assert lines[6] == "opt 5 False"


def test_stage26_linux64_cross_compile() -> None:
    src = """
def main() -> None:
    a: set[int] = {1, 2}
    b: set[int] = {2, 3}
    print(len(a - b), len(a | b), len(a ^ b))
"""
    _, emit_res = compile_to_asm(
        src, filename="s26_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "_rt_dict" in emit_res.asm
