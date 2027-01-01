"""Stage 2 tests: SDK dict fix, tree-shaking, classes, SDK FFI, and linux64 parity."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError
from pyfasmc.frontend import parse_and_validate

SDK_DIR = Path(__file__).resolve().parents[1] / "sdk"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def test_tree_shaking_keeps_fib_asm_minimal() -> None:
    src = """
def fib(n: int) -> int:
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)

def main() -> None:
    print(fib(10))
"""
    _, win_res = compile_to_asm(
        src, filename="fib.py", target="win64", opt_level=2, sdk_path=SDK_DIR
    )
    for unused in (
        "_rt_float_to_str",
        "_rt_list_new",
        "_rt_dict_new",
        "_rt_str_lower",
        "json_fast.inc",
        "net_https.inc",
        "ui_fluent.inc",
        "WININET.DLL",
        "DWMAPI.DLL",
        "USER32.DLL",
    ):
        assert unused not in win_res.asm, f"Unused symbol leaked into fib.asm: {unused}"
    assert len(win_res.asm.splitlines()) <= 290

    _, lin_res = compile_to_asm(
        src, filename="fib.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    for unused in ("_rt_float_to_str", "_rt_list_new", "_rt_dict_new", "_rt_str_lower"):
        assert unused not in lin_res.asm, f"Unused symbol leaked into linux fib.asm: {unused}"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Requires Windows and sdk/bin/fasm.exe")
def test_e2e_fixed_sdk_dict_large_growth(tmp_path: Path) -> None:
    # Exercises FasmDictCreate with capacities 16 -> 32 -> 64 -> 128 -> 256 -> 512 -> 1024.
    src = """
def main() -> None:
    d: dict[str, int] = {}
    for i in range(300):
        d["item_" + str(i)] = i * 3
    print(len(d), d["item_0"], d["item_127"], d["item_255"], d["item_299"])
    d["item_127"] = -99
    print(d["item_127"], "item_200" in d, "item_999" in d)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "big_dict.py"
    exe_path = tmp_path / "big_dict.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(py_path, exe_path, sdk_path=SDK_DIR, cache_dir=tmp_path / "c", use_cache=False)
    nat = subprocess.run(
        [str(res.assemble_result.output_path)], capture_output=True, text=True, check=True
    )
    cpy = subprocess.run([sys.executable, str(py_path)], capture_output=True, text=True, check=True)
    assert nat.stdout == cpy.stdout


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Requires Windows and sdk/bin/fasm.exe")
def test_e2e_stage1_edge_cases(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print(abs(-0.0), abs(-2.5), int("  42  "), int(" -7\\t"))
    print(1e15)
    print(1e16)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "edges.py"
    exe_path = tmp_path / "edges.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(py_path, exe_path, sdk_path=SDK_DIR, cache_dir=tmp_path / "c", use_cache=False)
    nat = subprocess.run(
        [str(res.assemble_result.output_path)], capture_output=True, text=True, check=True
    )
    cpy = subprocess.run([sys.executable, str(py_path)], capture_output=True, text=True, check=True)
    assert nat.stdout == cpy.stdout


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Requires Windows and sdk/bin/fasm.exe")
def test_e2e_classes_without_inheritance(tmp_path: Path) -> None:
    src = """
class Point:
    \"\"\"2D integer point.\"\"\"
    x: int
    y: int

    def __init__(self, x: int, y: int) -> None:
        self.x = x
        self.y = y

    def shift(self, dx: int, dy: int) -> None:
        self.x += dx
        self.y += dy

    def manhattan(self) -> int:
        return abs(self.x) + abs(self.y)

    def scaled_manhattan(self, k: int) -> int:
        return self.manhattan() * k

def make_point(x: int, y: int) -> Point:
    return Point(x, y)

def main() -> None:
    p: Point = Point(3, -4)
    print(p.x, p.y, p.manhattan())
    p.shift(2, 10)
    print(p.x, p.y, p.scaled_manhattan(3))
    pts: list[Point] = [p, make_point(-1, 2)]
    print(pts[0].x, pts[1].y, len(pts))

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "classes.py"
    exe_path = tmp_path / "classes.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(py_path, exe_path, sdk_path=SDK_DIR, cache_dir=tmp_path / "c", use_cache=False)
    nat = subprocess.run(
        [str(res.assemble_result.output_path)], capture_output=True, text=True, check=True
    )
    cpy = subprocess.run([sys.executable, str(py_path)], capture_output=True, text=True, check=True)
    assert nat.stdout == cpy.stdout


def test_class_validation_errors() -> None:
    with pytest.raises(CompileTypeError, match="first parameter"):
        parse_and_validate("class A:\n    def f(x: int) -> int:\n        return x\n")
    with pytest.raises(UnsupportedFeatureError, match="Nested classes"):
        parse_and_validate("def f() -> None:\n    class Inner:\n        pass\n")
    with pytest.raises(UnsupportedFeatureError, match="not supported for class instance"):
        src = (
            "class A:\n    x: int\n"
            "    def __init__(self, x: int) -> None:\n        self.x = x\nprint(A(1))\n"
        )
        compile_to_asm(src, target="win64", sdk_path=SDK_DIR)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Requires Windows and sdk/bin/fasm.exe")
def test_e2e_sdk_json_fast(tmp_path: Path) -> None:
    src = """
from pyfasmc_sdk import json_get_int, json_get_str

def main() -> None:
    payload: str = '{"title": "FASM Modern SDK", "count": 42, "neg": -7}'
    title: str = json_get_str(payload, "title", 64)
    count: int = json_get_int(payload, "count", -1)
    neg: int = json_get_int(payload, "neg", 0)
    missing: int = json_get_int(payload, "absent", 99)
    print(title)
    print(count, neg, missing)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "json_demo.py"
    exe_path = tmp_path / "json_demo.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        emit_asm=True,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "c",
        use_cache=False,
    )
    assert "json_fast.inc" in res.emit_result.asm
    nat = subprocess.run(
        [str(res.assemble_result.output_path)], capture_output=True, text=True, check=True
    )
    assert nat.stdout == "FASM Modern SDK\n42 -7 99\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Requires Windows and sdk/bin/fasm.exe")
def test_sdk_net_and_ui_assemble_valid_pe64(tmp_path: Path) -> None:
    src = """
from pyfasmc_sdk import (
    COLOR_DEEP_DARK_BG,
    COLOR_SO_ORANGE,
    DWMWA_USE_IMMERSIVE_DARK_MODE,
    enable_dark_mode,
    https_get,
    message_box,
)

def unused_net() -> str:
    return https_get("https://example.com", "pyfasmc/0.1", 1024)

def unused_ui(hwnd: int) -> int:
    enable_dark_mode(hwnd)
    return message_box("Title", "Body")

def main() -> None:
    print(COLOR_DEEP_DARK_BG, COLOR_SO_ORANGE, DWMWA_USE_IMMERSIVE_DARK_MODE)
"""
    py_path = tmp_path / "sdk_all.py"
    exe_path = tmp_path / "sdk_all.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        emit_asm=True,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "c",
        use_cache=False,
    )
    asm = res.emit_result.asm
    assert "net_https.inc" in asm
    assert "ui_fluent.inc" in asm
    assert "WININET.DLL" in asm
    assert "DWMAPI.DLL" in asm
    assert "USER32.DLL" in asm
    if HAS_WIN64_FASM:
        nat = subprocess.run([str(exe_path)], capture_output=True, text=True, check=True)
        assert nat.stdout == f"{0x0017110E} {0x002480F4} 20\n"


def test_sdk_ffi_rejected_on_linux64() -> None:
    src = """
from pyfasmc_sdk import json_get_int
print(json_get_int("{}", "x", 0))
"""
    with pytest.raises(UnsupportedFeatureError, match="not available on target linux64"):
        compile_to_asm(src, target="linux64", sdk_path=SDK_DIR)


@pytest.mark.skipif(not HAS_FASM, reason="Requires sdk/bin/fasm(.exe)")
def test_linux64_full_parity_cross_assembles_elf64(tmp_path: Path) -> None:
    src = """
class Counter:
    value: int

    def __init__(self, start: int) -> None:
        self.value = start

    def inc(self, delta: int) -> int:
        self.value += delta
        return self.value

def main() -> None:
    c: Counter = Counter(10)
    print(c.inc(5))
    xs: list[int] = [1, 2, 3]
    xs.append(4)
    print(xs, len(xs), xs.pop(), 2 in xs)
    d: dict[str, int] = {"a": 1, "b": 2}
    d["c"] = 3
    print(d, d["b"], d.get("x", 9), "a" in d)
    s: str = "  Hello  "
    print(s.strip().lower(), s.strip().upper(), "ell" in s, "ab" * 2, s[2])
    print(3.5 + 1.5, 7 / 2, abs(-2.5), int("42"), float(3), bool(1), str(9))
"""
    _, emit_res = compile_to_asm(
        src, filename="parity.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "parity_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2  # ELFCLASS64
