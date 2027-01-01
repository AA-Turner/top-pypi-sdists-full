"""Stage 251 tests: Tk cavity `pack`, `ttk.Notebook`/`Panedwindow`, and `PhotoImage` icon render."""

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


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage251_pack_cavity_notebook_paned_and_icons_win64(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk
from tkinter import ttk
from PIL import Image, ImageTk
from pygame._core import Surface

def main() -> None:
    root = ctk.CTk()
    root.abs_x = 0
    root.abs_y = 0
    root.abs_w = 800
    root.abs_h = 600

    top = ttk.Frame(root, height=60)
    top.pack(side="top", fill="x")

    bot = ttk.Frame(root, height=30)
    bot.pack(side="bottom", fill="x")

    nb = ttk.Notebook(top)
    nb.pack(fill="both", expand=True)
    t1 = ttk.Frame(nb)
    t2 = ttk.Frame(nb)
    nb.add(t1, text="Home")
    nb.add(t2, text="View")

    im = Image.new("RGBA", (16, 16), (255, 128, 0, 255))
    ph = ImageTk.PhotoImage(im)
    b1 = ttk.Button(t1, text="Save", image=ph, compound="left")
    b1.pack(side="left", padx=(2, 2))
    b2 = ttk.Button(t1, text="", image=ph)
    b2.pack(side="left", padx=(2, 2))
    sep = ttk.Separator(t1, orient="vertical")
    sep.pack(side="left", fill="y", padx=(3, 3))
    b_hidden = ttk.Button(t2, text="Hidden")
    b_hidden.pack(side="left")

    pw = ttk.Panedwindow(root, orient="horizontal")
    pw.pack(fill="both", expand=True)
    left_p = ttk.Frame(pw, width=200)
    right_p = ttk.Frame(pw)
    pw.add(left_p, weight=0)
    pw.add(right_p, weight=1)

    ctk._measure_tree(root)
    ctk._layout_children(root)

    print("TOP", top.abs_x, top.abs_y, top.abs_w, top.abs_h)
    print("BOT", bot.abs_x, bot.abs_y, bot.abs_w, bot.abs_h)
    print("PW", pw.abs_x, pw.abs_y, pw.abs_w, pw.abs_h)
    print("LEFT", left_p.abs_x, left_p.abs_y, left_p.abs_w, left_p.abs_h)
    print("RIGHT", right_p.abs_x, right_p.abs_y, right_p.abs_w, right_p.abs_h)
    print("BTN_ROW", b1.abs_x < b2.abs_x, b2.abs_x < sep.abs_x, b2.meas_w >= 26, sep.abs_w == 2)
    print("TAB", nb.seg_value, nb.select(1), nb.seg_value)

    hit_active = ctk._hit_interactive(nb, b1.abs_x + 2, b1.abs_y + 2)
    print("HIT_INACTIVE_TAB", hit_active is None)

    canvas = Surface(800, 600)
    canvas.fill_rgb((0, 0, 0))
    nb.select(0)
    ctk._layout_children(root)
    ctk._render_node(canvas, root, "dark", False)
    px = canvas.get_at(b2.abs_x + b2.abs_w // 2, b2.abs_y + b2.abs_h // 2)
    print("ICON_PX", px[0] > 200, px[1] > 100, px[2] < 40)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s251_layout.py"
    exe_path = tmp_path / "s251_layout.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "TOP 0 0 800 80",
        "BOT 0 570 800 30",
        "PW 0 80 800 490",
        "LEFT 0 80 200 490",
        "RIGHT 200 80 600 490",
        "BTN_ROW True True True True",
        "TAB Home 1 View",
        "HIT_INACTIVE_TAB True",
        "ICON_PX True True True",
    ]


def test_stage251_linux64_rejects_win32_customtkinter() -> None:
    src = """
import customtkinter as ctk
from tkinter import ttk

def main() -> None:
    root = ctk.CTk()
    root.abs_w = 640
    root.abs_h = 480
    nb = ttk.Notebook(root)
    nb.pack(side="top", fill="x")
    nb.meas_h = 80
    ctk._layout_children(root)
    print(nb.abs_h)
"""
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(
            src,
            filename="s251_l64.py",
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )
