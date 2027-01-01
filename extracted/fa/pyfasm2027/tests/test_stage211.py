"""Stage 211 tests: bound-method ctor callbacks & `_dispatch_cb` Optional `None`-init fields."""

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
def test_stage211_attr_ctor_callback_and_dispatch_optional_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
import matplotlib.pyplot as plt
from typing import Callable

class CanvasHelper:
    cleared: int

    def __init__(self) -> None:
        self.cleared = 0

    def clear_highlights(self) -> None:
        self.cleared = 7

class ChildDlg(tk.Toplevel):
    def __init__(
        self,
        parent: tk.Tk,
        on_close: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.on_close_cb = on_close
        self._figure = None
        self.after(100, self._make_chart)
        self._dispatch_cb(1, "")
        self._close()

    def _make_chart(self) -> None:
        self._figure, ax = plt.subplots(figsize=(7, 5), dpi=100)
        ax.set_title("Chart")

    def _close(self) -> None:
        if self.on_close_cb:
            self.on_close_cb()

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.helper = CanvasHelper()
        self.dlg = ChildDlg(self, on_close=self.helper.clear_highlights)

def main() -> None:
    app = App()
    has_fig = 1 if app.dlg._figure is not None else 0
    print(app.helper.cleared, has_fig)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s211_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "7 1"


def test_stage211_strict_rejects_unannotated_none_field() -> None:
    src = """
class Box:
    def __init__(self) -> None:
        self.val = None

    def set_val(self, x: int) -> None:
        self.val = x
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_none_field.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage211_linux64_dispatch_optional_field(tmp_path: Path) -> None:
    src = """
class Box:
    def __init__(self) -> None:
        self.val = None
        self._dispatch_cb(1, "")

    def _fill(self) -> None:
        self.val = 19

    def _dispatch_cb(self, cb_id: int, arg: str) -> None:
        if cb_id == 1:
            self._fill()

def main() -> None:
    b = Box()
    print(0 if b.val is None else b.val)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s211_linux.py"
    elf = tmp_path / "s211_linux.elf"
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
