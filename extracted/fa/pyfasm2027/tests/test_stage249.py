"""Stage 249 (v0.174.0): try/AnnAssign narrowing soundness + Starred calls in --compat."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file
from pyfasmc.errors import CompileTypeError


def _run_win64(tmp_path: Path, name: str, src: str, *, compat: bool) -> list[str]:
    src_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    src_path.write_text(src, encoding="utf-8")
    build_file(src_path, exe_path, target="win64", opt_level=2, compat=compat)
    proc = subprocess.run(
        [str(exe_path)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, f"rc={proc.returncode}\nstdout={proc.stdout}\nstderr={proc.stderr}"
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]


def test_stage249_try_narrowing_and_starred_calls_win64_e2e(tmp_path: Path) -> None:
    """Verify both best_pygame regressions end-to-end on Win64."""
    src = """\
from __future__ import annotations


class Box:
    def __init__(self, label: str) -> None:
        self.label: str = label


def pick_box(fail_first: bool) -> str:
    b: Box | None = None
    for idx in range(2):
        try:
            if fail_first and idx == 0:
                raise ValueError("boom")
            b = Box("ok-" + str(idx))
            break
        except Exception:
            b: Box | None = None
    if b is None:
        try:
            b = Box("fallback")
        except Exception:
            b = Box("backup")
    return b.label


def both_narrow(fail: bool) -> int:
    val: int | None = None
    try:
        if fail:
            raise ValueError("x")
        val = 10
    except Exception:
        val = 25
    return val + 5


def read_in_except_after_throw() -> int:
    v: int | None = None
    out: int = -1
    try:
        if True:
            raise ValueError("early")
        v = 99
    except Exception:
        out = 0 if v is None else v
    return out


class Grid:
    def __init__(self) -> None:
        self.marks: list[str] = []

    def pos_to_cell(self, x: int, y: int) -> tuple[int, int] | None:
        if x < 0 or y < 0:
            return None
        return (x // 10, y // 10)

    def toggle_flag(self, row: int, col: int) -> None:
        self.marks.append(str(row) + ":" + str(col))

    def handle(self, x: int, y: int) -> int:
        coord = self.pos_to_cell(x, y)
        if coord:
            self.toggle_flag(*coord)
        return len(self.marks)


def add_pair(a: int, b: int) -> int:
    return a + b


def main() -> None:
    print("PICK", pick_box(True), pick_box(False))
    print("BOTH", both_narrow(False), both_narrow(True))
    print("EARLY", read_in_except_after_throw())

    g = Grid()
    c1 = g.handle(25, 45)
    c2 = g.handle(-1, 5)
    print("STAR", c1, c2, g.marks[0], add_pair(*(7, 8)))

    # Starred arg + unexpected kwarg in --compat raises runtime TypeError cleanly
    te_ok: bool = False
    try:
        _ = add_pair(*(1, 2), bogus=9)
    except TypeError:
        te_ok = True
    print("STAR_TE", te_ok)


if __name__ == "__main__":
    main()
"""
    lines = _run_win64(tmp_path, "s249_e2e", src, compat=True)
    assert lines == [
        "PICK ok-1 ok-0",
        "BOTH 15 30",
        "EARLY 0",
        "STAR 1 1 2:4 15",
        "STAR_TE True",
    ]


def test_stage249_strict_mode_soundness(tmp_path: Path) -> None:
    """Strict mode keeps rejecting unsound post-try uses and compiles valid try/except."""
    bad_src = """\
def f(flag: bool) -> int:
    x: int | None = None
    try:
        if flag:
            raise ValueError("e")
        x = 5
    except Exception:
        pass
    return x + 1


def main() -> None:
    print(f(False))
"""
    bad_path = tmp_path / "s249_bad_strict.py"
    bad_path.write_text(bad_src, encoding="utf-8")
    with pytest.raises(CompileTypeError):
        build_file(bad_path, tmp_path / "s249_bad_strict.exe", target="win64", compat=False)

    good_src = """\
def pick(fail: bool) -> int:
    x: int | None = None
    for i in range(2):
        try:
            if fail and i == 0:
                raise ValueError("e")
            x = i + 10
            break
        except Exception:
            x = None
    if x is None:
        return -1
    return x


def pair_sum(a: int, b: int) -> int:
    return a + b


def main() -> None:
    p: tuple[int, int] = (4, 9)
    print(pick(True), pick(False), pair_sum(*p))
"""
    lines = _run_win64(tmp_path, "s249_good_strict", good_src, compat=False)
    assert lines == ["11 10 13"]


def test_stage249_linux64_cross_compile(tmp_path: Path) -> None:
    """Verify Linux64 ELF64 cross-compilation of Stage 249 fixes."""
    src = """\
class Board:
    def mark(self, r: int, c: int) -> int:
        return r * 10 + c


def run(fail: bool) -> int:
    x: int | None = None
    try:
        if fail:
            raise ValueError("e")
        x = 3
    except Exception:
        x: int | None = None
    b = Board()
    pair: tuple[int, int] | None = (2, 4) if x is not None else None
    if pair:
        return b.mark(*pair)
    return 0


def main() -> None:
    print(run(False), run(True))
"""
    src_path = tmp_path / "s249_lin.py"
    out_path = tmp_path / "s249_lin"
    src_path.write_text(src, encoding="utf-8")
    build_file(src_path, out_path, target="linux64", opt_level=2, compat=True)
    elf = out_path.read_bytes()
    assert elf[:4] == b"\x7fELF"
    assert elf[4] == 2
