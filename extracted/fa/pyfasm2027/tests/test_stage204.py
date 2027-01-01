"""Stage 204 tests: scoped `_compat_parse_float` rewrite & `CTkBaseClass.config()`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file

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
def test_stage204_float_scope_pil_line_and_label_config_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw

def str_user() -> float:
    i: str = "2.5"
    return float(i)

def int_user() -> float:
    i: int = 3
    return float(i)

def main() -> None:
    img = Image.new("RGBA", (10, 10), (0, 0, 0, 255))
    dr = ImageDraw.Draw(img)
    dr.line([0.0, 0.0, 5.0, 5.0], fill=(255, 0, 0, 255), width=1)
    win = tk.Tk()
    lbl = ttk.Label(win, text="init")
    lbl.config(text="updated", foreground="#ef4444", background="#112233")
    print(int(str_user() * 2), int(int_user()), lbl.text, lbl.text_color[0], lbl.fg_color[0])

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s204_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "5 3 updated #ef4444 #112233"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage204_strict_float_int_and_pil_line(tmp_path: Path) -> None:
    src = """
from PIL import Image, ImageDraw

def main() -> None:
    i: int = 7
    img = Image.new("RGBA", (6, 6), (0, 0, 0, 255))
    dr = ImageDraw.Draw(img)
    dr.line([0.0, 0.0, 4.0, 4.0], fill=(255, 255, 255, 255), width=1)
    print(int(float(i)), img.width)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s204_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "7 6"


def test_stage204_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def s_fn() -> float:
    i: str = "1.5"
    return float(i)

def i_fn() -> float:
    i: int = 4
    return float(i)

def main() -> None:
    print(int(s_fn() + i_fn()))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s204_linux.py"
    elf = tmp_path / "s204_linux.elf"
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
