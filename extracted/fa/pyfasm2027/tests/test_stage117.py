"""Stage 117 tests: PIL.Image.frombuffer, ImageDraw RGBA+RGB, tk.Misc, compat except markers."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
) -> str:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage117_pil_frombuffer_imagedraw_rgba_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s117_pil",
        """
import requests
import tkinter as tk
from PIL import Image, ImageDraw

def accept_misc(m: tk.Misc | None = None) -> int:
    return 0 if m is None else 1

def main() -> None:
    # BGRA top-down
    bgra: bytes = b"\\x10\\x20\\x30\\xfe\\x40\\x50\\x60\\xff"
    im_bgra: Image.Image = Image.frombuffer("RGBA", (2, 1), bgra, "raw", "BGRA", 0, 1)
    p0: int = im_bgra.getpixel_packed(0, 0)
    p1: int = im_bgra.getpixel_packed(1, 0)

    # RGB bottom-up with padded stride=8
    rgb_pad: bytes = (
        b"\\x01\\x02\\x03\\x00\\x00\\x00\\x00\\x00"
        b"\\xaa\\xbb\\xcc\\x00\\x00\\x00\\x00\\x00"
    )
    im_rgb: Image.Image = Image.frombuffer("RGBA", (1, 2), rgb_pad, "raw", "RGB", 8, -1)
    r_top: int = im_rgb.getpixel_packed(0, 0)
    r_bot: int = im_rgb.getpixel_packed(0, 1)

    # Grayscale L
    im_l: Image.Image = Image.frombuffer("RGBA", (2, 1), b"\\x00\\x7f", "raw", "L", 0, 1)
    lp: int = im_l.getpixel_packed(1, 0)

    # ImageDraw accepts BOTH RGB 3-tuple (widened to alpha=255) and RGBA 4-tuple (real alpha)
    canvas: Image.Image = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    d: ImageDraw.ImageDraw = ImageDraw.Draw(canvas)
    d.rounded_rectangle([0.0, 0.0, 3.0, 3.0], radius=1.0, fill=(255, 0, 0), outline=None, width=0)
    d.rectangle([1.0, 1.0, 2.0, 2.0], fill=(0, 0, 255, 128), outline=None, width=0)
    c_corner: int = canvas.getpixel_packed(0, 0)
    c_mid: int = canvas.getpixel_packed(1, 1)

    caught: bool = False
    try:
        raise OSError("timeout")
    except requests.exceptions.Timeout:
        caught = True
    except requests.exceptions.RequestException:
        caught = False

    print(
        (p0 >> 24) & 255, (p0 >> 16) & 255, (p0 >> 8) & 255, p0 & 255,
        (p1 >> 16) & 255, (p1 >> 8) & 255, p1 & 255,
    )
    print(
        (r_top >> 16) & 255, (r_top >> 8) & 255, r_top & 255,
        (r_bot >> 16) & 255, (r_bot >> 8) & 255, r_bot & 255,
        (lp >> 16) & 255, lp & 255,
    )
    print(
        (c_corner >> 24) & 255, (c_corner >> 16) & 255,
        (c_mid >> 16) & 255, c_mid & 255,
        caught,
        accept_misc(None),
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "254 48 32 16 96 80 64"
    assert lines[1] == "170 187 204 1 2 3 127 127"
    assert lines[2] == "255 255 127 128 True 0"


def test_stage117_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from PIL import Image, ImageDraw

def main() -> None:
    im: Image.Image = Image.frombuffer("RGBA", (1, 1), b"\\x01\\x02\\x03\\xff", "raw", "BGRA", 0, 1)
    d: ImageDraw.ImageDraw = ImageDraw.Draw(im)
    d.rectangle([0.0, 0.0, 0.0, 0.0], fill=(10, 20, 30, 128))
    print(im.width)
"""
    py_path = tmp_path / "s117_l64.py"
    out_path = tmp_path / "s117_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s117_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
    if HAS_WIN64_FASM:
        res = build_file(
            py_path,
            out_path,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
        assert res.assemble_result.output_path.stat().st_size > 0
