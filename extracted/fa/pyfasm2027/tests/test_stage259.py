"""Stage 259 tests: ttk.Treeview identify_row/column/region, bind_cb for
<Button-1>/<<TreeviewSelect>>, and compat_gui Event(x, y) dispatch.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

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
def test_stage259_treeview_identify_and_button1_event_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk


class App(tk.Tk):
    last_x: int
    last_y: int
    sel_hits: int

    def __init__(self) -> None:
        super().__init__()
        self.last_x = -1
        self.last_y = -1
        self.sel_hits = 0
        self.tree = ttk.Treeview(self, columns=("rn", "A", "B"), show="headings")
        self.tree.column("rn", width=48)
        self.tree.column("A", width=100)
        self.tree.column("B", width=120)
        self.tree.insert("", "end", iid="r1", values=["1", "foo", "bar"])
        self.tree.insert("", "end", iid="r2", values=["2", "baz", "qux"])
        self.tree.bind("<Button-1>", self._on_click)
        self.tree.bind("<<TreeviewSelect>>", self._on_sel)

    def _on_click(self, event: tk.Event) -> None:
        self.last_x = event.x
        self.last_y = event.y

    def _on_sel(self, event: tk.Event) -> None:
        _e = event
        self.sel_hits += 1


def main() -> None:
    app = App()
    t = app.tree
    reg_h = t.identify_region(80, 10)
    reg_c = t.identify_region(80, 30)
    rid = t.identify_row(52)
    cid = t.identify_column(160)
    reg_n = t.identify_region(400, 200)
    # Simulate dispatcher passing widget-local "x,y"
    app._dispatch_cb(t.bind_button1_cb, "160,52")
    app._dispatch_cb(t.bind_tv_select_cb, "")
    print(reg_h, reg_c, rid, cid, reg_n, app.last_x, app.last_y, app.sel_hits)


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s259_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "heading cell r2 #3 nothing 160 52 1"


def test_stage259_linux64_rejects_win32_treeview() -> None:
    src = """
from tkinter import ttk
def main() -> None:
    t = ttk.Treeview()
    print(t.identify_row(10))
"""
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(
            src,
            filename="s259_l64.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=True,
        )
