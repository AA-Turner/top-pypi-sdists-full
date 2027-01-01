"""Stage 120 tests: PIL line tuple coords, open(encoding='ascii'), empty [] in dict[str, Any]."""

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
def test_stage120_line_coords_ascii_open_empty_list_any_win64(tmp_path: Path) -> None:
    out_file = tmp_path / "ascii_out.txt"
    out_lit = str(out_file).replace("\\", "\\\\")
    out = _build_and_run(
        tmp_path,
        "s120_all",
        f"""
from typing import Any
from PIL import Image, ImageDraw

def make_err(msg: str) -> dict[str, Any]:
    return {{"items": [], "error": msg}}

def main() -> None:
    im: Image.Image = Image.new("RGBA", (6, 6), (0, 0, 0, 0))
    d: ImageDraw.ImageDraw = ImageDraw.Draw(im)
    d.line([(0, 2), (5, 2)], fill=(255, 0, 0, 255), width=1)
    mid: int = im.getpixel_packed(3, 2)

    with open("{out_lit}", "w", encoding="ascii", errors="replace") as f:
        f.write("ok\\n")
    with open("{out_lit}", "r", encoding="ascii") as rf:
        content: str = rf.read().strip()

    res: dict[str, Any] = make_err("timeout")
    items: Any = res["items"]
    err: str = res["error"]
    print((mid >> 24) & 255, (mid >> 16) & 255, content, isinstance(items, list), len(items), err)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert out == "255 255 ok True 0 timeout"


def test_stage120_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any
from PIL import Image, ImageDraw

def err(m: str) -> dict[str, Any]:
    return {"items": [], "error": m}

def main() -> None:
    im: Image.Image = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    d: ImageDraw.ImageDraw = ImageDraw.Draw(im)
    d.line([(0, 1), (3, 1)], fill=(1, 2, 3, 255), width=1)
    r: dict[str, Any] = err("x")
    print(im.width, len(r["items"]), r["error"])
"""
    py_path = tmp_path / "s120_l64.py"
    out_path = tmp_path / "s120_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s120_l64.py",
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
