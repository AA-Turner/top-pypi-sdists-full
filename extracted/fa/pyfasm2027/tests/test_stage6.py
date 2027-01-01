"""Stage 6 tests: str iter, reversed/list/set, inheritance/@dataclass, CLI check/run, showcase."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.cli import main as cli_main
from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import CompileTypeError, FrontendError

SDK_DIR = Path(__file__).resolve().parents[1] / "sdk"
EXAMPLE_LOG = Path(__file__).resolve().parents[1] / "examples" / "log_analyzer.py"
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
def test_e2e_str_iter_reversed_list_set_builtins(tmp_path: Path) -> None:
    src = """
def main() -> None:
    s: str = "fasm"
    out: str = ""
    for ch in s:
        out += ch.upper()
    print(out)
    print([c for c in s if c != "a"])
    print(list(s))
    print(reversed(s))
    nums: list[int] = [1, 2, 3]
    rev: list[int] = reversed(nums)
    print(rev, nums)
    empty_l: list[int] = list()
    print(empty_l, len(empty_l))
    uniq: set[str] = set("abca")
    print(sorted(uniq), len(uniq))
    copied: list[int] = list({10, 20})
    print(sorted(copied))

if __name__ == "__main__":
    main()
"""
    proc = _build_win64(tmp_path, "str_iter6", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "FASM\n"
        "['f', 's', 'm']\n"
        "['f', 'a', 's', 'm']\n"
        "['m', 's', 'a', 'f']\n"
        "[3, 2, 1] [1, 2, 3]\n"
        "[] 0\n"
        "['a', 'b', 'c'] 3\n"
        "[10, 20]\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_inheritance_and_dataclass(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int = 0

    def manhattan(self) -> int:
        return abs(self.x) + abs(self.y)

@dataclass
class Point3D(Point):
    z: int = 5

    def sum3(self) -> int:
        return self.manhattan() + abs(self.z)

class Animal:
    name: str
    def __init__(self, name: str) -> None:
        self.name = name
    def __str__(self) -> str:
        return f"Animal({self.name})"
    def speak(self) -> str:
        return f"{self.name}!"

class Dog(Animal):
    loud: bool
    def __init__(self, name: str, loud: bool) -> None:
        super().__init__(name)
        self.loud = loud
    def bark(self) -> str:
        base_msg: str = super().speak()
        return base_msg.upper() if self.loud else base_msg

def show_animal(a: Animal) -> str:
    return a.speak()

def main() -> None:
    p: Point = Point(3, -4)
    print(p, p.manhattan())
    p2: Point = Point(7)
    print(p2)
    q: Point3D = Point3D(1, 2, 3)
    print(q, q.manhattan(), q.sum3())
    up: Point = q
    print(up.manhattan())
    d: Dog = Dog("Rex", True)
    print(d, d.speak(), d.bark(), show_animal(d))

if __name__ == "__main__":
    main()
"""
    proc = _build_win64(tmp_path, "inherit6", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "Point(x=3, y=-4) 7\n"
        "Point(x=7, y=0)\n"
        "Point3D(x=1, y=2, z=3) 3 6\n"
        "3\n"
        "Animal(Rex) Rex! REX! Rex!\n"
    )


def test_stage6_validation_errors() -> None:
    with pytest.raises(FrontendError, match="Circular class inheritance"):
        compile_to_asm("class A(B):\n    pass\nclass B(A):\n    pass\n")
    with pytest.raises(CompileTypeError, match="cannot follow a field with a default"):
        compile_to_asm(
            "from dataclasses import dataclass\n"
            "@dataclass\nclass Bad:\n    a: int = 1\n    b: int\n"
        )
    with pytest.raises(CompileTypeError, match="incompatible type"):
        compile_to_asm(
            "class A:\n    x: int\nclass B(A):\n    x: str\n"
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_cli_check_and_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    src_file = tmp_path / "hello.py"
    src_file.write_text("print('hi_cli')\n", encoding="utf-8")
    cli_main(["check", str(src_file), "--opt", "2"])
    out = capsys.readouterr().out
    assert "OK" in out and "functions" in out

    bad_file = tmp_path / "bad.py"
    bad_file.write_text("def f() -> int:\n    return 'no'\n", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        cli_main(["check", str(bad_file)])
    assert exc.value.code == 1

    with pytest.raises(SystemExit) as run_exc:
        cli_main(["run", str(src_file), "--sdk", str(SDK_DIR), "--no-cache"])
    assert run_exc.value.code == 0


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_showcase_log_analyzer_matches_cpython(tmp_path: Path) -> None:
    exe_path = tmp_path / "log_analyzer.exe"
    res = build_file(
        EXAMPLE_LOG,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    nat = subprocess.run(
        [str(res.assemble_result.output_path)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    cpy = subprocess.run(
        [sys.executable, str(EXAMPLE_LOG)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    assert nat.stdout == cpy.stdout


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage6_cross_assembles_elf64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass

@dataclass
class Base:
    x: int

@dataclass
class Sub(Base):
    y: int = 2

def main() -> None:
    s: Sub = Sub(3)
    print(s, reversed("abc"), list(set("aba")))
    for ch in "xy":
        print(ch)
"""
    _, emit_res = compile_to_asm(
        src, filename="stage6.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage6_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2
