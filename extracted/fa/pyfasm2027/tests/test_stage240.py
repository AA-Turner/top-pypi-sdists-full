"""Stage 240 tests: Frame/Entry kwargs, Canvas moveto, Treeview bbox/see, place, partial .bind."""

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
def test_stage240_frame_canvas_treeview_place_and_bind_partial_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from functools import partial
from tkinter import ttk

class MiniTabs(tk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(
            parent,
            bg="#ffffff",
            bd=1,
            relief=tk.SOLID,
            highlightthickness=0,
            padx=2,
            pady=2,
        )
        self.last_ctx: str = ""
        self.last_xr: int = -1
        self._canvas = tk.Canvas(self, height=28, highlightthickness=0, bd=0)
        self._canvas.xview_moveto(0)
        self._canvas.xview_moveto(0.5)
        self._canvas.yview_moveto(1.0)
        btn = ttk.Button(self, text="Sheet2", command=partial(self._select, "Sheet2"))
        btn.bind("<Button-3>", partial(self._show_ctx, "Sheet2"))
        self.tab_btn = btn
        self._tree = ttk.Treeview(self, show="headings")
        iid = self._tree.insert("", tk.END, values=["A1"])
        self._tree.see(iid)
        x, y, w, h = self._tree.bbox(iid, "#1")
        self._ed = tk.Entry(
            self._tree,
            bg="#ffffff",
            fg="#000000",
            insertbackground="#000000",
            selectbackground="#cceeff",
            relief="solid",
            bd=2,
        )
        self._ed.place(x=x + 5, y=y + 3, width=w, height=h)

    def _select(self, name: str) -> None:
        self.last_ctx = "sel:" + name

    def _show_ctx(self, sheet_name: str, event: tk.Event) -> None:
        self.last_ctx = "ctx:" + sheet_name
        self.last_xr = event.x_root

def main() -> None:
    root = tk.Tk()
    mt = MiniTabs(root)
    mt._dispatch_cb(2, "Sheet2")
    print(
        mt.last_ctx,
        mt.last_xr,
        mt._ed.place_x,
        mt._ed.place_y,
        mt._ed.winfo_width(),
        mt._ed.winfo_height(),
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s240_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "ctx:Sheet2 0 5 27 80 24"


def test_stage240_strict_rejects_partial_bind() -> None:
    src = """
import tkinter as tk
from functools import partial
from tkinter import ttk

class MiniTabs(tk.Frame):
    def __init__(self, parent: tk.Tk) -> None:
        super().__init__(parent, bd=1)
        btn: ttk.Button = ttk.Button(self, text="S")
        btn.bind("<Button-3>", partial(self._on_ctx, "S"))

    def _on_ctx(self, name: str, event: tk.Event) -> None:
        print(name, event.x_root)

def main() -> None:
    root: tk.Tk = tk.Tk()
    _mt: MiniTabs = MiniTabs(root)

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage240_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from functools import partial
from tkinter import ttk

class MiniTabs(tk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg="#ffffff", bd=1, relief=tk.SOLID)
        c = tk.Canvas(self, height=28)
        c.xview_moveto(0)
        c.yview_moveto(0.5)
        b = ttk.Button(self, text="S1")
        b.bind("<Button-3>", partial(self._on_ctx, "S1"))
        t = ttk.Treeview(self)
        iid = t.insert("", tk.END, values=["v"])
        t.see(iid)
        x, y, w, h = t.bbox(iid, "#1")
        e = tk.Entry(t, bg="#fff", fg="#000", relief="solid", bd=2)
        e.place(x=x, y=y, width=w, height=h)

    def _on_ctx(self, name: str, event: tk.Event) -> None:
        print(name, event.x_root)

def main() -> None:
    root = tk.Tk()
    _mt = MiniTabs(root)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s240_linux64.py"
    elf = tmp_path / "s240_linux64"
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
