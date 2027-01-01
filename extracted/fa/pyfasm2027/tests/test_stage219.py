"""Stage 219 tests: `colorchooser.askcolor` kwargs & local widget capture in lambdas."""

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
def test_stage219_colorchooser_kwargs_and_canvas_cap_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import colorchooser, ttk

class Dlg(tk.Toplevel):
    ok: int

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        canvas = tk.Canvas(self, width=100, height=60, highlightthickness=0)
        inner = ttk.Frame(canvas)
        canvas.create_window((0, 0), window=inner, anchor=tk.NW)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        self._dispatch_cb(1, "0")
        self.ok = 1

def main() -> None:
    win = tk.Tk()
    dlg = Dlg(win)
    res = colorchooser.askcolor(title="Pick", initialcolor="#0284c7", parent=win)
    hx = res[1] if res[1] is not None else "none"
    print(dlg.ok, hx)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s219_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 #0284c7"


def test_stage219_strict_rejects_unknown_askcolor_kwarg() -> None:
    src = """
from tkinter import colorchooser

def main() -> None:
    colorchooser.askcolor(bogus="#fff")
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_cc_kw.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage219_linux64_colorchooser_cross_compile(tmp_path: Path) -> None:
    src = """
from tkinter import colorchooser

def main() -> None:
    res = colorchooser.askcolor(title="Color", initialcolor="#112233")
    print(res[1] if res[1] is not None else "")

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s219_linux.py"
    elf = tmp_path / "s219_linux.elf"
    entry.write_text(src, encoding="utf-8")
    with pytest.raises(Exception, match="pg_render_text"):
        build_file(
            entry,
            elf,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
