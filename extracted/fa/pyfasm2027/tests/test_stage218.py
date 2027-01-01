"""Stage 218 tests: `tk.Label` classic kwargs & `tkinter.filedialog` `filetypes=`."""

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
def test_stage218_tk_label_kwargs_and_filedialog_filetypes_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import filedialog

def main() -> None:
    win = tk.Tk()
    lbl = tk.Label(
        win,
        text="x",
        bg="#cbd5e1",
        fg="#111827",
        relief=tk.SOLID,
        bd=1,
        highlightthickness=0,
        cursor="hand2",
        padx=4,
        pady=2,
    )
    p = filedialog.asksaveasfilename(
        initialfile="chart",
        defaultextension=".png",
        filetypes=[("PNG File", "*.png"), ("All Files", "*.*")],
    )
    print(lbl.fg_color[0], lbl.text_color[0], p)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s218_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "#cbd5e1 #111827 chart.png"


def test_stage218_strict_rejects_unknown_filedialog_kwarg() -> None:
    src = """
from tkinter import filedialog

def main() -> None:
    filedialog.asksaveasfilename(bogus_opt="x")
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_fd_kw.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage218_linux64_filedialog_filetypes_cross_compile(tmp_path: Path) -> None:
    src = """
from tkinter import filedialog

def main() -> None:
    p = filedialog.asksaveasfilename(
        initialfile="report",
        defaultextension=".pdf",
        filetypes=[("PDF", "*.pdf")],
    )
    print(p)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s218_linux.py"
    elf = tmp_path / "s218_linux.elf"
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
