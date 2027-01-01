"""Stage 288 tests: first-class native slice assignment for `list[T]` and `array.Array`
in strict (`compat=False`) and `--compat` modes across Win64 PE64 and Linux64 ELF64.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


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
def test_stage288_slice_assign_strict_win64(tmp_path: Path) -> None:
    src = """
import array


class Holder:
    buf: list[int]

    def __init__(self, init: list[int]) -> None:
        self.buf = init


def main() -> int:
    # 1. Contiguous: replace, shrink, grow, insert, delete, full replace, neg bounds, dynamic step=1
    xs: list[int] = [0, 1, 2, 3, 4]
    alias: list[int] = xs
    xs[1:4] = [9]
    print("SHRINK", alias)
    xs[1:2] = [10, 11, 12]
    print("GROW", alias)
    xs[2:2] = [99]
    print("INS_EQ", alias)
    xs[4:1] = [88]
    print("INS_INV", alias)
    xs[10:20] = [77]
    print("INS_HI", alias)
    xs[-10:-20] = [66]
    print("INS_LO", alias)
    xs[1:3] = []
    print("DEL", alias)
    xs[:] = [1, 2, 3, 4, 5]
    print("FULL", alias)
    xs[-3:-1] = [50]
    print("NEG", alias)
    st1: int = 1
    xs[1:3:st1] = [7, 8, 9]
    print("DYN_ST1", alias)

    # 2. Aliasing & self-overlap (including MTF shift pattern from main38.py)
    mtf: list[int] = [10, 20, 30, 40, 50]
    mtf_alias: list[int] = mtf
    idx: int = 3
    b: int = mtf[idx]
    mtf[1:idx + 1] = mtf[0:idx]
    mtf[0] = b
    print("MTF", mtf_alias)

    mtf[:] = mtf
    print("SELF_FULL", mtf_alias)
    ov: list[int] = [1, 2, 3]
    ov[1:2] = ov
    print("SELF_GROW", ov)
    rv: list[int] = [1, 2, 3, 4]
    rv_alias: list[int] = rv
    rv[::-1] = rv
    print("SELF_REV", rv_alias)

    # 3. Extended/stepped slice assignment
    ex: list[int] = [0, 1, 2, 3, 4, 5]
    ex[::2] = [10, 20, 30]
    ex[1::2] = [11, 21, 31]
    print("STEP_POS", ex)
    ex2: list[int] = [0, 1, 2, 3, 4, 5]
    ex2[5:1:-2] = [80, 90]
    print("STEP_NEG", ex2)
    ex2[4:1:2] = []
    print("STEP_EMP", ex2)
    dn: int = -2
    ex3: list[int] = [0, 1, 2, 3, 4, 5]
    ex3[5:1:dn] = [70, 60]
    print("DYN_NEG", ex3)

    # Runtime ValueError checks
    e_len: int = 0
    try:
        ex3[::2] = [1, 2]
    except ValueError:
        e_len = 1
    e_zero: int = 0
    zstep: int = 0
    try:
        ex3[::zstep] = [1]
    except ValueError:
        e_zero = 1
    print("ERRS", e_len, e_zero)

    # 4. RHS types & target forms: bytes, tuple, attribute, nested list, array.Array
    bb: list[int] = [0, 0, 0, 0, 0, 0]
    bb[2:5] = b"ABC"
    print("BYTES_RHS", bb)
    tp: list[int] = [1, 2, 3, 4]
    tp[1:3] = (10, 20)
    print("TUPLE_RHS", tp)
    h: Holder = Holder([1, 2, 3, 4])
    h.buf[1:3] = [7, 8]
    print("ATTR", h.buf)
    mat: list[list[int]] = [[1, 2, 3, 4], [5, 6]]
    mat[0][1:3] = [9]
    print("NESTED", mat[0], mat[1])

    mono: array.Array = array.Array("h")
    mono.append(10)
    mono.append(20)
    mono.append(30)
    inter: array.Array = array.Array("h")
    zi: int = 0
    while zi < 6:
        inter.append(0)
        zi += 1
    inter[0::2] = mono
    inter[1::2] = [100, 200, 300]
    print("ARR", inter[0], inter[1], inter[2], inter[3], inter[4], inter[5])
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s288_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "SHRINK [0, 9, 4]",
        "GROW [0, 10, 11, 12, 4]",
        "INS_EQ [0, 10, 99, 11, 12, 4]",
        "INS_INV [0, 10, 99, 11, 88, 12, 4]",
        "INS_HI [0, 10, 99, 11, 88, 12, 4, 77]",
        "INS_LO [66, 0, 10, 99, 11, 88, 12, 4, 77]",
        "DEL [66, 99, 11, 88, 12, 4, 77]",
        "FULL [1, 2, 3, 4, 5]",
        "NEG [1, 2, 50, 5]",
        "DYN_ST1 [1, 7, 8, 9, 5]",
        "MTF [40, 10, 20, 30, 50]",
        "SELF_FULL [40, 10, 20, 30, 50]",
        "SELF_GROW [1, 1, 2, 3, 3]",
        "SELF_REV [4, 3, 2, 1]",
        "STEP_POS [10, 11, 20, 21, 30, 31]",
        "STEP_NEG [0, 1, 2, 90, 4, 80]",
        "STEP_EMP [0, 1, 2, 90, 4, 80]",
        "DYN_NEG [0, 1, 2, 60, 4, 70]",
        "ERRS 1 1",
        "BYTES_RHS [0, 0, 65, 66, 67, 0]",
        "TUPLE_RHS [1, 10, 20, 4]",
        "ATTR [1, 7, 8, 4]",
        "NESTED [1, 9, 4] [5, 6]",
        "ARR 10 100 20 200 30 300",
    ]


def test_stage288_compile_time_errors() -> None:
    with pytest.raises(UnsupportedFeatureError, match="Augmented slice assignment"):
        compile_to_asm(
            "def f(xs: list[int]) -> None:\n    xs[0:1] += [1]\n",
            filename="e1.py",
            sdk_path=SDK_DIR,
        )
    with pytest.raises(CompileTypeError, match="slice step cannot be zero"):
        compile_to_asm(
            "def f(xs: list[int]) -> None:\n    xs[::0] = [1]\n",
            filename="e2.py",
            sdk_path=SDK_DIR,
        )
    with pytest.raises(CompileTypeError, match="does not support slice assignment"):
        compile_to_asm(
            'def f(s: str) -> None:\n    s[0:1] = "x"\n',
            filename="e3.py",
            sdk_path=SDK_DIR,
        )
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            'def f(xs: list[int]) -> None:\n    xs[0:1] = ["bad"]\n',
            filename="e4.py",
            sdk_path=SDK_DIR,
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage288_compat_and_linux64_elf(tmp_path: Path) -> None:
    compat_src = """
def main() -> int:
    xs = [0, 1, 2, 3]
    xs[1:3] = xs[0:2]
    print("C1", xs)
    xs[::-1] = xs
    print("C2", xs)
    return 0

main()
"""
    exe = _build_win64(tmp_path, "s288_compat", compat_src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "C1 [0, 0, 1, 3]",
        "C2 [3, 1, 0, 0]",
    ]

    if HAS_LINUX64_FASM:
        lin_src = """
def main() -> int:
    xs: list[int] = [1, 2, 3, 4]
    xs[1:3] = [9, 10, 11]
    xs[::-1] = xs
    print(len(xs), xs[0])
    return 0

main()
"""
        ls = tmp_path / "s288_linux.py"
        ls.write_text(lin_src, encoding="utf-8")
        lo = tmp_path / "s288_linux"
        build_file(
            ls,
            lo,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=False,
        )
        data = lo.read_bytes()
        assert data[:4] == b"\x7fELF"
        assert data[4] == 2
        assert len(data) > 1024
