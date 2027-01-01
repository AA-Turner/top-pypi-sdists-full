"""Stage 260 tests: exact str slice alloc, ElementTree bytes scanner, openpyxl
styles/cols/mergeCells, UTF-8 regex + Match.__bool__, class __bool__, Treeview
row tags, and 16 MB Win64 PE64 stack reserve.
"""

from __future__ import annotations

import os
import subprocess
import zipfile
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
    args: tuple[str, ...] = (),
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
        [str(res.assemble_result.output_path), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _write_styled_xlsx(path: Path) -> None:
    ct = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" '
        'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type='
        '"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"'
        ' Target="xl/workbook.xml"/></Relationships>'
    )
    wb = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Дашборд" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type='
        '"http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"'
        ' Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type='
        '"http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles"'
        ' Target="styles.xml"/></Relationships>'
    )
    styles = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<numFmts count="1"><numFmt numFmtId="164" formatCode="$#,##0.00"/></numFmts>'
        '<fonts count="2">'
        '<font><name val="Calibri"/><sz val="11"/></font>'
        '<font><name val="Segoe UI"/><sz val="14"/><b/><i/>'
        '<color rgb="00FFFFFF"/></font>'
        "</fonts>"
        '<fills count="2">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="001B365D"/></patternFill></fill>'
        "</fills>"
        '<cellXfs count="2">'
        '<xf numFmtId="0" fontId="0" fillId="0"/>'
        '<xf numFmtId="164" fontId="1" fillId="1">'
        '<alignment horizontal="center" vertical="center" wrapText="1"/>'
        "</xf>"
        "</cellXfs></styleSheet>"
    )
    sheet1 = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<cols><col min="1" max="3" width="22.5"/></cols>'
        "<sheetData>"
        '<row r="1">'
        '<c r="A1" s="1" t="inlineStr"><is><t>План</t></is></c>'
        '<c r="B1" s="1"><v>125</v></c>'
        "</row>"
        "</sheetData>"
        '<mergeCells count="1"><mergeCell ref="A1:C1"/></mergeCells>'
        "</worksheet>"
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", ct)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", wb)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/styles.xml", styles)
        zf.writestr("xl/worksheets/sheet1.xml", sheet1)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage260_openpyxl_styles_cols_merges_and_large_xml_win64(tmp_path: Path) -> None:
    xlsx_path = tmp_path / "styled.xlsx"
    _write_styled_xlsx(xlsx_path)
    src = """
import sys
import xml.etree.ElementTree as ET
import openpyxl


def main() -> None:
    wb = openpyxl.load_workbook(sys.argv[1])
    ws = wb[wb.sheetnames[0]]
    c1 = ws["A1"]
    c2 = ws["B1"]
    w_c: float = 0.0
    for k, dim in ws.column_dimensions.items():
        if k == "C" and dim.width is not None:
            w_c = dim.width
    m_ref: str = str(ws.merged_cells.ranges[0]) if len(ws.merged_cells.ranges) > 0 else ""
    print(
        c1.value,
        c1.number_format,
        c1.font.bold,
        c1.font.italic,
        c1.font.color.rgb,
        c1.fill.fill_type,
        c1.fill.start_color.rgb,
        c1.alignment.horizontal,
        c1.alignment.wrap_text,
        c2.value,
        w_c,
        m_ref,
    )
    parts: list[str] = ['<root xmlns="urn:t">']
    i: int = 0
    while i < 2000:
        parts.append('<row r="' + str(i) + '"><c r="A' + str(i) + '"><v>1</v></c></row>')
        i += 1
    parts.append("</root>")
    big_xml: str = "".join(parts)
    root = ET.fromstring(big_xml)
    print(len(root.children))


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s260_xlsx", src, args=(str(xlsx_path),))
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "План $#,##0.00 True True 00FFFFFF solid 001B365D center True 125 22.5 A1:C1",
        "2000",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage260_utf8_regex_bool_dunder_stack_and_tv_tags_win64(tmp_path: Path) -> None:
    src = """
import re
import tkinter as tk
from tkinter import ttk


class Flag:
    ok: bool

    def __init__(self, ok: bool) -> None:
        self.ok = ok

    def __bool__(self) -> bool:
        return self.ok


def deep(n: int) -> int:
    if n <= 0:
        return 0
    return 1 + deep(n - 1)


def main() -> None:
    pat = re.compile(
        r"(?:(?:'([^']+)'|([A-Za-z0-9_\\u0400-\\u04FF\\s\\-]+))!)?(\\$?)([A-Za-z]+)(\\$?)(\\d+)",
        re.IGNORECASE,
    )
    m1 = pat.match("'Дашборд и Сводка'!$C$5")
    m2 = pat.match("лист1!B2")
    m_no = re.search(r"\\.(0+)", "#,##0")
    m_yes = re.search(r"\\.(0+)", "#,##0.0%")
    print(bool(m1), m1.group(1), m1.group(4), m1.group(6))
    print(bool(m2), m2.group(2), m2.group(4), m2.group(6))
    print("YES" if m_yes else "NO", "YES" if m_no else "NO")
    f_t = Flag(True)
    f_f = Flag(False)
    print("T" if f_t else "F", "T" if f_f else "F", deep(800))

    root = tk.Tk()
    tv = ttk.Treeview(root, columns=("A", "B"), show="headings")
    tv.tag_configure("hdr", background="#1B365D", foreground="#FFFFFF")
    r1 = tv.insert("", "end", values=["x", "1"], tags=["hdr"])
    r2 = tv.insert("", "end", values=["y", "2"], tags=[""])
    tv.delete(r1)
    print(len(tv.tv_row_tags), tv.tv_row_tags[0], tv.tv_tag_bg["hdr"], tv.tv_tag_fg["hdr"], r2)


if __name__ == "__main__":
    main()
"""  # noqa: RUF001
    proc = _build_and_run(tmp_path, "s260_re_tv", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "True Дашборд и Сводка C 5",
        "True лист1 B 2",  # noqa: RUF001
        "YES NO",
        "T F 800",
        "1  #1B365D #FFFFFF I2",
    ]


def test_stage260_non_bool_dunder_rejected_and_linux64_cross(tmp_path: Path) -> None:
    bad_src = """
class Bad:
    def __bool__(self) -> int:
        return 1

def main() -> None:
    b = Bad()
    if b:
        print(1)
"""
    with pytest.raises(CompileTypeError, match="__bool__"):
        compile_to_asm(bad_src, target="win64", sdk_path=SDK_DIR)

    gui_src = (
        "import tkinter as tk\n"
        "from tkinter import ttk\n"
        "def main() -> None:\n"
        "    r = tk.Tk()\n"
        "    t = ttk.Treeview(r, columns=['A'], show='headings')\n"
        "    t.tag_configure('h', background='#1B365D', foreground='#FFFFFF')\n"
        "    t.insert('', 'end', values=['x'], tags=['h'])\n"
        "    r.mainloop()\n"
    )
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        compile_to_asm(gui_src, target="linux64", sdk_path=SDK_DIR)

    ok_src = (
        "import re\n"
        "def main() -> None:\n"
        "    s = 'abcdefghij'\n"
        "    m = re.search(r'\\.(0+)', '#,##0')\n"
        "    print(s[2:5], 'Y' if m else 'N')\n"
    )
    _ir_l, res_l64 = compile_to_asm(ok_src, target="linux64", sdk_path=SDK_DIR)
    assert "format ELF64" in res_l64.asm
    assert "sub" in res_l64.asm
    _ir_w, res_w64 = compile_to_asm(ok_src, target="win64", sdk_path=SDK_DIR)
    assert "stack 16777216, 65536" in res_w64.asm
