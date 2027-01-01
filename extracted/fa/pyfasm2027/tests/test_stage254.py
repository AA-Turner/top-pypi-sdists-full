"""Stage 254 tests: CTk.geometry/minsize, value-preserving `or`, DYN_OBJ `__str__`,
CTkEntry placeholder_text, Canvas.create_window, and docx CT_P/CT_Tbl element wrapping.
"""

from __future__ import annotations

import os
import subprocess
import zipfile
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _make_sample_docx(path: Path) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument'
            '.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/officeDocument" '
            'Target="word/document.xml"/>'
            "</Relationships>",
        )
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body>"
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
            "<w:r><w:t>Hello Word Viewer</w:t></w:r></w:p>"
            '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>CellA</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
            "</w:body></w:document>",
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage254_so_docx_xlsx_fixes_win64(tmp_path: Path) -> None:
    docx_path = tmp_path / "sample.docx"
    _make_sample_docx(docx_path)
    docx_lit = str(docx_path).replace("\\", "\\\\")

    src = f"""
from pathlib import Path
from typing import Any
import customtkinter as ctk
import docx
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph
import tkinter as tk
from pygame._core import Surface

class CustomStr:
    label: str
    def __init__(self, label: str) -> None:
        self.label = label
    def __str__(self) -> str:
        return "CUSTOM:" + self.label

def to_text(x: str | Path | None) -> str:
    return str(x) if x else "NONE"

def any_to_text(x: Any) -> str:
    return str(x)

def main() -> None:
    # 1. CTk.geometry + minsize + center_window pattern
    root = ctk.CTk()
    root.geometry("1420x900")
    root.minsize(1120, 740)
    w0 = root.winfo_width()
    h0 = root.winfo_height()
    root.geometry(f"{{w0}}x{{h0}}+250+90")
    print("GEOM", root.win_w, root.win_h, root.winfo_width(), root.winfo_height())

    root.geometry("500x400")
    print("MIN_CLAMP", root.win_w, root.win_h)

    # 2. Value-preserving `or` in --compat (int, float, Any) with short-circuit
    calls: list[int] = [0]
    def side() -> int:
        calls[0] = calls[0] + 1
        return 99

    v_i: int = 2
    v_z: int = 0
    v_f: float = 3.5
    v_fz: float = 0.0
    v_a: Any = 11
    v_az: Any = 0
    print("OR_INT", v_i or side(), v_z or 7, calls[0])
    print("OR_FLT", v_f or 1.5, v_fz or 2.25)
    print("OR_ANY", v_a or 1, v_az or 5)

    # 3. DYN_OBJ __str__ dispatch (Path union + user class boxed as Any)
    p = Path("{docx_lit}")
    cs = CustomStr("ok")
    print("DYN_PATH", to_text(p).endswith("sample.docx"))
    print("DYN_USER", any_to_text(cs))

    # 4. CTkEntry placeholder_text rendered on empty unfocused entry
    entry = ctk.CTkEntry(
        root,
        width=260,
        height=32,
        fg_color=("#1E293B", "#1E293B"),
        border_color=("#334155", "#334155"),
        placeholder_text="Search Stack Overflow...",
        placeholder_text_color=("#94A3B8", "#94A3B8"),
    )
    entry.place(x=10, y=10, width=260, height=32)
    root.abs_w = 300
    root.abs_h = 80
    ctk._measure_tree(root)
    ctk._layout_children(root)
    surf = Surface(300, 80)
    surf.fill_rgb((15, 23, 42))
    ctk._render_node(surf, entry, "dark", False)
    bright_px = 0
    py = 14
    while py < 38:
        px = 18
        while px < 220:
            c = surf.get_at(px, py)
            if c[0] > 70 and c[1] > 80 and c[2] > 95:
                bright_px += 1
            px += 1
        py += 1
    print("PH_RENDER", entry.placeholder_text, bright_px > 20)

    # 5. Canvas.create_window places child window
    cv = tk.Canvas(root, width=200, height=40)
    inner = tk.Frame(cv)
    cv.create_window((12, 6), inner, "nw")
    print("CV_WIN", inner.layout_kind, inner.place_x, inner.place_y)

    # 6. docx CT_P/CT_Tbl wrapping + DocxParagraph/DocxTable _init_from_element
    d = docx.Document("{docx_lit}")
    got_p = 0
    got_t = 0
    p_style = ""
    p_text = ""
    t_cell = ""
    for ch in d.element.body.iterchildren():
        if isinstance(ch, CT_P):
            dp = DocxParagraph(ch, d)
            got_p += 1
            if dp.style is not None:
                p_style = dp.style.name
            p_text = dp.text
        elif isinstance(ch, CT_Tbl):
            dt = DocxTable(ch, d)
            got_t += 1
            t_cell = dt.cell(0, 0).text
    print("DOCX", got_p, got_t, p_style, p_text, t_cell)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s254_all.py"
    exe_path = tmp_path / "s254_all.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "GEOM 1420 900 1420 900",
        "MIN_CLAMP 1120 740",
        "OR_INT 2 7 0",
        "OR_FLT 3.5 2.25",
        "OR_ANY 11 5",
        "DYN_PATH True",
        "DYN_USER CUSTOM:ok",
        "PH_RENDER Search Stack Overflow... True",
        "CV_WIN place 12 6",
        "DOCX 1 1 Heading 1 Hello Word Viewer CellA",
    ]


def test_stage254_linux64_dyn_str_or_and_ctk_reject() -> None:
    src = """
from typing import Any
from pathlib import Path

def show(x: str | Path | None) -> str:
    return str(x) if x else "NONE"

def main() -> None:
    a: int = 2
    b: Any = 11
    print(a or 1, b or 1, show(Path("demo.docx")))

if __name__ == "__main__":
    main()
"""
    _ir, emit_res = compile_to_asm(
        src, filename="s254_linux.py", target="linux64", sdk_path=SDK_DIR, compat=True
    )
    assert "_rt_dyn_obj_to_str:" in emit_res.asm
    assert "    call    _rt_dyn_obj_to_str" in emit_res.asm
    assert "pyfn_mod_pathlib__Path____str__" in emit_res.asm

    gui_src = """
import customtkinter as ctk

def main() -> None:
    root = ctk.CTk()
    e = ctk.CTkEntry(root, placeholder_text="hi")
    print(e.placeholder_text)

if __name__ == "__main__":
    main()
"""
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(
            gui_src, filename="s254_gui_linux.py", target="linux64", sdk_path=SDK_DIR, compat=False
        )
