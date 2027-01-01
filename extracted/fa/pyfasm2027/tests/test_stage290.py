"""Stage 290 tests: extended `--compat` finite generator lowering (nested `def`
generators with `nonlocal`, untyped generators inferred by `compat_infer`,
`yield from`, standalone `iter(seq)`, and stateful `next(it[, default])`)
across Win64 PE64 and Linux64 ELF64.
"""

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
def test_stage290_compat_nested_yield_from_and_next_win64(tmp_path: Path) -> None:
    src = """
def extract_demo() -> None:
    blocks = [b"AB", b"CD", b"EF"]
    pos = 0

    def iter_blocks():
        nonlocal pos
        for i in range(len(blocks)):
            pos += len(blocks[i])
            yield i, blocks[i]

    it = iter_blocks()
    buf: list[int] = []

    def read_exact(nbytes: int) -> bytes:
        while len(buf) < nbytes:
            _, blk = next(it)
            for bv in blk:
                buf.append(bv)
        out = bytes(buf[:nbytes])
        del buf[:nbytes]
        return out

    p1 = read_exact(3)
    p2 = read_exact(3)
    print("SOLID", p1.decode("utf-8"), p2.decode("utf-8"), pos)

    # yield from chaining + early bare return
    def sub_gen(a):
        yield a
        yield a + 1

    def outer_gen(stop_early: bool):
        yield from [10, 20]
        if stop_early:
            return
        yield from sub_gen(30)

    print("YF_FULL", outer_gen(False))
    print("YF_EARLY", outer_gen(True))

    # Stateful next(it), next(it, default), None default, StopIteration, remainder loop
    def nums():
        yield 1
        yield 2
        yield 3

    nit = nums()
    a = next(nit)
    rest = []
    for x in nit:
        rest.append(x)
    print("REM", a, rest)
    b = next(nit)
    c = next(nit)
    print("DRAIN", b, c)
    print("DEF_VAL", next(nit, 99))
    d_none = next(nit, None)
    print("DEF_NONE", 1 if d_none is None else 0)
    caught = 0
    try:
        _ = next(nit)
    except ValueError:
        caught = 1
    print("STOP", caught)

    # Standalone iter(xs) does NOT mutate original xs
    orig = [100, 200, 300]
    it_copy = iter(orig)
    f1 = next(it_copy)
    f2 = next(it_copy)
    print("ITER_COPY", f1, f2, len(orig), orig[0])

    # Nested generator inside an outer generator (unique _gen_out names)
    def nested_outer():
        def inner(k):
            yield k * 10
            yield k * 10 + 1

        yield from inner(1)
        yield from inner(2)

    print("NESTED", nested_outer())


def main() -> None:
    extract_demo()


main()
"""
    exe = _build_win64(tmp_path, "s290_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "SOLID ABC DEF 6",
        "YF_FULL [10, 20, 30, 31]",
        "YF_EARLY [10, 20]",
        "REM 1 [2, 3]",
        "DRAIN 2 3",
        "DEF_VAL 99",
        "DEF_NONE 1",
        "STOP 1",
        "ITER_COPY 100 200 3 100",
        "NESTED [10, 11, 20, 21]",
    ]


def test_stage290_rejections() -> None:
    with pytest.raises(PyFasmcError):
        compile_to_asm(
            "from typing import Iterator\ndef g() -> Iterator[int]:\n    yield from [1, 2]\n",
            filename="strict_yf.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )
    with pytest.raises(PyFasmcError):
        compile_to_asm(
            "def f(xs: list[int]) -> int:\n    return next(xs)\n",
            filename="strict_next.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )
    with pytest.raises(PyFasmcError):
        compile_to_asm(
            "def inf():\n    while True:\n        yield 1\n",
            filename="inf_gen.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=True,
        )
    with pytest.raises(PyFasmcError):
        compile_to_asm(
            "def coro():\n    x = yield 1\n    return x\n",
            filename="coro.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=True,
        )


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="Linux64 FASM not available")
def test_stage290_linux64_elf(tmp_path: Path) -> None:
    src = """
def main() -> None:
    def sub():
        yield 1
        yield 2

    def outer():
        yield from sub()
        yield 3

    it = outer()
    print(next(it), next(it), next(it))

main()
"""
    ls = tmp_path / "s290_linux.py"
    ls.write_text(src, encoding="utf-8")
    lo = tmp_path / "s290_linux"
    build_file(
        ls,
        lo,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    data = lo.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
    assert len(data) > 1024
