"""Stage 18a tests: frozen dataclasses, static/classmethod, del, sort, narrowing, and freecell."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
FREECELL_PATH = Path(r"C:\proekts\0037\freecell.py")
SRC_DIR = Path(r"C:\proekts\0037\src")
STUBS_DIR = ROOT / "examples" / "stubs"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
) -> subprocess.CompletedProcess[str]:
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
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage18a_dataclass_methods_del_sort_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Key:
    suit: int
    rank: int

    @staticmethod
    def origin() -> int:
        return 7

    @classmethod
    def make(cls, s: int, r: int) -> Key:
        return cls(s, r)

def main() -> None:
    k1 = Key.make(1, 5)
    k2 = Key(1, 5)
    k3 = Key(2, 3)
    print(k1 == k2, k1 != k3, Key.origin())

    seen: set[Key] = {k1}
    print(k2 in seen, k3 in seen)
    scores: dict[Key, int] = {k1: 42}
    print(scores[k2], len(scores))
    del scores[k2]
    print(len(scores))

    nums: list[int] = [4, 1, 3, 2, 5]
    del nums[1:3]
    print(len(nums), nums[0], nums[1], nums[2])
    del nums[1]
    print(nums == [4, 5], nums != [4, 6])

    rep: list[int] = [0] * 3
    print(len(rep), rep[2])

    words: list[str] = ["pear", "fig", "apple", "kiwi"]
    words.sort(key=lambda w: len(w))
    print(words[0], words[3])
    words.sort(key=lambda w: len(w), reverse=True)
    print(words[0], words[3])

    print(round(2.4), round(2.6), round(-2.6))
    found: int = next((x for x in [1, 3, 5, 8] if x % 2 == 0), -1)
    miss: int = next((x for x in [1, 3, 5] if x % 2 == 0), -1)
    print(found, miss)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run_win64(tmp_path, "s18a_core", src)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "True True 7",
        "True False",
        "42 1",
        "0",
        "3 4 2 5",
        "True True",
        "3 0",
        "fig apple",
        "apple fig",
        "2 3 -3",
        "8 -1",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage18a_optional_narrowing_and_ifexp_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

class Holder:
    val: Optional[int]
    label: Optional[str]

    def __init__(self, v: Optional[int], s: Optional[str]) -> None:
        self.val = v
        self.label = s

def show_val(h: Holder) -> int:
    return -1 if h.val is None else h.val + 10

def guard_exit(x: Optional[int]) -> int:
    if x is None:
        return -9
    return x * 2

def main() -> None:
    h1 = Holder(None, None)
    h2 = Holder(5, "ok")
    print(show_val(h1), show_val(h2))
    print(guard_exit(None), guard_exit(6))
    if h2.label and len(h2.label) == 2:
        print(h2.label)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run_win64(tmp_path, "s18a_opt", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "-1 15",
        "-9 12",
        "ok",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage18a_pygame_rect_clip_and_rotate_win64(tmp_path: Path) -> None:
    src = """
from pygame._core import Rect, Surface
from pygame import transform

def main() -> None:
    r1 = Rect(0, 0, 10, 10)
    r2 = Rect(4, 5, 20, 20)
    rc = r1.clip(r2)
    print(rc.x, rc.y, rc.w, rc.h)

    s = Surface(4, 2)
    s.fill(0, 0, 0)
    s.set_at(0, 0, 255, 0, 0)
    rot = transform.rotate(s, 180.0)
    px = rot.get_at(3, 1)
    print(rot.width, rot.height, px[0], px[1], px[2])

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run_win64(tmp_path, "s18a_pg", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "4 5 6 5",
        "4 2 255 0 0",
    ]


def test_stage18a_strict_mode_preserved() -> None:
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(
            """
class Box:
    def f(self, x):
        return x
""",
            target="win64",
            compat=False,
        )


@pytest.mark.skipif(not HAS_FASM, reason="FASM not available")
def test_stage18a_linux64_cross_assembly(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass

@dataclass(frozen=True)
class Pair:
    a: int
    b: int

def main() -> None:
    p = Pair(3, 4)
    d: dict[Pair, int] = {p: 99}
    del d[p]
    print(len(d))
"""
    _ir, em = compile_to_asm(src, target="linux64", opt_level=2, sdk_path=SDK_DIR)
    driver = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    out_bin = tmp_path / "s18a.elf"
    driver.assemble(em.asm, out_bin, use_cache=False)
    assert out_bin.is_file() and out_bin.read_bytes()[:4] == b"\x7fELF"


@pytest.mark.skipif(
    not (HAS_WIN64_FASM and FREECELL_PATH.is_file()),
    reason="Win64 FASM or C:\\proekts\\0037\\freecell.py not available",
)
def test_build_freecell_standalone_under_512kib(tmp_path: Path) -> None:
    exe = tmp_path / "freecell.exe"
    res = build_file(
        FREECELL_PATH,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        lib_paths=[SRC_DIR] if SRC_DIR.is_dir() else [],
        override_paths=[STUBS_DIR] if STUBS_DIR.is_dir() else [],
        compat=True,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size < 512 * 1024
