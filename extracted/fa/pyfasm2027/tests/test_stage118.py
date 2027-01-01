"""Stage 118 tests: PIL filter/alpha_composite/putalpha, mixed dict->Any, sorted(tuple)."""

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
def test_stage118_pil_filter_dict_any_tuple_sort_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s118_all",
        """
from PIL import Image, ImageFilter

def main() -> None:
    # 1. GaussianBlur spreads center alpha to neighboring pixel
    base: Image.Image = Image.new("RGBA", (5, 5), (0, 0, 0, 0))
    base.putpixel_packed(2, 2, Image.pack_rgba(255, 0, 0, 255))
    blurred: Image.Image = base.filter(ImageFilter.GaussianBlur(radius=1))
    b_mid_a: int = (blurred.getpixel_packed(2, 2) >> 24) & 255
    b_nbr_a: int = (blurred.getpixel_packed(1, 2) >> 24) & 255

    # 2. alpha_composite Porter-Duff source-over
    dst: Image.Image = Image.new("RGBA", (2, 2), (255, 0, 0, 255))
    src_im: Image.Image = Image.new("RGBA", (2, 2), (0, 0, 255, 128))
    dst.alpha_composite(src_im)
    cp: int = dst.getpixel_packed(0, 0)

    # 3. putalpha from L mask
    mask: Image.Image = Image.new("L", (2, 2), 90)
    dst.putalpha(mask)
    pa: int = (dst.getpixel_packed(0, 0) >> 24) & 255

    # 4. Heterogeneous unannotated dict literal widens to dict[str, Any]
    site: str = "stackoverflow"
    page: int = 2
    params = {"site": site, "page": page, "order": "desc"}
    s_site: str = params["site"]
    n_page: int = params["page"]

    # 5. sorted() on dict[str, dict[str, str]].items() and list[tuple[int, str]]
    meta: dict[str, dict[str, str]] = {
        "SUM": {"cat": "math"},
        "ABS": {"cat": "math"},
        "LEN": {"cat": "text"},
    }
    asc = sorted(meta.items())
    desc = sorted(meta.items(), reverse=True)
    nums: list[tuple[int, str]] = [(3, "c"), (1, "a"), (2, "b")]
    n_asc = sorted(nums)

    print(b_mid_a > 0, b_nbr_a > 0, b_mid_a < 255, (cp >> 16) & 255, cp & 255, pa)
    print(s_site, n_page, len(params))
    print(asc[0][0], asc[1][0], asc[2][0], desc[0][0], n_asc[0][0], n_asc[2][1])

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "True True True 127 128 90"
    assert lines[1] == "stackoverflow 2 3"
    assert lines[2] == "ABS LEN SUM SUM 1 c"


def test_stage118_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from PIL import Image, ImageFilter

def main() -> None:
    im: Image.Image = Image.new("RGBA", (3, 3), (255, 0, 0, 255))
    bl: Image.Image = im.filter(ImageFilter.GaussianBlur(radius=1))
    d = {"k": "v", "n": 4}
    pairs: list[tuple[int, str]] = [(2, "b"), (1, "a")]
    sp = sorted(pairs)
    print(bl.width, d["k"], d["n"], sp[0][0])
"""
    py_path = tmp_path / "s118_l64.py"
    out_path = tmp_path / "s118_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s118_l64.py",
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
