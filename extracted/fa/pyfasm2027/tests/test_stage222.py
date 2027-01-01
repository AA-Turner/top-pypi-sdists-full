"""Stage 222 tests: `ttk.*` tuple `padding=(...)` & multi-site same-owner nested callbacks."""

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
def test_stage222_ttk_tuple_padding_and_multi_site_cb_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from typing import Callable

class Item:
    val: int

    def __init__(self, val: int) -> None:
        self.val = val

class EditorDlg(tk.Toplevel):
    def __init__(
        self,
        parent: tk.Tk,
        on_insert: Callable[[int, str, bool], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.on_insert = on_insert
        f = ttk.Frame(self, padding=(10, 6, 10, 10))
        f2 = ttk.Frame(f, padding=(4, 2))
        _f2 = f2

    def confirm(self, x: int, s: str, flag: bool) -> None:
        if self.on_insert:
            self.on_insert(x, s, flag)

class App(tk.Tk):
    total: int

    def __init__(self) -> None:
        super().__init__()
        self.total = 0

    def add_new(self) -> None:
        def _ins(x: int, s: str, flag: bool) -> None:
            if flag:
                self.total += x + len(s)

        dlg = EditorDlg(self, on_insert=_ins)
        dlg.confirm(10, "hi", True)

    def edit_old(self, it: Item) -> None:
        def _upd(x: int, s: str, flag: bool) -> None:
            it.val = x + len(s) + (1 if flag else 0)

        dlg = EditorDlg(self, on_insert=_upd)
        dlg.confirm(20, "abc", True)

def main() -> None:
    app = App()
    app.add_new()
    it = Item(0)
    app.edit_old(it)
    print(app.total, it.val)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s222_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "12 24"


def test_stage222_strict_rejects_tuple_for_int_padding() -> None:
    src = """
class FrameStub:
    def __init__(self, padding: int = 0) -> None:
        self.p: int = padding

def main() -> None:
    FrameStub(padding=(4, 2))
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_pad_tup.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage222_linux64_multi_site_cb_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Box:
    val: int

    def __init__(self, val: int) -> None:
        self.val = val

class Dlg:
    def __init__(self, on_done: Callable[[int], None] | None = None) -> None:
        self.on_done = on_done

    def fire(self, n: int) -> None:
        if self.on_done:
            self.on_done(n)

class Owner:
    acc: int

    def __init__(self) -> None:
        self.acc = 0

    def run_a(self) -> None:
        def cb_a(n: int) -> None:
            self.acc += n

        d = Dlg(on_done=cb_a)
        d.fire(3)

    def run_b(self, b: Box) -> None:
        def cb_b(n: int) -> None:
            b.val = n * 2

        d = Dlg(on_done=cb_b)
        d.fire(5)

def main() -> None:
    o = Owner()
    o.run_a()
    b = Box(0)
    o.run_b(b)
    print(o.acc, b.val)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s222_linux.py"
    elf = tmp_path / "s222_linux.elf"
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
