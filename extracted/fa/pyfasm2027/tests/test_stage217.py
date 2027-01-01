"""Stage 217 tests: `ttk.Radiobutton` `variable=` & `Axes.plot` numeric x-axis coercion."""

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
def test_stage217_radiobutton_var_and_axes_plot_int_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt

def main() -> None:
    win = tk.Tk()
    var = tk.StringVar(value="none")
    rb = ttk.Radiobutton(win, text="All", value="all", variable=var)
    rb.invoke()
    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
    xs: list[int] = list(range(3))
    ax.plot(xs, [1.0, 2.0, 3.0], color="#2563EB", linewidth=1.5)
    print(var.get(), len(ax.lines), len(ax.lines[0].xs))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s217_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "all 1 3"


def test_stage217_strict_rejects_int_list_for_str_list_param() -> None:
    src = """
def take_strs(xs: list[str]) -> int:
    return len(xs)

def main() -> None:
    ys: list[int] = [1, 2, 3]
    take_strs(ys)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_int_str_list.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage217_linux64_str_list_unaffected(tmp_path: Path) -> None:
    src = """
def take_strs(xs: list[str]) -> int:
    return len(xs)

def main() -> None:
    print(take_strs(["a", "b"]))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s217_linux.py"
    elf = tmp_path / "s217_linux.elf"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
