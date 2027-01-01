"""Stage 167 tests: single-owner attr callback lambdas & Tk scroll `*args` + method dedupe."""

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
def test_stage167_attr_cb_lambda_and_scroll_varargs_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from typing import Callable

class DocInfo:
    def __init__(self, pages: int) -> None:
        self.pages: int = pages

class StatusBar:
    def __init__(self) -> None:
        self.summary: str = ""

    def update_info(self, doc: DocInfo, zoom: int) -> None:
        self.summary = str(doc.pages) + ":" + str(zoom)

class DocCanvas:
    def __init__(self) -> None:
        self.on_document_changed: Callable[[DocInfo], None] | None = None

    def notify(self, doc: DocInfo) -> None:
        if self.on_document_changed:
            self.on_document_changed(doc)

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.zoom: int = 125
        self.status_bar = StatusBar()
        self.canvas = DocCanvas()
        self.canvas.on_document_changed = lambda d: self.status_bar.update_info(d, self.zoom)
        self.tree = ttk.Treeview(self)
        self.vsb = ttk.Scrollbar(self)
        self.scroll_hits: int = 0

    def _on_tree_y_scroll(self, *args) -> None:
        self.vsb.set(*args)
        self.scroll_hits += 1

    def _on_tree_y_scroll(self, *args) -> None:
        if self.vsb:
            self.vsb.set(*args)
        self.scroll_hits += 10

    def _on_v_scroll(self, *args) -> None:
        self.tree.yview(*args)
        self.scroll_hits += 100

def main() -> None:
    app = App()
    app.canvas.notify(DocInfo(4))
    app._on_tree_y_scroll(0.25, 0.75)
    app._on_v_scroll(0.1, 0.9)
    print(app.status_bar.summary, app.scroll_hits)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s167_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "4:125 110"


def test_stage167_strict_rejects_attr_cb_lambda_and_scroll_varargs() -> None:
    src_cb = """
from typing import Callable

class Child:
    def __init__(self) -> None:
        self.cb: Callable[[int], None] | None = None

class Owner:
    def __init__(self) -> None:
        self.child = Child()
        self.child.cb = lambda x: self.handle(x)

    def handle(self, x: int) -> None:
        _v: int = x
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src_cb,
            filename="strict_cb.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    src_sc = """
class Grid:
    def yview(self, a: float = 0.0, b: float = 1.0) -> None:
        _a: float = a
        _b: float = b

class App:
    def __init__(self) -> None:
        self.grid = Grid()

    def _on_scroll(self, *args) -> None:
        self.grid.yview(*args)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src_sc,
            filename="strict_sc.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage167_linux64_cross_compile_attr_cb_lambda(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Msg:
    def __init__(self, code: int) -> None:
        self.code: int = code

class Child:
    def __init__(self) -> None:
        self.on_msg: Callable[[Msg], None] | None = None

    def fire(self, m: Msg) -> None:
        if self.on_msg:
            self.on_msg(m)

class Owner:
    def __init__(self) -> None:
        self.last: int = 0
        self.child = Child()
        self.child.on_msg = lambda m: self.record(m)

    def record(self, m: Msg) -> None:
        self.last = m.code

def main() -> None:
    o = Owner()
    o.child.fire(Msg(77))
    print(o.last)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s167_linux.py"
    elf = tmp_path / "s167_linux.elf"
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
