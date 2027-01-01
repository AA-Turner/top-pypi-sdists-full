"""Stage 208 tests: `Toplevel.protocol` rewrite & `Canvas.create_window`/`bbox`/`scrollregion`."""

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
def test_stage208_toplevel_protocol_and_canvas_window_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

class Dlg(tk.Toplevel):
    proto_ok: int
    win_id: int
    b0: int
    b1: int
    b2: int
    b3: int

    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        cv = tk.Canvas(self, width=120, height=40, highlightthickness=0)
        inner = ttk.Frame(cv)
        self.win_id = cv.create_window((0, 0), window=inner, anchor=tk.NW)
        bb = cv.bbox("all")
        cv.configure(scrollregion=bb)
        self.proto_ok = 1 if self.close_cb > 0 else 0
        self.b0 = bb[0]
        self.b1 = bb[1]
        self.b2 = bb[2]
        self.b3 = bb[3]

    def _on_close(self) -> None:
        self.destroy()

def main() -> None:
    win = tk.Tk()
    dlg = Dlg(win)
    print(dlg.proto_ok, dlg.win_id, dlg.b0, dlg.b1, dlg.b2, dlg.b3)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s208_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 1 0 0 120 40"


def test_stage208_strict_does_not_rewrite_protocol_method() -> None:
    src = """
class Plain:
    def __init__(self) -> None:
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def protocol(self, name: str, cb_id: int) -> None:
        return

    def _on_close(self) -> None:
        return
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_proto.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage208_linux64_non_widget_protocol_untouched(tmp_path: Path) -> None:
    src = """
class Plain:
    saved: int

    def __init__(self) -> None:
        self.saved = 0
        self.protocol("WM_DELETE_WINDOW", 7)

    def protocol(self, name: str, cb_id: int) -> None:
        if name == "WM_DELETE_WINDOW":
            self.saved = cb_id

def main() -> None:
    p = Plain()
    print(p.saved)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s208_linux.py"
    elf = tmp_path / "s208_linux.elf"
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
