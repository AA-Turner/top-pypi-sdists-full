"""Stage 223 tests: `Listbox.select_set` and lifted zero-arg nested button callbacks."""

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
def test_stage223_listbox_select_set_and_nested_btn_cb_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

class Dlg(tk.Toplevel):
    result: str

    def __init__(self, parent: tk.Tk) -> None:
        super().__init__(parent)
        self.result = ""
        self.lb = tk.Listbox(self)
        self.lb.insert(tk.END, "General")
        self.lb.insert(tk.END, "Number")
        self.lb.select_set(1)
        self._open_sub()

    def _insert_token(self, tok: str) -> None:
        self.result = tok

    def _open_sub(self) -> None:
        sub = tk.Toplevel(self)
        vt = tk.StringVar(value="sup")
        eb = ttk.Entry(sub)
        eb.insert(0, "x")
        ev = ttk.Entry(sub)
        ev.insert(0, "2")

        def _do_ins() -> None:
            base = eb.get().strip() or "k"
            val = ev.get().strip() or "1"
            is_sub = vt.get() == "sub"
            tok = f"{base}_{{{val}}}" if is_sub else f"{base}^{{{val}}}"
            self._insert_token(tok)
            sub.destroy()

        btn = ttk.Button(sub, text="OK", command=_do_ins)
        _btn = btn

def main() -> None:
    root = tk.Tk()
    d = Dlg(root)
    d._dispatch_cb(1, "0")
    sel = d.lb.curselection()
    print(sel[0], d.result)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s223_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 x^{2}"


def test_stage223_strict_rejects_nested_button_cb() -> None:
    src = """
import tkinter as tk
from tkinter import ttk

class Dlg(tk.Toplevel):
    def __init__(self, parent: tk.Tk) -> None:
        super().__init__(parent)
        def _do_ins() -> None:
            return
        _b = ttk.Button(self, text="OK", command=_do_ins)

def main() -> None:
    r = tk.Tk()
    _d = Dlg(r)

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage223_linux64_listbox_and_nested_cb_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

class Dlg(tk.Toplevel):
    out: str

    def __init__(self, parent: tk.Tk) -> None:
        super().__init__(parent)
        self.out = ""
        lb = tk.Listbox(self)
        lb.insert(tk.END, "A")
        lb.insert(tk.END, "B")
        lb.select_set(1)
        vt = tk.StringVar(value="sub")

        def _do_ins() -> None:
            self.out = vt.get()

        _b = ttk.Button(self, text="OK", command=_do_ins)

def main() -> None:
    r = tk.Tk()
    d = Dlg(r)
    d._dispatch_cb(1, "0")
    print(d.out)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s223_linux64.py"
    elf = tmp_path / "s223_linux64"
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
