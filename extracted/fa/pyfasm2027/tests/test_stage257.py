"""Stage 257 tests: Toplevel modal layout, ScrollableFrame bounds, ImageDraw.text ops,
and UTF-8 safe str slicing (Win64 E2E + Linux64 cross-compile).
"""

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
def test_stage257_utf8_slice_toplevel_scroll_and_imagedraw_text_win64(
    tmp_path: Path,
) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont


def main() -> None:
    # 1. UTF-8 safe string slicing (must not split 2-byte Cyrillic codepoints)
    s1: str = "Ірина Майорова"
    s2: str = "Иван Степанов"
    print(s1[:18], "|", s2[:18])

    # 2. ImageDraw.text records text_ops and Image.resize scales them
    im = Image.new("RGBA", (200, 80), (255, 255, 255, 255))
    dr = ImageDraw.Draw(im)
    f = ImageFont.truetype("cambria.ttc", 20)
    dr.text((16, 12), "x^2", fill=(15, 23, 42, 255), font=f)
    im2 = im.resize((100, 40), Image.Resampling.LANCZOS)
    op0 = im2.text_ops[0]
    print(len(im.text_ops), len(im2.text_ops), op0[0], op0[1], op0[7])

    # 3. Toplevel geometry / minsize / widget_kind / overrideredirect
    root = ctk.CTk()
    root.geometry("800x600")
    dlg = tk.Toplevel(root)
    dlg.title("Eq")
    dlg.geometry("500x360")
    dlg.minsize(520, 320)
    tl_w = dlg.req_w
    tl_h = dlg.req_h
    print(dlg.widget_kind, tl_w, tl_h, 1 if dlg.overrideredirect else 0)
    dlg.wm_overrideredirect(True)
    print(1 if dlg.overrideredirect else 0)

    # 4. CTkScrollableFrame keeps meas_h bounded even with 20 packed cards
    sf = ctk.CTkScrollableFrame(root, width=260, height=180)
    sf.pack(fill="both", expand=True)
    i: int = 0
    while i < 20:
        lbl = ttk.Label(sf, text="Row " + str(i))
        lbl.pack(fill="x", pady=6)
        i += 1
    ctk._measure_tree(root)
    print(sf.meas_h <= 200)

    # 5. Label.configure(image=None, clear_image=True)
    lbl_p = ttk.Label(root, text="init")
    lbl_p.config(clear_image=True, text="ok")
    print(lbl_p.text, 1 if lbl_p.image is None else 0)


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s257_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "Ірина Майорова | Иван Степанов"
    assert lines[1] == "1 1 8 6 10"
    assert lines[2] == "toplevel 520 360 0"
    assert lines[3] == "1"
    assert lines[4] == "True"
    assert lines[5] == "ok 1"


def test_stage257_utf8_slice_and_imagedraw_text_linux64() -> None:
    src = """
from PIL import Image, ImageDraw, ImageFont

def main() -> None:
    s: str = "Ірина Майорова"
    im = Image.new("RGBA", (100, 40), (255, 255, 255, 255))
    dr = ImageDraw.Draw(im)
    dr.text((10, 8), s[:18], fill=(0, 0, 0, 255), font=ImageFont.load_default(14))
    print(len(im.text_ops))
"""
    _ir, emitted = compile_to_asm(
        src,
        filename="s257_linux64.py",
        target="linux64",
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "_rt_str_len_cp" in emitted.asm and ".utf8_path:" in emitted.asm

    gui_src = """
import customtkinter as ctk
def main() -> None:
    root = ctk.CTk()
    root.mainloop()
"""
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(
            gui_src,
            filename="s257_gui_linux64.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=True,
        )
