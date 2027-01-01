"""Stage 85 tests: SetType[TupleType/ClassType] value storage, iteration, printing, and ops."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _run_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
) -> list[str]:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=1,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / f"cache_{name}",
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
    return proc.stdout.strip().splitlines()


def test_stage85_set_tuple_and_class_linux64_cross_asm() -> None:
    src = """
from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: int
    y: int

def main() -> None:
    d: dict[tuple[int, int], int] = {(1, 0): 10, (0, 1): 20}
    ks: set[tuple[int, int]] = set(d.keys())
    print(ks)
    for rx, ry in ks:
        print(rx, ry)
    pts: set[Point] = {Point(1, 2)}
    pts.add(Point(3, 4))
    for p in pts:
        print(p.x, p.y)

if __name__ == "__main__":
    main()
"""
    _ir, emit_res = compile_to_asm(
        src, filename="s85_linux.py", target="linux64", sdk_path=SDK_DIR, compat=False
    )
    assert ".s_use_key:" in emit_res.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage85_set_tuple_and_frozen_dataclass_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass

@dataclass(frozen=True)
class Cell:
    x: int
    y: int

def compute_ports(coords: set[tuple[int, int]]) -> dict[tuple[int, int], set[str]]:
    ports_map: dict[tuple[int, int], set[str]] = {}
    for rx, ry in coords:
        p: set[str] = set()
        if (rx - 1, ry) in coords:
            p.add("W")
        if (rx + 1, ry) in coords:
            p.add("E")
        ports_map[(rx, ry)] = p
    return ports_map

def main() -> None:
    d: dict[tuple[int, int], int] = {(1, 0): 10, (0, 1): 20, (2, 0): 30}
    ks: set[tuple[int, int]] = set(d.keys())
    pm: dict[tuple[int, int], set[str]] = compute_ports(ks)
    print(len(ks), len(pm))
    print(ks)
    print(list(ks))
    first: tuple[int, int] = next(iter(ks))
    print(first[0], first[1])

    # Comprehension over tuple set
    xs: list[int] = [rx + ry * 10 for rx, ry in ks]
    print(xs)

    # Set literal, add, update, remove, discard, membership
    lit: set[tuple[int, int]] = {(0, 1), (9, 9)}
    lit.add((5, 6))
    lit.update([(7, 8)])
    lit.remove((9, 9))
    lit.discard((4, 4))
    print((5, 6) in lit, (9, 9) in lit, len(lit))

    # Set algebra preserves original tuple values for subsequent iteration
    uni: set[tuple[int, int]] = ks | lit
    inter: set[tuple[int, int]] = ks & lit
    diff: set[tuple[int, int]] = ks - lit
    sym: set[tuple[int, int]] = ks ^ lit
    print(len(uni), len(inter), len(diff), len(sym))
    u_sum: int = 0
    for ux, uy in uni:
        u_sum += ux + uy
    print(u_sum)

    # Frozen dataclass set iteration, update, and algebra
    cset: set[Cell] = {Cell(1, 2)}
    cset.add(Cell(3, 4))
    cset2: set[Cell] = {Cell(3, 4), Cell(5, 6)}
    cset.update(cset2)
    c_acc: int = 0
    for c in cset:
        c_acc += c.x * 10 + c.y
    print(len(cset), c_acc)
    c_diff: set[Cell] = cset - cset2
    cd_first: Cell = next(iter(c_diff))
    print(len(c_diff), cd_first.x, cd_first.y)
    # Also verify set-of-tuple-set printing via list & setcomp
    sc: set[tuple[int, int]] = {(c.x, c.y) for c in c_diff}
    print(sc)

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s85_sets", src, compat=False)
    assert out == [
        "3 3",
        "{(1, 0), (0, 1), (2, 0)}",
        "[(1, 0), (0, 1), (2, 0)]",
        "1 0",
        "[1, 10, 2]",
        "True False 3",
        "5 1 2 4",
        "30",
        "3 102",
        "1 1 2",
        "{(1, 2)}",
    ]
