"""Stage 5 E2E tests: dict/set comps, builtins, dict methods, except as e, and file I/O."""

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
def test_e2e_dict_and_set_comprehensions(tmp_path: Path) -> None:
    src = """
def main() -> None:
    sq: dict[int, int] = {x: x * x for x in range(1, 6) if x != 3}
    print(sq, len(sq))
    words: list[str] = ["fasm", "py", "win64", "py"]
    lengths: dict[str, int] = {w: len(w) for w in words}
    print(lengths)
    pairs: dict[str, int] = {
        f"{a}{b}": a + b for a in range(2) for b in range(2) if a <= b
    }
    print(pairs, len(pairs))
    evens: set[int] = {x for x in range(8) if x % 2 == 0}
    print(evens, len(evens), 4 in evens, 5 in evens)
    uniq: set[str] = {w.upper() for w in words}
    print(uniq, len(uniq))

if __name__ == "__main__":
    main()
"""
    proc = _build_win64(tmp_path, "comps5", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "{1: 1, 2: 4, 4: 16, 5: 25} 4\n"
        "{'fasm': 4, 'py': 2, 'win64': 5}\n"
        "{'00': 0, '01': 1, '11': 2} 3\n"
        "{0, 2, 4, 6} 4 True False\n"
        "{'FASM', 'PY', 'WIN64'} 3\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_dict_pop_clear_items(tmp_path: Path) -> None:
    src = """
def main() -> None:
    d: dict[str, int] = {"a": 1, "b": 2, "c": 3}
    print(d.items())
    for k, v in d.items():
        print(k, v)
    x: int = d.pop("b")
    y: int = d.pop("missing", 99)
    print(x, y, d, len(d))
    try:
        _z: int = d.pop("missing")
    except KeyError:
        print("pop_key_err")
    alias: dict[str, int] = d
    d.clear()
    print(alias, len(alias), "a" in alias)

if __name__ == "__main__":
    main()
"""
    proc = _build_win64(tmp_path, "dict_methods5", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "dict_items([('a', 1), ('b', 2), ('c', 3)])\n"
        "a 1\n"
        "b 2\n"
        "c 3\n"
        "2 99 {'a': 1, 'c': 3} 2\n"
        "pop_key_err\n"
        "{} 0 False\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_builtins_stage5(tmp_path: Path) -> None:
    src = """
def main() -> None:
    words: list[str] = ["pear", "apple", "fig"]
    for i, w in enumerate(words, start=1):
        print(i, w)
    nums: list[int] = [5, 1, 4, 2, 3]
    for a, b in zip(words, nums):
        print(a, b)
    print(enumerate("ab"))
    print(sum(nums), sum(nums, 10))
    floats: list[float] = [1.5, 2.5, 0.5]
    print(sum(floats), sum((1, 2, 3)))
    print(any([0, 0, 5]), any([0, 0]), all([1, 2, 3]), all([1, 0, 3]))
    print(any(["", "ok"]), all(["a", ""]))
    empty_nums: list[int] = []
    print(any(empty_nums), all(empty_nums))
    print(sorted(nums), sorted(nums, reverse=True), nums)
    print(sorted(floats), sorted(floats, reverse=True))
    print(sorted(words), sorted(words, reverse=True))
    s: set[int] = {30, 10, 20}
    print(sorted(s), sum(s))
    d: dict[str, int] = {"z": 1, "a": 2, "m": 3}
    print(sorted(d))

if __name__ == "__main__":
    main()
"""
    proc = _build_win64(tmp_path, "builtins5", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "1 pear\n"
        "2 apple\n"
        "3 fig\n"
        "pear 5\n"
        "apple 1\n"
        "fig 4\n"
        "[(0, 'a'), (1, 'b')]\n"
        "15 25\n"
        "4.5 6\n"
        "True False True False\n"
        "True False\n"
        "False True\n"
        "[1, 2, 3, 4, 5] [5, 4, 3, 2, 1] [5, 1, 4, 2, 3]\n"
        "[0.5, 1.5, 2.5] [2.5, 1.5, 0.5]\n"
        "['apple', 'fig', 'pear'] ['pear', 'fig', 'apple']\n"
        "[10, 20, 30] 60\n"
        "['a', 'm', 'z']\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_except_as_binding(tmp_path: Path) -> None:
    src = """
def main() -> None:
    try:
        raise ValueError("bad input")
    except ValueError as e:
        print(e, "input" in str(e))
    try:
        x: int = 10 // 0
    except ZeroDivisionError as err:
        print(err)
    try:
        raise OSError("disk full")
    except FileNotFoundError:
        print("wrong")
    except OSError as e2:
        print(e2)
    try:
        raise FileNotFoundError("no such file")
    except OSError as e3:
        print("os_caught", e3)

if __name__ == "__main__":
    main()
"""
    proc = _build_win64(tmp_path, "except_as5", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "bad input True\n"
        "division or modulo by zero\n"
        "disk full\n"
        "os_caught no such file\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_file_io_and_context_manager(tmp_path: Path) -> None:
    target = (tmp_path / "sample.txt").as_posix()
    missing = (tmp_path / "does_not_exist.txt").as_posix()
    src = f"""
def write_and_close(path: str) -> int:
    with open(path, "w") as f:
        n: int = f.write("alpha\\nbeta\\n")
        return n

def main() -> None:
    n: int = write_and_close("{target}")
    print("wrote", n)
    with open("{target}", "a") as fa:
        fa.write("gamma")
    with open("{target}", "r") as fr:
        content: str = fr.read()
        print(content)
    with open("{target}", "r") as fl:
        lines: list[str] = fl.readlines()
        print(len(lines), lines)
    try:
        with open("{missing}", "r") as fm:
            print(fm.read())
    except FileNotFoundError as e:
        print("missing_caught", len(str(e)) > 0)
    f2 = open("{target}", "r")
    f2.close()
    f2.close()
    try:
        print(f2.read())
    except ValueError:
        print("closed_err")

if __name__ == "__main__":
    main()
"""
    proc = _build_win64(tmp_path, "file_io5", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "wrote 11\n"
        "alpha\nbeta\ngamma\n"
        "3 ['alpha\n', 'beta\n', 'gamma']\n"
        "missing_caught True\n"
        "closed_err\n"
    )
    assert (tmp_path / "sample.txt").read_bytes() == b"alpha\nbeta\ngamma"


def test_stage5_validation_and_tree_shaking() -> None:
    with pytest.raises(UnsupportedFeatureError, match="Unsupported file mode"):
        compile_to_asm('def f() -> None:\n    g = open("a.txt", "r+")\n')
    with pytest.raises(CompileTypeError, match="numeric elements"):
        compile_to_asm('def f() -> int:\n    return sum(["a", "b"])\n')
    _, fib_res = compile_to_asm(
        "def fib(n: int) -> int:\n    return n if n <= 1 else fib(n - 1) + fib(n - 2)\n"
        "print(fib(10))\n",
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
    )
    assert "CreateFileA" not in fib_res.asm
    assert "_rt_list_sort" not in fib_res.asm


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage5_cross_assembles_elf64(tmp_path: Path) -> None:
    src = """
def main() -> None:
    sq: dict[int, int] = {x: x * x for x in range(4)}
    ev: set[int] = {x for x in range(6) if x % 2 == 0}
    print(sq.items(), sorted(ev, reverse=True), sum(ev), any([0, 1]), all([1, 2]))
    for i, x in enumerate(sorted(ev)):
        print(i, x)
    print(zip([1, 2], ["a", "b"]))
    try:
        with open("/tmp/test.txt", "w") as f:
            f.write("hi\\n")
        with open("/tmp/test.txt", "r") as fr:
            print(fr.readlines())
    except OSError as e:
        print(e)
    d: dict[str, int] = {"a": 1}
    print(d.pop("a"), d.pop("b", 42))
    d.clear()
"""
    _, emit_res = compile_to_asm(
        src, filename="stage5.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage5_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
