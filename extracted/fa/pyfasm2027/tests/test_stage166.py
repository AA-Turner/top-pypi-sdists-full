"""Stage 166 tests: conditional `ttk.Window` base & `tag_configure(**tag_kwargs)` lowering."""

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
def test_stage166_cond_window_base_and_tag_configure_kwargs_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
import ttkbootstrap as ttk

HAS_TB: bool = True

class App(ttk.Window if HAS_TB else tk.Tk):
    def __init__(self) -> None:
        if HAS_TB:
            super().__init__(themename="darkly")
        else:
            super().__init__()
        self.tree = ttk.Treeview(self)

    def style_row(self, tag: str, bg: str, fg: str) -> None:
        tag_kwargs = {}
        if bg:
            tag_kwargs["background"] = bg
        else:
            tag_kwargs["background"] = "#EEEEEE"
        if fg:
            tag_kwargs["foreground"] = fg
        tag_kwargs["font"] = ("Segoe UI", 10, "bold", "roman")
        self.tree.tag_configure(tag, **tag_kwargs)

def main() -> None:
    app = App()
    app.style_row("r0", "#112233", "#FFFFFF")
    app.style_row("r1", "", "#222222")
    print(
        app.themename,
        app.tree.tag_bg["r0"],
        app.tree.tag_fg["r0"],
        app.tree.tag_bg["r1"],
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s166_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "darkly #112233 #FFFFFF #EEEEEE"


def test_stage166_strict_rejects_cond_base_and_tag_configure_kwargs() -> None:
    src_base = """
import tkinter as tk
import ttkbootstrap as ttk

FLAG: bool = True

class App(ttk.Window if FLAG else tk.Tk):
    pass
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src_base,
            filename="strict_base.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    src_tc = """
import tkinter as tk
from tkinter import ttk

def f(tree: ttk.Treeview) -> None:
    d: dict[str, str] = {}
    d["background"] = "#000000"
    tree.tag_configure("x", **d)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src_tc,
            filename="strict_tc.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage166_linux64_cross_compile_tag_configure_lower(tmp_path: Path) -> None:
    src = """
class Grid:
    def __init__(self) -> None:
        self.bg: str = ""
        self.fg: str = ""

    def tag_configure(
        self,
        tag: str,
        background: str = "",
        foreground: str = "",
        font: tuple[str, int, str, str] | None = None,
    ) -> None:
        _t: str = tag
        _f: tuple[str, int, str, str] | None = font
        self.bg = background
        self.fg = foreground

class App:
    def __init__(self) -> None:
        self.grid = Grid()

    def apply(self, bg: str) -> None:
        kw = {}
        if bg:
            kw["background"] = bg
        else:
            kw["background"] = "#AAAAAA"
        kw["foreground"] = "#111111"
        self.grid.tag_configure("r", **kw)

def main() -> None:
    a = App()
    a.apply("#123456")
    print(a.grid.bg, a.grid.fg)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s166_linux.py"
    elf = tmp_path / "s166_linux.elf"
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
