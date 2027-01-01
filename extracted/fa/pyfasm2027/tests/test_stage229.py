"""Stage 229 tests: `Canvas.create_image(image=...)` & `ttk.Radiobutton(int, IntVar)`."""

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
def test_stage229_create_image_and_radiobutton_intvar_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

def main() -> None:
    root = tk.Tk()
    cv = tk.Canvas(root, width=120, height=120)
    im = Image.new("RGBA", (8, 8), (10, 20, 30, 255))
    photo = ImageTk.PhotoImage(im)
    iid = cv.create_image(60, 60, image=photo)
    sv = tk.IntVar(value=100)
    rb = ttk.Radiobutton(root, text="500k", value=500, variable=sv)
    rb.invoke()
    print(iid, sv.get(), rb.value)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s229_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 500 500"


def test_stage229_strict_rejects_intvar_for_radiobutton_variable() -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    _rb = ttk.Radiobutton(r, text="X", value=1, variable=tk.IntVar(value=0))

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage229_linux64_create_image_and_radiobutton_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    cv = tk.Canvas(r, width=64, height=64)
    _i = cv.create_image(32, 32, image="ignored")
    v = tk.IntVar(value=1)
    rb = ttk.Radiobutton(r, text="2", value=2, variable=v)
    rb.invoke()
    print(v.get())

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s229_linux64.py"
    elf = tmp_path / "s229_linux64"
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
