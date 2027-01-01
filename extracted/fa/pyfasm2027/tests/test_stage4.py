"""Stage 4 E2E parity tests: tuples, sets, lambda-lifted closures, try/except/finally/raise."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

SDK_DIR = Path(__file__).resolve().parents[1] / "sdk"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str) -> subprocess.CompletedProcess[str]:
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
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _compare_win64(tmp_path: Path, name: str, src: str) -> None:
    nat = _build_win64(tmp_path, name, src)
    assert nat.returncode == 0, f"native failed ({nat.returncode}): {nat.stderr}"
    py_path = tmp_path / f"{name}.py"
    cpy = subprocess.run(
        [sys.executable, str(py_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    assert nat.stdout == cpy.stdout


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_tuples_and_unpacking(tmp_path: Path) -> None:
    good = """
def minmax(a: int, b: int) -> tuple[int, int]:
    if a <= b:
        return a, b
    return b, a

def main() -> None:
    pair: tuple[int, str] = (42, "ok")
    single: tuple[int] = (7,)
    nested: tuple[str, tuple[int, bool]] = ("hi", (1, True))
    print(pair, len(pair), pair[0], pair[-1])
    print(single, len(single), single[0])
    print(nested, nested[1][0], nested[1][-1])
    lo, hi = minmax(9, 3)
    print(lo, hi)
    lo, hi = hi, lo
    print(lo, hi)
    print(bool(pair), bool(single))
    pairs: list[tuple[str, int]] = [("a", 1), ("b", 2), ("c", 3)]
    total: int = 0
    for k, v in pairs:
        print(k, v)
        total += v
    print(total)

if __name__ == "__main__":
    main()
"""
    _compare_win64(tmp_path, "tuples", good)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_sets(tmp_path: Path) -> None:
    src = """
def main() -> None:
    empty: set[int] = set()
    print(empty, len(empty), bool(empty))
    nums: set[int] = {10, 20, 10, 30}
    print(nums, len(nums), bool(nums))
    nums.add(20)
    nums.add(40)
    print(20 in nums, 99 in nums, 99 not in nums, len(nums))
    nums.discard(999)
    nums.remove(20)
    print(nums, len(nums))
    s: int = 0
    for x in nums:
        s += x
    print(s)
    comp: list[int] = [x * 2 for x in nums if x >= 30]
    print(comp)
    words: set[str] = {"fasm", "python", "fasm"}
    words.add("win64")
    words.discard("missing")
    print(words, "python" in words, "rust" in words, len(words))

if __name__ == "__main__":
    main()
"""
    # pyfasmc preserves insertion order in sets; verify exact deterministic output directly.
    proc = _build_win64(tmp_path, "sets", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "set() 0 False\n"
        "{10, 20, 30} 3 True\n"
        "True False True 4\n"
        "{10, 30, 40} 3\n"
        "80\n"
        "[60, 80]\n"
        "{'fasm', 'python', 'win64'} True False 3\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_set_remove_missing_exits_5(tmp_path: Path) -> None:
    src = """
def main() -> None:
    s: set[int] = {1, 2}
    s.remove(99)
"""
    proc = _build_win64(tmp_path, "set_rm_err", src)
    assert proc.returncode == 5
    assert "KeyError" in proc.stderr


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_nested_functions_and_closures(tmp_path: Path) -> None:
    src = """
def compute(base: int, tag: str) -> str:
    scale: int = 3
    def mul(x: int, extra: int = 1) -> int:
        return (x * scale) + base + extra
    def fact(n: int) -> int:
        if n <= 1:
            return base
        return n * fact(n - 1)
    def format_pair(v: int) -> str:
        return f"{tag}:{mul(v)}:{fact(4)}"
    def wrap(x: int) -> int:
        def inner(y: int) -> int:
            return x + y + scale + base
        return inner(10)
    nums: list[int] = [1, 2, 3]
    def sum_with_base(xs: list[int]) -> int:
        acc: int = 0
        for item in xs:
            acc += item + base
        return acc
    return f"{format_pair(5, )}|{mul(2, extra=4)}|{wrap(7)}|{sum_with_base(nums)}"

def main() -> None:
    print(compute(2, "ok"))

if __name__ == "__main__":
    main()
"""
    _compare_win64(tmp_path, "closures", src)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_try_except_else_finally_and_raise(tmp_path: Path) -> None:
    src = """
def boom(kind: int) -> int:
    if kind == 1:
        return 10 // 0
    if kind == 2:
        xs: list[int] = [1]
        return xs[5]
    if kind == 3:
        empty: list[int] = []
        return empty.pop()
    if kind == 4:
        d: dict[str, int] = {"a": 1}
        return d["missing"]
    if kind == 5:
        return int("nope")
    if kind == 6:
        raise ValueError("bad input")
    if kind == 7:
        s: set[int] = {1}
        s.remove(9)
    return 99

def recurse_raise(n: int) -> int:
    if n == 0:
        raise KeyError("deep")
    return recurse_raise(n - 1)

def with_finally_return(x: int) -> int:
    res: int = x
    try:
        res += 1
        return res
    finally:
        res = 999
        print("fin_ret")

def main() -> None:
    for k in range(1, 9):
        try:
            v: int = boom(k)
        except ZeroDivisionError:
            print("zdiv")
        except IndexError:
            print("idx")
        except KeyError:
            print("key")
        except ValueError:
            print("val")
        else:
            print("ok", v)
        finally:
            print("fin", k)

    try:
        _r: int = recurse_raise(5)
    except (ValueError, KeyError):
        print("caught_deep")

    try:
        try:
            raise ValueError("inner")
        except IndexError:
            print("wrong")
        finally:
            print("inner_fin")
    except ValueError:
        print("outer_val")

    try:
        _x: int = (-9223372036854775807 - 1) // -1
    except OverflowError:
        print("ovf")

    try:
        try:
            raise ValueError("re")
        except ValueError:
            print("seen")
            raise
    except ValueError:
        print("reraised")

    print(with_finally_return(10))

if __name__ == "__main__":
    main()
"""
    # INT64_MIN // -1 raises OverflowError in int64 native code (unlike CPython).
    nat = _build_win64(tmp_path, "exceptions", src)
    assert nat.returncode == 0, f"native failed ({nat.returncode}): {nat.stderr}"
    assert nat.stdout == (
        "zdiv\nfin 1\nidx\nfin 2\nidx\nfin 3\nkey\nfin 4\nval\nfin 5\nval\nfin 6\n"
        "key\nfin 7\nok 99\nfin 8\ncaught_deep\ninner_fin\nouter_val\novf\n"
        "seen\nreraised\nfin_ret\n11\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_uncaught_raise_exits_with_code_and_stderr(tmp_path: Path) -> None:
    src = """
def main() -> None:
    raise ValueError("boom message")
"""
    proc = _build_win64(tmp_path, "uncaught", src)
    assert proc.returncode == 7
    assert proc.stderr == "ValueError: boom message\n"


def test_stage4_rejects_invalid_uses() -> None:
    with pytest.raises(UnsupportedFeatureError, match="cannot escape"):
        compile_to_asm(
            "def f() -> int:\n    def g() -> int:\n        return 1\n    x = g\n    return 0\n"
        )
    with pytest.raises(CompileTypeError, match="integer literal constant"):
        compile_to_asm("def f(t: tuple[int, str], i: int) -> int:\n    return t[i]\n")
    with pytest.raises(CompileTypeError, match="Cannot infer element type of set"):
        compile_to_asm("def f() -> None:\n    s = set()\n")
    with pytest.raises(CompileTypeError, match="No active exception"):
        compile_to_asm("def f() -> None:\n    raise\n")


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage4_cross_assembles_elf64(tmp_path: Path) -> None:
    src = """
def outer(k: int) -> tuple[int, str]:
    def helper(x: int) -> int:
        return x + k
    s: set[int] = {1, 2}
    s.add(helper(3))
    s.discard(99)
    try:
        s.remove(77)
    except KeyError:
        pass
    finally:
        print(s)
    return helper(10), "ok"

def main() -> None:
    a, b = outer(5)
    print(a, b)
"""
    _, emit_res = compile_to_asm(
        src, filename="stage4.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage4_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
