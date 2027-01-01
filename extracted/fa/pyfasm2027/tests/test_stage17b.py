"""Stage 17b tests: tuple ops, Optional narrowing/str, --compat inference, and domino.py."""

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
DOMINO_PATH = Path(r"C:\proekts\0037\domino.py")
DOMINO_SRC = Path(r"C:\proekts\0037\src")
STUBS_DIR = ROOT / "examples" / "stubs"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
) -> tuple[subprocess.CompletedProcess[str], str]:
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
    return proc, res.emit_result.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage17b_tuple_and_optional_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

class Box:
    val: Optional[int]

    def __init__(self, v: Optional[int]) -> None:
        self.val = v

def check_in_none(x: Optional[int]) -> bool:
    return x in (0, None)

def dict_empty_list(k: int) -> int:
    pats = {0: [], 1: [(1.5, 2.5)]}
    return len(pats[k])

def main() -> None:
    t = (2, 6)
    r = t[::-1]
    s = (1, 2, 3, 4)[1:3]
    print(r[0], r[1], s[0], s[1], sum(t), min(t), max(t))

    cands = [((False, 11, 6), 0, 1), ((True, 4, 2), 1, 0), ((True, 6, 3), 0, 2)]
    best = max(cands, key=lambda item: item[0])
    print(best[1], best[2])

    choices = [(5, 0, "left"), (8, 1, "a"), (8, 1, "z")]
    top = max(choices)
    print(top[0], top[1], top[2])

    print((1, 2) < (1, 3), (1, 2) <= (1, 2), (2, 0) > (1, 9), (1, 2) != (1, 3))
    print(check_in_none(None), check_in_none(0), check_in_none(5))

    b = Box(7)
    none_b = Box(None)
    print(f"{b.val}", f"{none_b.val}")
    if b.val is not None and True:
        print(b.val + 3)

    p1: Optional[tuple[int, int]] = (4, 9)
    p2: Optional[tuple[int, int]] = (1, 2)
    if p1 and p2:
        print(p1[0] + p2[1])
    print(dict_empty_list(0), dict_empty_list(1))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s17b_core", src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "6 2 2 3 8 2 6\n"
        "0 2\n"
        "8 1 z\n"
        "True True True True\n"
        "True True False\n"
        "7 None\n"
        "10\n"
        "6\n"
        "0 1\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage17b_compat_inference_and_rewrites_win64(tmp_path: Path) -> None:
    src = """
import pygame

BASE = (10, 20, 30)

def scale_pair(v, factor=2):
    return (v[0] * factor, v[1] * factor)

def place(anchor="topleft", pos=(100, 50)):
    r = pygame.Rect(0, 0, 20, 10)
    setattr(r, anchor, pos)
    return r

def format_nums(xs, color=BASE):
    return f"{color[0]}:" + "-".join(f"{x}" for x in xs)

class State:
    def __init__(self):
        self.a = self.b = None
        self.items = []
        self.setup(3)

    def setup(self, n=None):
        if n is not None:
            self.a = max(1, min(5, n))
            self.b = n * 2
        self.items.append((1, 2))
        self.done_msg = "ok"

def compute(flag):
    def inner_b(k):
        return k + 1
    def inner_a(m):
        return inner_b(m) * 2
    res = inner_a(4)
    if flag:
        bag = {"num": res, "unused": "hi"}
    else:
        bag = {"num": 99}
    return bag["num"]

def main():
    p = scale_pair((3, 4))
    r1 = place("center", (100, 50))
    r2 = place("bottomright", (100, 50))
    st = State()
    print(p[0], p[1], r1.x, r1.y, r2.x, r2.y)
    print(st.a, st.b, len(st.items), st.done_msg)
    print(format_nums([1, 2, 3]))
    print(compute(True), compute(False))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s17b_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "6 8 90 45 80 40\n3 6 1 ok\n10:1-2-3\n10 99\n"


def test_stage17b_strict_mode_preserved() -> None:
    with pytest.raises(CompileTypeError, match="type annotation"):
        compile_to_asm("def f(x):\n    return x\n", compat=False)
    with pytest.raises(UnsupportedFeatureError, match="Chained assignment"):
        compile_to_asm("def f() -> int:\n    a = b = 1\n    return a + b\n", compat=False)


@pytest.mark.skipif(not HAS_FASM, reason="FASM not available")
def test_stage17b_linux64_cross_assembly(tmp_path: Path) -> None:
    src = """
from typing import Optional

def main() -> None:
    t = (3, 7)
    r = t[::-1]
    opt: Optional[int] = 4
    print(r[0], r[1], sum(t), max([(1, "a"), (1, "z")]), opt in (0, None), f"{opt}")

if __name__ == "__main__":
    main()
"""
    _mod, emit = compile_to_asm(src, target="linux64", opt_level=2, sdk_path=SDK_DIR)
    elf_path = tmp_path / "s17b_linux64"
    driver = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    driver.assemble(emit.asm, elf_path, use_cache=False)
    assert elf_path.is_file()
    assert elf_path.read_bytes()[:4] == b"\x7fELF"


@pytest.mark.skipif(
    not (HAS_WIN64_FASM and DOMINO_PATH.is_file() and DOMINO_SRC.is_dir()),
    reason="Unmodified domino.py or Win64 FASM not available",
)
def test_stage17b_domino_builds_standalone_win64(tmp_path: Path) -> None:
    exe_path = tmp_path / "domino.exe"
    res = build_file(
        DOMINO_PATH,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        lib_paths=(DOMINO_SRC,),
        override_paths=(STUBS_DIR,),
        compat=True,
    )
    out = res.assemble_result.output_path
    assert out.is_file()
    assert out.read_bytes()[:2] == b"MZ"
    assert len(res.dependencies) >= 14
    assert out.stat().st_size < 512 * 1024
