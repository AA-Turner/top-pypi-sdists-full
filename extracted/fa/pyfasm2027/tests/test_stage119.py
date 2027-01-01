"""Stage 119 tests: dict.get(Optional), requests params dict[str, Any], PIL wrapper fill=int."""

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
    compat: bool = True,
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
def test_stage119_pil_wrapper_dict_get_opt_and_requests_params_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s119_all",
        """
import requests
from PIL import Image, ImageDraw

def draw_rounded_rect(
    draw: ImageDraw.ImageDraw,
    bounds: tuple[float, float, float, float],
    radius: float,
    fill,
    outline=None,
    width: int = 1,
) -> None:
    x0, y0, x1, y1 = bounds
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill, outline=outline, width=width)

def main() -> None:
    rgba_im: Image.Image = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    d1: ImageDraw.ImageDraw = ImageDraw.Draw(rgba_im)
    draw_rounded_rect(d1, (0.0, 0.0, 3.0, 3.0), radius=1.0, fill=(10, 20, 30, 80))

    mask: Image.Image = Image.new("L", (4, 4), 0)
    d2: ImageDraw.ImageDraw = ImageDraw.Draw(mask)
    draw_rounded_rect(d2, (0.0, 0.0, 3.0, 3.0), radius=1.0, fill=255)
    rgba_im.putalpha(mask)
    px: int = rgba_im.getpixel_packed(1, 1)

    cats: dict[str, int] = {"math": 1, "text": 5}
    m1: dict[str, str] = {"cat": "math"}
    m2: dict[str, str] = {"cat": "other"}
    m3: dict[str, str] = {"none": "x"}
    c1: int = cats.get(m1.get("cat"), 0)
    c2: int = cats.get(m2.get("cat"), 9)
    c3: int = cats.get(m3.get("cat"), 7)
    o1: str | None = m1.get("cat")
    c4: int | None = cats.get(o1)
    c5: int | None = cats.get(m3.get("cat"))

    # Compile-only check (no live HTTP request!)
    params = {"site": "stackoverflow", "page": 2, "skip": None}
    if c1 < 0:
        sess: requests.Session = requests.Session()
        resp = sess.get("https://example.invalid/api", params=params, timeout=5)
        print(resp.status_code)

    print((px >> 24) & 255, (px >> 16) & 255, c1, c2, c3, c4, c5 is None)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert out == "255 3 1 9 7 1 True"


def test_stage119_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    cats: dict[str, int] = {"a": 3}
    meta: dict[str, str] = {"cat": "a"}
    print(cats.get(meta.get("cat"), 0))
"""
    py_path = tmp_path / "s119_l64.py"
    out_path = tmp_path / "s119_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s119_l64.py",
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
