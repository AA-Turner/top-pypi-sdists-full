"""End-to-end tests comparing native executables against CPython stdout."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.cli import main as cli_main
from pyfasmc.compiler import build_file

SDK_DIR = Path(__file__).resolve().parents[1] / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()

pytestmark = pytest.mark.skipif(
    not HAS_WIN64_FASM,
    reason="Win64 E2E tests require Windows host and sdk/bin/fasm.exe",
)


def _run_and_compare(tmp_path: Path, name: str, source: str, *, opt_level: int = 2) -> None:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(source, encoding="utf-8")

    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=opt_level,
        emit_asm=True,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    native = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=15,
    )
    cpython = subprocess.run(
        [sys.executable, str(py_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=15,
    )
    assert native.stdout == cpython.stdout, (
        f"[{name} opt={opt_level}]\nnative : {native.stdout!r}\ncpython: {cpython.stdout!r}"
    )


@pytest.mark.parametrize("opt_level", [0, 1, 2])
def test_e2e_arithmetic_and_floats(tmp_path: Path, opt_level: int) -> None:
    src = """
def main() -> None:
    a: int = 17
    b: int = 5
    print(a + b, a - b, a * b, a // b, a % b, 2 ** 10)
    print(-7 // 3, -7 % 3, 7 // -3, 7 % -3, -7 // -3, -7 % -3)
    print((a & b), (a | b), (a ^ b), (b << 2), (a >> 1), ~0)
    print(3.5 + 1.5, 7 / 2, 1.25 * 4.0, abs(-9), abs(-2.5))
    print(min(3, 9), max(3, 9), int(3.9), int("-42"), float(5), bool(0), bool(3))
    print(str(123), str(True), str(False), str(-2.5))
    x: int = -9223372036854775808
    print(x)

if __name__ == "__main__":
    main()
"""
    _run_and_compare(tmp_path, f"arith_{opt_level}", src, opt_level=opt_level)


def test_e2e_loops_and_control_flow(tmp_path: Path) -> None:
    src = """
def classify(n: int) -> str:
    if n < 0:
        return "neg"
    elif n == 0:
        return "zero"
    else:
        return "pos"

def main() -> None:
    print(classify(-5), classify(0), classify(8))
    total: int = 0
    for i in range(10):
        if i == 3:
            continue
        if i == 8:
            break
        total += i
        i = 999
    print(total)

    down: int = 0
    for j in range(10, 0, -2):
        down += j
    print(down)

    step: int = -3
    dyn: int = 0
    for k in range(10, 0, step):
        dyn += k
    print(dyn)

    n: int = 1
    acc: int = 0
    while n <= 5:
        acc += n * n
        n += 1
    print(acc)

    x: int = 5
    print(0 < x < 10, 0 < x < 3, x > 0 and x < 6, x < 0 or x == 5, not False)
    print("yes" if x == 5 else "no")

if __name__ == "__main__":
    main()
"""
    _run_and_compare(tmp_path, "loops", src)


def test_e2e_recursion_and_many_args(tmp_path: Path) -> None:
    src = """
def fib(n: int) -> int:
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)

def is_even(n: int) -> bool:
    if n == 0:
        return True
    return is_odd(n - 1)

def is_odd(n: int) -> bool:
    if n == 0:
        return False
    return is_even(n - 1)

def sum6(a: int, b: int, c: int, d: int, e: int, f: int) -> int:
    return a + b * 10 + c * 100 + d * 1000 + e * 10000 + f * 100000

def mix(a: int, x: float, b: int, y: float) -> float:
    return a + x + b + y

def main() -> None:
    print(fib(0), fib(1), fib(10), fib(15))
    print(is_even(10), is_odd(10), is_even(7), is_odd(7))
    print(sum6(1, 2, 3, 4, 5, 6))
    print(mix(1, 0.5, 2, 0.25))

if __name__ == "__main__":
    main()
"""
    _run_and_compare(tmp_path, "recursion", src)


def test_e2e_strings(tmp_path: Path) -> None:
    src = """
def main() -> None:
    s: str = "  PyFasm 2027!  "
    t: str = s.strip()
    print(t)
    print(t.lower())
    print(t.upper())
    print(len(t), t[0], t[-1])
    print(t.startswith("Py"), t.startswith("Go"), t.endswith("2027!"), t.endswith("x"))
    print("Fasm" in t, "Rust" not in t)
    print("ab" * 4, "hi" + " " + "there")
    print("abc" == "abc", "abc" != "abd", "abc" < "abd", "abd" > "abc", "abc" <= "abc")

if __name__ == "__main__":
    main()
"""
    _run_and_compare(tmp_path, "strings", src)


def test_e2e_lists(tmp_path: Path) -> None:
    src = """
def main() -> None:
    xs: list[int] = []
    for i in range(25):
        xs.append(i * 2)
    print(len(xs), xs[0], xs[-1])
    xs[1] = 999
    print(xs[1], xs.pop(), xs.pop(0), len(xs))
    print(999 in xs, 12345 in xs)
    alias: list[int] = xs
    alias.append(777)
    print(xs[-1], len(xs))

    nested: list[list[int]] = [[1, 2], [3, 4]]
    print(nested)
    s: int = 0
    for v in nested[1]:
        s += v
    print(s)

if __name__ == "__main__":
    main()
"""
    _run_and_compare(tmp_path, "lists", src)


def test_e2e_dicts_sdk_growth_and_order(tmp_path: Path) -> None:
    src = """
def main() -> None:
    d: dict[str, int] = {}
    for i in range(40):
        d["k" + str(i)] = i
    print(len(d), d["k0"], d["k39"])
    d["k0"] = 1234
    d["zero"] = 0
    print(d["k0"], d["zero"], "zero" in d, "missing" in d)
    print(d.get("k5", -1), d.get("missing", -1))

    order: dict[str, int] = {"first": 1, "second": 2, "third": 3}
    order["second"] = 20
    print(order)
    for k in order:
        print(k, order[k], sep="=")

    imap: dict[int, str] = {0: "zero", -1: "neg", 42: "answer"}
    print(imap[0], imap[-1], imap[42], -1 in imap, 99 in imap, len(imap))

    nested: dict[str, list[int]] = {"nums": [10, 20, 30]}
    print(nested)

if __name__ == "__main__":
    main()
"""
    _run_and_compare(tmp_path, "dicts", src)


@pytest.mark.parametrize(
    ("name", "src", "expected_code"),
    [
        ("div0", "a: int = 5\nb: int = 0\nprint(a // b)\n", 3),
        ("idx_oob", "xs: list[int] = [1, 2]\nprint(xs[5])\n", 4),
        ("key_err", "d: dict[str, int] = {'a': 1}\nprint(d['nope'])\n", 5),
        ("pop_empty", "xs: list[int] = []\nprint(xs.pop())\n", 6),
        ("ovf", "a: int = -9223372036854775808\nb: int = -1\nprint(a // b)\n", 2),
    ],
)
def test_e2e_runtime_error_exit_codes(
    tmp_path: Path, name: str, src: str, expected_code: int
) -> None:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path, exe_path, sdk_path=SDK_DIR, cache_dir=tmp_path / "cache", use_cache=False
    )
    proc = subprocess.run([str(res.assemble_result.output_path)], capture_output=True, text=True)
    assert proc.returncode == expected_code


def test_e2e_cli_build_with_emit_asm(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    py_path = tmp_path / "cli_prog.py"
    exe_path = tmp_path / "cli_prog.exe"
    py_path.write_text("print('ok from cli')\n", encoding="utf-8")
    cli_main(
        [
            "build",
            str(py_path),
            "-o",
            str(exe_path),
            "--emit-asm",
            "--target",
            "win64",
            "--opt",
            "2",
            "--sdk",
            str(SDK_DIR),
            "--no-cache",
        ]
    )
    captured = capsys.readouterr()
    assert "Built" in captured.out
    assert exe_path.with_suffix(".asm").is_file()
    assert exe_path.with_suffix(".pyfasm.map.json").is_file()
    run = subprocess.run([str(exe_path)], capture_output=True, text=True, check=True)
    assert run.stdout == "ok from cli\n"
