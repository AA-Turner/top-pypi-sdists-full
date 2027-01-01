"""Stage 122 tests: real PNG/ICO PIL.Image.save(Path), Path.stat(), dynamic f-string specs."""

from __future__ import annotations

import os
import struct
import subprocess
import zlib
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
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage122_pil_save_png_ico_and_path_stat_win64(tmp_path: Path) -> None:
    png_out = (tmp_path / "icon.png").as_posix()
    ico_out = (tmp_path / "icon.ico").as_posix()
    out = _build_and_run(
        tmp_path,
        "s122_pil",
        f"""
from pathlib import Path
from PIL import Image, ImageDraw

def main() -> None:
    im16: Image.Image = Image.new("RGBA", (16, 16), (10, 20, 30, 255))
    d: ImageDraw.ImageDraw = ImageDraw.Draw(im16)
    d.rectangle([2.0, 2.0, 13.0, 13.0], fill=(200, 100, 50, 255))
    im8: Image.Image = im16.resize((8, 8), Image.Resampling.LANCZOS)

    png_p: Path = Path("{png_out}")
    ico_p: Path = Path("{ico_out}")
    im16.save(png_p, "PNG", optimize=True)
    im16.save(ico_p, format="ICO", append_images=[im8], sizes=[(16, 16), (8, 8)])
    print(png_p.stat().st_size, ico_p.stat().st_size, f"{{ico_p.stat().st_size:,}}")

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    png_b = (tmp_path / "icon.png").read_bytes()
    ico_b = (tmp_path / "icon.ico").read_bytes()
    assert out == f"{len(png_b)} {len(ico_b)} {len(ico_b):,}"

    assert png_b[:8] == b"\x89PNG\r\n\x1a\n"
    assert png_b[12:16] == b"IHDR"
    assert struct.unpack(">IIBB", png_b[16:26]) == (16, 16, 8, 6)
    pos = 8
    raw_idat = b""
    while pos < len(png_b):
        ln = struct.unpack(">I", png_b[pos : pos + 4])[0]
        ct = png_b[pos + 4 : pos + 8]
        pl = png_b[pos + 8 : pos + 8 + ln]
        crc_got = struct.unpack(">I", png_b[pos + 8 + ln : pos + 12 + ln])[0]
        assert crc_got == (zlib.crc32(ct + pl) & 0xFFFFFFFF)
        if ct == b"IDAT":
            raw_idat = zlib.decompress(pl)
        pos += 12 + ln
    assert len(raw_idat) == 16 * (1 + 16 * 4)
    # Corner (0, 0) filter=0 then RGBA (10, 20, 30, 255)
    assert raw_idat[:5] == bytes([0, 10, 20, 30, 255])

    assert struct.unpack("<HHH", ico_b[:6]) == (0, 1, 2)
    sizes_seen: list[tuple[int, int]] = []
    for idx in range(2):
        w, h, _cc, _r, planes, bpp, sz, off = struct.unpack(
            "<BBBBHHII", ico_b[6 + idx * 16 : 22 + idx * 16]
        )
        assert planes == 1
        assert bpp == 32
        sizes_seen.append((w, h))
        assert ico_b[off : off + 8] == b"\x89PNG\r\n\x1a\n"
        assert sz > 32
    assert sizes_seen == [(16, 16), (8, 8)]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage122_fstring_comma_and_dynamic_prec_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s122_fmt",
        """
def fmt_pct(x: float, dec: int) -> str:
    return f"{x:,.{dec}f}%"

def main() -> None:
    n: int = 1234567
    neg: float = -1234567.89
    print(f"{n:,d}")
    print(f"{1234567.89:,.2f}")
    print(f"{neg:,.1f}")
    print(fmt_pct(1234.5, 2))
    print(f"{9876.54321:.{3}f}")
    print(f"{42:,.0f}")

if __name__ == "__main__":
    main()
""",
        compat=False,
    )
    assert out.splitlines() == [
        "1,234,567",
        "1,234,567.89",
        "-1,234,567.9",
        "1,234.50%",
        "9876.543",
        "42",
    ]


def test_stage122_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from pathlib import Path
from PIL import Image

def fmt_dyn(v: float, d: int) -> str:
    return f"{v:,.{d}f}"

def main() -> None:
    im: Image.Image = Image.new("RGBA", (4, 4), (1, 2, 3, 255))
    p: Path = Path("out.png")
    im.save(p, "PNG", optimize=True)
    print(fmt_dyn(1234.5, 1), p.stat().st_size)
"""
    py_path = tmp_path / "s122_l64.py"
    out_path = tmp_path / "s122_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s122_l64.py",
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
