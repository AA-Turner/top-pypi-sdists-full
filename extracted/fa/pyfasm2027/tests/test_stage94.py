"""Stage 94 tests: pure-FASM `tkinter` package (widgets, Canvas, Menu, dialogs)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str) -> Path:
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
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage94_tkinter_widgets_and_dialogs_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import Menu, colorchooser, filedialog, messagebox, simpledialog

def main() -> None:
    root = tk.Tk()
    tl = tk.Toplevel(root, 320, 200)
    tl.title("Child")
    c = tk.Canvas(tl, 200, 100, "#112233")
    lid: int = c.create_line(0.0, 0.0, 10.0, 20.0, "#ff0000")
    rid: int = c.create_rectangle(1.0, 2.0, 3.0, 4.0, "#00ff00")
    c.delete(str(lid))
    t = tk.Text(tl, 180, 90)
    t.insert("1.0", "hello tk")
    t.tag_configure("kw", "#60a5fa", "")
    t.tag_add("kw", "1.0", "1.5")
    m = Menu(root, 0)
    m.add_command("Copy")
    m.add_separator()
    sv = tk.StringVar("ok")
    res_msg: str = messagebox.showinfo("Title", "Body")
    save_p: str = filedialog.asksaveasfilename("Save", "", "report", ".xlsx")
    sval: str | None = simpledialog.askstring("Q", "Name?", "alice")
    _, chex = colorchooser.askcolor("#f48024", "Pick")
    print(
        tl.title(),
        len(c.items),
        rid,
        t.get(),
        len(m.entries),
        sv.get(),
        tk.BOTH,
        res_msg,
        save_p,
        sval,
        chex,
    )

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s94_tk", src)
    proc = subprocess.run(
        [str(exe)], capture_output=True, text=True, encoding="utf-8", check=False
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "[INFO] Title: Body"
    assert lines[1] == "Child 1 2 hello tk 2 ok both ok report.xlsx alice #f48024"


def test_stage94_linux64_cross_compile() -> None:
    src = """
import tkinter as tk
from tkinter import filedialog, messagebox

def main() -> None:
    print(tk.END, messagebox.askyesno("q", "m"), filedialog.askdirectory("d", "/tmp"))
"""
    _, emit_res = compile_to_asm(
        src, filename="s94_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
