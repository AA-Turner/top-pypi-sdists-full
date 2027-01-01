"""Stage 244 tests: winfo_toplevel, config(menu=...), Menu accelerator/state, and Spinbox font."""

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
def test_stage244_winfo_toplevel_menu_and_spinbox_font_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

class MiniApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.hits: int = 0
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        file_m = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_m)
        file_m.add_command(
            label="New",
            command=self._on_new,
            accelerator="Ctrl+N",
            state="normal",
        )
        file_m.add_command(
            label="Open",
            command=self._on_open,
            accelerator="Ctrl+O",
        )
        self.file_menu = file_m
        outer = tk.Frame(self)
        inner = tk.Frame(outer)
        self.top_match: bool = inner.winfo_toplevel() is self
        dlg = tk.Toplevel(inner)
        dlg.transient(inner.winfo_toplevel())
        sp1 = tk.Spinbox(outer, from_=1, to=20, width=6, font=("Segoe UI", 9))
        sp1.delete(0, tk.END)
        sp1.insert(0, "5")
        sp2 = ttk.Spinbox(outer, from_=1, to=20, width=6, font=("Segoe UI", 9))
        sp2.delete(0, tk.END)
        sp2.insert(0, "7")
        self.sp1_val: str = sp1.get()
        self.sp2_val: str = sp2.get()

    def _on_new(self) -> None:
        self.hits += 1

    def _on_open(self) -> None:
        self.hits += 10

def main() -> None:
    app = MiniApp()
    app._dispatch_cb(1, "")
    app._dispatch_cb(2, "")
    print(app.top_match, len(app.file_menu.entries), app.sp1_val, app.sp2_val, app.hits)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s244_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "True 2 5 7 11"


def test_stage244_strict_rejects_tuple_font_on_spinbox() -> None:
    src = """
import tkinter as tk

def main() -> None:
    root: tk.Tk = tk.Tk()
    _sp: tk.Spinbox = tk.Spinbox(root, from_=1, to=10, font=("Segoe UI", 9))
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage244_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    root = tk.Tk()
    mb = tk.Menu(root)
    root.config(menu=mb)
    mb.add_command(label="New", accelerator="Ctrl+N", state="normal")
    f = tk.Frame(root)
    _t = f.winfo_toplevel()
    _s1 = tk.Spinbox(f, from_=1, to=10, font=("Segoe UI", 9))
    _s2 = ttk.Spinbox(f, from_=1, to=10, font=("Segoe UI", 9))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s244_linux64.py"
    elf = tmp_path / "s244_linux64"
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
