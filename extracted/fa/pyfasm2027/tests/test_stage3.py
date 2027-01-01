"""Stage 3 E2E parity tests: f-strings, defaults/kwargs, slicing, comps, else, __str__, methods."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver

SDK_DIR = Path(__file__).resolve().parents[1] / "sdk"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _compare_win64(tmp_path: Path, name: str, src: str) -> None:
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
    nat = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    cpy = subprocess.run(
        [sys.executable, str(py_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    assert nat.stdout == cpy.stdout


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Requires Windows and sdk/bin/fasm.exe")
def test_e2e_fstrings_and_class_str(tmp_path: Path) -> None:
    src = """
class Vec:
    x: int
    y: int

    def __init__(self, x: int = 0, y: int = 0) -> None:
        self.x = x
        self.y = y

    def __str__(self) -> str:
        return f"Vec({self.x}, {self.y})"

def greet(name: str, excited: bool = False, prefix: str = "Hi") -> str:
    bang: str = "!" if excited else "."
    return f"{prefix}, {name}{bang}"

def main() -> None:
    v: Vec = Vec(y=4, x=3)
    print(v)
    print(f"vec={v}, n={2 + 3}, ok={True}, pi={2.5}, empty={''}, braces={{ok}}")
    print(greet("Ada"))
    print(greet("Bob", excited=True))
    print(greet(prefix="Hello", name="Linus", excited=True))

if __name__ == "__main__":
    main()
"""
    _compare_win64(tmp_path, "fstr_defaults", src)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Requires Windows and sdk/bin/fasm.exe")
def test_e2e_slicing_exact_python_semantics(tmp_path: Path) -> None:
    src = """
def main() -> None:
    s: str = "abcdefg"
    print(s[1:4], s[:3], s[3:], s[::2], s[::-1], s[5:1:-1], s[-3:], s[-10:2])
    print(s[:0:-1], s[:-1:-1], s[10:20])

    xs: list[int] = [10, 20, 30, 40, 50]
    print(xs[1:4], xs[:2], xs[2:], xs[::2], xs[::-1], xs[:0:-1], xs[:-1:-1])
    print(xs[-100:-200:-1], xs[10:20])

if __name__ == "__main__":
    main()
"""
    _compare_win64(tmp_path, "slicing", src)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Requires Windows and sdk/bin/fasm.exe")
def test_e2e_listcomps_and_loop_else(tmp_path: Path) -> None:
    src = """
def main() -> None:
    x: str = "outer"
    squares: list[int] = [x * x for x in range(6)]
    evens: list[int] = [n for n in squares if n % 2 == 0]
    pairs: list[int] = [a * 10 + b for a in range(3) for b in range(2)]
    print(x, squares, evens, pairs)

    # for ... else (no break vs break)
    found: bool = False
    for i in range(4):
        if i == 99:
            found = True
            break
    else:
        print("for-else-ran", found)

    for i in range(4):
        if i == 2:
            break
    else:
        print("should-not-print")

    # while ... else
    w: int = 0
    while w < 3:
        w += 1
    else:
        print("while-else-ran", w)

    w = 0
    while w < 5:
        if w == 2:
            break
        w += 1
    else:
        print("while-should-not-print")

if __name__ == "__main__":
    main()
"""
    _compare_win64(tmp_path, "comps_else", src)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Requires Windows and sdk/bin/fasm.exe")
def test_e2e_str_list_dict_stage3_methods(tmp_path: Path) -> None:
    src = """
def main() -> None:
    text: str = "red,green,blue,green"
    print(text.find("green"), text.find("purple"), text.find(""))
    print(text.replace("green", "gold"))
    print("ab".replace("", "-"))
    parts: list[str] = text.split(",")
    print(parts, " | ".join(parts))
    empty_parts: list[str] = []
    print(",".join(empty_parts))

    xs: list[int] = [1, 2, 3]
    cp: list[int] = xs.copy()
    xs.reverse()
    cp.extend(cp)
    print(xs, cp)
    xs.clear()
    print(xs, len(xs))

    d: dict[str, int] = {"one": 1, "two": 2, "three": 3}
    ks: list[str] = list(d.keys())
    vs: list[int] = list(d.values())
    print(len(ks), ks[0], ks[-1], vs[0], vs[-1], len(d))
    ks.append("ignored")
    print(len(ks), len(d))

if __name__ == "__main__":
    main()
"""
    # Native checks d.keys()/d.values() return independent list[K]/list[V] copies.
    py_path = tmp_path / "methods3.py"
    exe_path = tmp_path / "methods3.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    nat = subprocess.run(
        [str(res.assemble_result.output_path)], capture_output=True, text=True, check=True
    )
    assert nat.stdout == (
        "4 -1 0\n"
        "red,gold,blue,gold\n"
        "-a-b-\n"
        "['red', 'green', 'blue', 'green'] red | green | blue | green\n"
        "\n"
        "[3, 2, 1] [1, 2, 3, 1, 2, 3]\n"
        "[] 0\n"
        "3 one three 1 3 3\n"
        "4 3\n"
    )


def test_tree_shaking_excludes_stage3_helpers_for_fib() -> None:
    src = "def fib(n: int) -> int:\n    return n if n <= 1 else fib(n-1)+fib(n-2)\nprint(fib(8))\n"
    _, res = compile_to_asm(src, target="win64", opt_level=2, sdk_path=SDK_DIR)
    for unused in (
        "_rt_str_slice",
        "_rt_list_slice",
        "_rt_str_replace",
        "_rt_str_split",
        "_rt_str_join",
        "_rt_dict_keys",
        "_rt_dict_values",
    ):
        assert unused not in res.asm


@pytest.mark.skipif(not HAS_FASM, reason="Requires sdk/bin/fasm(.exe)")
def test_linux64_stage3_cross_assembles_elf64(tmp_path: Path) -> None:
    src = """
class Vec:
    x: int
    y: int
    def __init__(self, x: int = 0, y: int = 0) -> None:
        self.x = x
        self.y = y
    def __str__(self) -> str:
        return f"({self.x},{self.y})"

def main() -> None:
    v: Vec = Vec(y=9, x=4)
    print(v, "abcdef"[::-1], [n * n for n in range(5) if n % 2 == 1])
    parts: list[str] = "a,b,c".replace("b", "B").split(",")
    print("-".join(parts), "abc".find("b"))
    parts.reverse()
    c: list[str] = parts.copy()
    c.extend(c)
    c.clear()
    d: dict[str, int] = {"x": 1, "y": 2}
    print(d.keys(), d.values())
"""
    _, emit_res = compile_to_asm(
        src, filename="stage3.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage3_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
