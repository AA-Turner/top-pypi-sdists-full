"""Stage 214 tests: sibling nested callbacks & `matplotlib.figure.Axes` chart API."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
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
def test_stage214_sibling_nested_callbacks_and_axes_charts_win64(tmp_path: Path) -> None:
    src = """
from typing import Callable
import matplotlib.pyplot as plt

class Dialog:
    def __init__(
        self,
        on_find: Callable[[int], int],
        on_replace: Callable[[int], int],
    ) -> None:
        self.on_find = on_find
        self.on_replace = on_replace

    def run(self) -> int:
        return self.on_find(3) + self.on_replace(4)

class App:
    base: int

    def __init__(self) -> None:
        self.base = 10

    def open_dlg(self) -> int:
        def h_find(x: int) -> int:
            return self.base + x

        def h_replace(x: int) -> int:
            return h_find(x) + 100

        d = Dialog(on_find=h_find, on_replace=h_replace)
        return d.run()

def main() -> None:
    app = App()
    fig, ax = plt.subplots(figsize=(7, 5), dpi=100)
    xs: list[int] = list(range(3))
    ax.bar(xs, [1.0, 2.0, 3.0], 0.5, label="s1", color="#2563EB")
    ax.set_xticks(xs)
    ax.set_xticklabels(["a", "b", "c"], rotation=35, ha="right")
    ax.set_title("Bars", pad=10)
    ax.tick_params(axis="x", rotation=35)
    print(app.open_dlg(), len(ax.lines))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s214_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "127 1"


def test_stage214_strict_rejects_int_list_for_float_list_param() -> None:
    src = """
def take_floats(xs: list[float]) -> int:
    return len(xs)

def main() -> None:
    ys: list[int] = [1, 2, 3]
    take_floats(ys)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_int_float_list.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage214_linux64_sibling_callbacks_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Dlg:
    def __init__(
        self,
        f1: Callable[[int], int],
        f2: Callable[[int], int],
    ) -> None:
        self.f1 = f1
        self.f2 = f2

    def call(self) -> int:
        return self.f1(1) + self.f2(2)

class Owner:
    k: int

    def __init__(self) -> None:
        self.k = 5

    def go(self) -> int:
        def a(x: int) -> int:
            return self.k * x

        def b(x: int) -> int:
            return a(x) + 1

        d = Dlg(f1=a, f2=b)
        return d.call()

def main() -> None:
    o = Owner()
    print(o.go())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s214_linux.py"
    elf = tmp_path / "s214_linux.elf"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
