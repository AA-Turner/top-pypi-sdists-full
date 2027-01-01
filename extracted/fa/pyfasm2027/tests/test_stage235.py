"""Stage 235 tests: `CTkBaseClass.image` and `image=` on `Button`, `Menubutton`, `Label`."""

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
def test_stage235_widget_image_field_and_kwargs_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from typing import Any
from PIL import Image, ImageTk

def main() -> None:
    root = tk.Tk()
    im = Image.new("RGBA", (16, 12), (255, 0, 0, 255))
    ph = ImageTk.PhotoImage(im)
    kw: dict[str, Any] = {"image": ph}
    b = ttk.Button(root, text="Go", image=ph)
    b.image = kw["image"]
    mb = ttk.Menubutton(root, text="Menu", image=ph)
    lbl = tk.Label(root, text="Pic", image=ph)
    ok = (b.image is not None) and (mb.image is not None) and (lbl.image is not None)
    print(ok, b.text, mb.text, lbl.text)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s235_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "True Go Menu Pic"


def test_stage235_strict_rejects_str_for_widget_image() -> None:
    src = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    r = tk.Tk()
    b = ttk.Button(r, text="X")
    b.image = "not_a_photo"

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage235_linux64_widget_image_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

def main() -> None:
    r = tk.Tk()
    ph = ImageTk.PhotoImage(Image.new("RGBA", (8, 8)))
    b = ttk.Button(r, text="OK", image=ph)
    b.image = ph
    _l = tk.Label(r, text="L", image=ph)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s235_linux64.py"
    elf = tmp_path / "s235_linux64"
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
