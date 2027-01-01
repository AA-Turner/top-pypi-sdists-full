"""Stage 98 tests: str.is* classes, re.finditer, tkinter.ttk, PIL.ImageFont, reportlab PDF."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
    lib_paths: tuple[Path, ...] = (),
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
        lib_paths=lib_paths,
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
def test_stage98_str_classes_and_re_finditer_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s98_str_re",
        r"""
import re

def main() -> None:
    print(" \t\n".isspace(), "".isspace(), " a ".isspace())
    print("AbC".isalpha(), "Ab1".isalpha(), "".isalpha())
    print("Ab12".isalnum(), "Ab-1".isalnum(), "".isalnum())
    print("ABC1".isupper(), "123".isupper(), "".isupper(), "ABc".isupper())
    print("abc1".islower(), "123".islower(), "".islower(), "abC".islower())
    ms = re.finditer("[0-9]+", "a12b345c6")
    parts: list[str] = []
    for m in ms:
        parts.append(m.group(0) + "@" + str(m.start(0)))
    print(",".join(parts))

if __name__ == "__main__":
    main()
""",
    )
    lines = out.splitlines()
    assert lines[0] == "True False False"
    assert lines[1] == "True False False"
    assert lines[2] == "True False False"
    assert lines[3] == "True False False False"
    assert lines[4] == "True False False False"
    assert lines[5] == "12@1,345@4,6@8"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage98_ttk_imagefont_reportlab_pdf_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s98_libs",
        """
from tkinter import ttk
import ttkbootstrap as tb
from PIL import ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer

def main() -> None:
    nb = ttk.Notebook(None)
    pb = ttk.Progressbar(None, 100.0, 42.0)
    win = tb.Window("darkly", "Demo")
    win.title("Ready")

    fnt = ImageFont.truetype("arial.ttf", 20)
    box = fnt.getbbox("Hello")
    dflt = ImageFont.load_default()

    pdfmetrics.registerFont(TTFont("Arial", "arial.ttf"))
    c = colors.HexColor("#0F6CBD")
    lp = landscape(A4)
    st = ParagraphStyle("Body", "Helvetica", 11.0, 14.0, c)
    doc = SimpleDocTemplate("out.pdf", lp)
    story: list[Flowable] = [Paragraph("Hello PDF", st), Spacer(1.0, 8.0)]
    raw: bytes = doc.build(story)
    txt: str = raw.decode("ascii")

    print(
        nb.select(-1),
        int(pb.value),
        win.win_title,
        box[2],
        dflt.size,
        "Arial" in pdfmetrics.getRegisteredFontNames(),
    )
    print(txt.startswith("%PDF-1.4"), "Hello PDF" in txt, "%%EOF" in txt, lp[0] > lp[1])

if __name__ == "__main__":
    main()
""",
    )
    lines = out.splitlines()
    assert lines[0] == "0 42 Ready 60 12 True"
    assert lines[1] == "True True True True"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage98_compat_prune_unused_typing_and_broad_except(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "uses_unused_any.py").write_text(
        """
from typing import Any, Callable, Dict

def greet(name: str) -> str:
    try:
        import nonexistent_pdf_engine_s98 as eng
        return str(eng)
    except Exception:
        return "hi " + name
""",
        encoding="utf-8",
    )
    out = _build_and_run(
        tmp_path,
        "s98_compat",
        """
import uses_unused_any

def main() -> None:
    print(uses_unused_any.greet("world"))

if __name__ == "__main__":
    main()
""",
        compat=True,
        lib_paths=(lib_dir,),
    )
    assert out == "hi world"


def test_stage98_compat_still_rejects_used_typing_any(tmp_path: Path) -> None:
    """Strict mode keeps rejecting `typing.Any`; Stage 115 enables tagged `Any` in `--compat`."""
    src = """
from typing import Any

def f(x: Any) -> int:
    return 1
"""
    with pytest.raises(UnsupportedFeatureError, match="Any"):
        compile_to_asm(
            src,
            filename="used_any.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )
    _, emit_res = compile_to_asm(
        src,
        filename="used_any.py",
        target="win64",
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "f" in emit_res.asm


def test_stage98_linux64_cross_compile() -> None:
    src = """
import re
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate

def main() -> None:
    ms = re.finditer("[a-z]+", "12ab34cd")
    doc = SimpleDocTemplate("a.pdf")
    story: list[Flowable] = [Paragraph("ok")]
    data: bytes = doc.build(story)
    print("abc".isalpha(), "   ".isspace(), len(ms), len(data))
"""
    _, emit_res = compile_to_asm(
        src, filename="s98_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
