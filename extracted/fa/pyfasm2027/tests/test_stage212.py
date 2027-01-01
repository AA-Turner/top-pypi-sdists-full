"""Stage 212 tests: `ttk.Treeview` tuple columns/values & `Spinbox.set(int)`."""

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
def test_stage212_treeview_tuple_and_spinbox_set_int_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    win = tk.Tk()
    tree = ttk.Treeview(
        win,
        columns=("rank", "word", "count"),
        show="headings",
        height=10,
    )
    tree.heading("rank", text="#")
    tree.column("rank", width=50, minwidth=30, anchor=tk.CENTER)
    tree.insert("", tk.END, values=(1, "alpha", 7))
    sp = ttk.Spinbox(win, from_=1, to=20, width=5)
    sp.set(12)
    print(len(tree.columns), len(tree.rows), tree.rows[0][1][1], tree.rows[0][1][2], sp.get())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s212_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "3 1 alpha 7 12"


def test_stage212_strict_rejects_int_to_str_setter() -> None:
    src = """
class Box:
    val: str

    def __init__(self) -> None:
        self.val = ""

    def set(self, value: str) -> None:
        self.val = value

def main() -> None:
    b = Box()
    b.set(12)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_spin_set.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage212_linux64_tuple_str_list_unaffected(tmp_path: Path) -> None:
    src = """
def join_cols(cols: list[str]) -> int:
    return len(cols)

def main() -> None:
    print(join_cols(["a", "b", "c"]))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s212_linux.py"
    elf = tmp_path / "s212_linux.elf"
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
