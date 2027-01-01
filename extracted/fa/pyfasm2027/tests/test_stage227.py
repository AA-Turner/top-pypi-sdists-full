"""Stage 227 tests: `PIL.Image.thumbnail` & classic Tk `tk.Button` kwargs."""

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
def test_stage227_image_thumbnail_and_tk_button_kwargs_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from PIL import Image

def main() -> None:
    im = Image.new("RGBA", (200, 100), (255, 0, 0, 255))
    im.thumbnail((80, 60), Image.Resampling.LANCZOS)
    root = tk.Tk()
    b = tk.Button(
        root,
        text="X",
        bg="#f1f5f9",
        fg="#334155",
        activebackground="#e2e8f0",
        relief=tk.FLAT,
        bd=0,
        padx=5,
        pady=1,
    )
    print(im.width, im.height, b.fg_color[0], b.text_color[0], b.hover_color[0])

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s227_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "80 40 #f1f5f9 #334155 #e2e8f0"


def test_stage227_strict_rejects_bad_thumbnail_arg() -> None:
    src = """
from PIL import Image

def main() -> None:
    im = Image.new("RGBA", (10, 10))
    im.thumbnail("bad")

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage227_linux64_image_thumbnail_cross_compile(tmp_path: Path) -> None:
    src = """
from PIL import Image

def main() -> None:
    im = Image.new("RGBA", (120, 60))
    im.thumbnail((60, 60), Image.Resampling.LANCZOS)
    print(im.width, im.height)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s227_linux64.py"
    elf = tmp_path / "s227_linux64"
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
    assert res.assemble_result.output_path.exists()
