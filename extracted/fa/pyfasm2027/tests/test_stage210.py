"""Stage 210 tests: `ttk.Label` `foreground`/`background` & `matplotlib.pyplot`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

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
def test_stage210_ttk_label_colors_and_pyplot_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class Dlg(tk.Toplevel):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self._figure = None
        self.lbl = ttk.Label(self, text="ok", foreground="#0ea5e9", background="#111827")
        self._make_chart()

    def _make_chart(self) -> None:
        self._figure, ax = plt.subplots(figsize=(7.0, 5.0), dpi=100)
        ax.set_title("Chart")
        self._figure.tight_layout()
        canvas = FigureCanvasTkAgg(self._figure, master=self)
        canvas.draw()
        plt.close(self._figure)

def main() -> None:
    win = tk.Tk()
    dlg = Dlg(win)
    ok_fig = 1 if dlg._figure is not None else 0
    print(dlg.lbl.text_color[0], dlg.lbl.fg_color[0], ok_fig)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s210_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "#0ea5e9 #111827 1"


def test_stage210_strict_rejects_unknown_label_kwarg() -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    win = tk.Tk()
    ttk.Label(win, text="hi", bogus_opt=1)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_lbl_kw.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage210_linux64_pyplot_win32_gate(tmp_path: Path) -> None:
    src = """
import matplotlib
import matplotlib.pyplot as plt

def main() -> None:
    matplotlib.use("Agg")
    fig, ax = plt.subplots(figsize=(6.0, 4.0), dpi=100)
    ax.set_title("Linux")
    fig.tight_layout()
    fig.savefig("out.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(fig.dpi)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s210_linux.py"
    elf = tmp_path / "s210_linux.elf"
    entry.write_text(src, encoding="utf-8")
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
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
