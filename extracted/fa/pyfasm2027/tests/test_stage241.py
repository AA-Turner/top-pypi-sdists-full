"""Stage 241 tests: null-safe Optional[str] methods and nested callable widget helper inlining."""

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
def test_stage241_opt_str_methods_and_nested_tb_btn_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import colorchooser
from typing import Callable

class MiniTable(tk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg="#ffffff", bd=0)
        self.count: int = 0
        self.btns: list[tk.Button] = []
        self._build_widget()

    def _action_add_row(self) -> None:
        self.count += 10

    def _action_add_col(self) -> None:
        self.count += 3

    def _build_widget(self) -> None:
        def _tb_btn(txt: str, cmd: Callable, tip: str) -> None:
            btn = tk.Button(
                self,
                text=txt,
                bg="#f1f5f9",
                fg="#334155",
                relief=tk.FLAT,
                bd=0,
                command=cmd,
            )
            btn.pack(side=tk.LEFT, padx=2)
            self.btns.append(btn)
            _t: str = tip

        _tb_btn("+ Row", self._action_add_row, "Add row")
        _tb_btn("+ Col", self._action_add_col, "Add col")

def main() -> None:
    c1 = colorchooser.askcolor(color="#a1b2c3")
    s1: str = c1[1].upper() if c1[1] else "NONE"
    c2 = colorchooser.askcolor()
    s2: str = c2[1].upper()
    root = tk.Tk()
    mt = MiniTable(root)
    for b in mt.btns:
        mt._dispatch_cb(b.cb_id, "")
    print(s1, len(s2), mt.count)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s241_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "#A1B2C3 0 13"


def test_stage241_strict_rejects_opt_str_method_and_nested_callable_helper() -> None:
    src1 = """
def fmt(s: str | None) -> str:
    return s.upper()

def main() -> None:
    print(fmt("hi"))
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src1, target="win64", opt_level=2, compat=False)

    src2 = """
import tkinter as tk
from typing import Callable

class MiniTable(tk.Frame):
    def __init__(self, parent: tk.Tk) -> None:
        super().__init__(parent)
        def _tb_btn(txt: str, cmd: Callable) -> None:
            _b = tk.Button(self, text=txt, command=cmd)
        _tb_btn("A", self._go)

    def _go(self) -> None:
        return

def main() -> None:
    root: tk.Tk = tk.Tk()
    _mt: MiniTable = MiniTable(root)
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src2, target="win64", opt_level=2, compat=False)


def test_stage241_linux64_opt_str_method_cross_compile(tmp_path: Path) -> None:
    src = """
def up(x: str | None) -> str:
    return x.upper()

def main() -> None:
    a: str | None = "hello"
    b: str | None = None
    print(up(a), len(up(b)))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s241_linux64.py"
    elf = tmp_path / "s241_linux64"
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
    data = res.assemble_result.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
