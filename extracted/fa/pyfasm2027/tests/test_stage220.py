"""Stage 220 tests: `PIL.ImageTk.PhotoImage(..., master=...)` & typed widget `cap_fields`."""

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
def test_stage220_photoimage_master_and_helper_widget_cap_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

class Dlg(tk.Toplevel):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self._img_ref = None
        self._build_ui()
        self._dispatch_cb(1, "0")

    def _build_ui(self) -> None:
        canvas = tk.Canvas(self, width=100, height=50, highlightthickness=0)
        inner = ttk.Frame(canvas)
        canvas.create_window((0, 0), window=inner, anchor=tk.NW)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        im = Image.new("RGBA", (24, 16), (255, 255, 255, 255))
        self._img_ref = ImageTk.PhotoImage(im, master=self)

def main() -> None:
    win = tk.Tk()
    dlg = Dlg(win)
    w = dlg._img_ref.width if dlg._img_ref is not None else 0
    h = dlg._img_ref.height if dlg._img_ref is not None else 0
    print(w, h)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s220_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "24 16"


def test_stage220_strict_rejects_unknown_photoimage_kwarg() -> None:
    src = """
from PIL import ImageTk

def main() -> None:
    ImageTk.PhotoImage(bogus=1)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_pi_kw.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage220_linux64_imagetk_cross_compile(tmp_path: Path) -> None:
    src = """
from PIL import Image, ImageTk

def main() -> None:
    im = Image.new("RGB", (8, 8), (0, 0, 0))
    p = ImageTk.PhotoImage(im)
    print(p.width)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s220_linux.py"
    elf = tmp_path / "s220_linux.elf"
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
