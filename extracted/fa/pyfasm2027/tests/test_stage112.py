"""Stage 112 tests: urlretrieve, urllib.error, os.path.relpath, PIL.Image, np.nan/linalg."""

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
def test_stage112_urllib_relpath_pil_and_numpy_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s112_all",
        """
import math
import os
import numpy as np
import urllib.error
import urllib.request
from PIL import Image

def main() -> None:
    rp1: str = os.path.relpath("C:/a/b/c.txt", "C:/a/d")
    rp2: str = os.path.relpath("C:/a/b", "C:/a/b")
    ue: urllib.error.URLError = urllib.error.URLError("offline")
    he: urllib.error.HTTPError = urllib.error.HTTPError("https://x", 404, "Not Found")
    if len(ue.reason) < 0:
        res = urllib.request.urlretrieve("https://x", "out.bin")
        print(res[0])
    img: Image.Image = Image.Image("RGBA", 2, 1, 0)
    img.putpixel_packed(0, 0, Image.pack_rgba(255, 0, 0, 255))
    img.putpixel_packed(1, 0, Image.pack_rgba(0, 0, 255, 255))
    flipped: Image.Image = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    rot90: Image.Image = img.transpose(Image.Transpose.ROTATE_90)
    r_ch: Image.Image = Image.Image("L", 1, 1, Image.pack_rgba(12, 0, 0, 255))
    g_ch: Image.Image = Image.Image("L", 1, 1, Image.pack_rgba(0, 34, 0, 255))
    b_ch: Image.Image = Image.Image("L", 1, 1, Image.pack_rgba(0, 0, 56, 255))
    merged: Image.Image = Image.merge("RGB", (r_ch, g_ch, b_ch))
    mp: int = merged.getpixel_packed(0, 0)
    vec: np.NdArray = np.zeros(2)
    vec.set(0, 3.0)
    vec.set(1, 4.0)
    nrm: float = np.linalg.norm_handle(vec.handle)
    print(rp1, rp2, ue.reason, he.code)
    print(
        (flipped.getpixel_packed(0, 0) & 255),
        rot90.width,
        rot90.height,
        (mp >> 16) & 255,
        (mp >> 8) & 255,
        mp & 255,
    )
    print(math.isnan(np.nan), math.isinf(np.inf), nrm)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "../b/c.txt . offline 404"
    assert lines[1] == "255 1 2 12 34 56"
    assert lines[2] == "True True 5.0"


def test_stage112_linux64_cross_compile() -> None:
    src = """
import math
import os
import numpy as np
import urllib.error
import urllib.request
from PIL import Image

def main() -> None:
    rp: str = os.path.relpath("/a/b/c", "/a")
    he: urllib.error.HTTPError = urllib.error.HTTPError("http://x", 500, "err")
    if len(he.url) < 0:
        r = urllib.request.urlretrieve("http://x", "f")
        print(r[0])
    img: Image.Image = Image.Image("RGBA", 2, 2, 0).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    print(rp, he.code, img.width, math.isnan(np.nan), np.linalg.is_empty_handle(0))
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s112_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
