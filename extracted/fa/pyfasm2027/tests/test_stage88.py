"""Stage 88 tests: native sys.stdin, pure-FASM openpyxl, and pure-FASM docx."""

from __future__ import annotations

import os
import subprocess
import zipfile
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
FASM_EXE = SDK_DIR / "bin" / "fasm.exe"
HAS_WIN64_FASM = os.name == "nt" and FASM_EXE.is_file()


def _run_win64(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
    stdin_text: str | None = None,
) -> list[str]:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=1,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / f"cache_{name}",
        use_cache=False,
        compat=compat,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip().splitlines()


def test_stage88_linux64_cross_asm_stdin_openpyxl_docx() -> None:
    src = """
import docx
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
import json
import openpyxl
from openpyxl.utils import column_index_from_string, get_column_letter
import sys

def main() -> None:
    print(sys.version_info[0], sys.version_info[1])
    try:
        json.loads("{bad")
    except json.JSONDecodeError:
        print("bad-json")
    for line in sys.stdin:
        print(line.strip())
    wb: openpyxl.Workbook = openpyxl.Workbook()
    ws: openpyxl.Worksheet = wb.active
    ws.cell(1, 1, "Hi")
    print(get_column_letter(27), column_index_from_string("AA"))
    d: docx.DocxDocument = docx.Document()
    d.add_paragraph("Hello")
    p: CT_P = CT_P("p", "ok")
    t: CT_Tbl = CT_Tbl("tbl", "ok")
    print(len(d.paragraphs), p.tag, t.tag)

if __name__ == "__main__":
    main()
"""
    _ir, emit_res = compile_to_asm(
        src, filename="s88_linux.py", target="linux64", sdk_path=SDK_DIR, compat=False
    )
    assert "pyfn_main:" in emit_res.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage88_sys_stdin_iter_and_read_win64(tmp_path: Path) -> None:
    src_iter = """
import sys

def main() -> None:
    total: int = 0
    for raw in sys.stdin:
        line: str = raw.strip()
        if line != "":
            print("L:" + line)
            total += 1
    print("N:" + str(total))

if __name__ == "__main__":
    main()
"""
    out_iter = _run_win64(
        tmp_path, "s88_stdin_iter", src_iter, stdin_text="alpha\nbeta\n\ngamma"
    )
    assert out_iter == ["L:alpha", "L:beta", "L:gamma", "N:3"]

    src_read = """
import json
import sys

def main() -> None:
    data: str = sys.stdin.read()
    print(len(data), data.replace("\\n", "|"))
    print(sys.version_info[0], sys.version_info[1])
    try:
        json.loads("{bad")
    except json.JSONDecodeError:
        print("json-err-caught")

if __name__ == "__main__":
    main()
"""
    out_read = _run_win64(tmp_path, "s88_stdin_read", src_read, stdin_text="hi\nworld\n")
    assert out_read == ["9 hi|world|", "3 12", "json-err-caught"]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage88_openpyxl_and_docx_win64(tmp_path: Path) -> None:
    xlsx_out = (tmp_path / "out.xlsx").as_posix()
    xlsx_defl = (tmp_path / "defl.xlsx").as_posix()
    docx_out = (tmp_path / "out.docx").as_posix()

    with zipfile.ZipFile(xlsx_defl, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0"?><workbook xmlns:r="http://schemas.openxmlformats.org/'
            'officeDocument/2006/relationships" '
            'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheets><sheet name="Отчёт" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0"?><Relationships>'
            '<Relationship Id="rId1" Target="/xl/worksheets/sheet1.xml"/>'
            "</Relationships>",
        )
        zf.writestr(
            "xl/sharedStrings.xml",
            '<?xml version="1.0"?><sst xmlns="http://schemas.openxmlformats.org/'
            'spreadsheetml/2006/main"><si><t>Выручка</t></si></sst>',
        )
        zf.writestr(
            "xl/worksheets/sheet1.xml",
            '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/'
            'spreadsheetml/2006/main"><sheetData><row r="1">'
            '<c r="A1" t="s"><v>0</v></c>'
            '<c r="B1"><f>SUM(B2:B3)</f><v>42</v></c>'
            "</row></sheetData></worksheet>",
        )

    src = f"""
import docx
import openpyxl
from openpyxl.utils import column_index_from_string, get_column_letter

def main() -> None:
    print(get_column_letter(1), get_column_letter(27), column_index_from_string("AB"))

    wb: openpyxl.Workbook = openpyxl.Workbook()
    ws: openpyxl.Worksheet = wb.active
    ws.append(["Item", "Qty"])
    ws.append(["Apple", "5"])
    ws.cell(3, 1, "Total")
    ws.cell(3, 2, "=SUM(B2:B2)")
    wb.create_sheet("Meta").cell(1, 1, "OK")
    wb.save("{xlsx_out}")

    wb2: openpyxl.Workbook = openpyxl.load_workbook("{xlsx_out}", data_only=False)
    print(len(wb2.sheetnames), wb2["Sheet"]["A1"].value, wb2["Sheet"]["B3"].value)
    print(wb2["Meta"]["A1"].value, wb2["Sheet"].max_row)

    wbf: openpyxl.Workbook = openpyxl.load_workbook("{xlsx_defl}", data_only=False)
    wbv: openpyxl.Workbook = openpyxl.load_workbook("{xlsx_defl}", data_only=True)
    print(wbf.sheetnames[0], wbf["Отчёт"]["A1"].value, wbf["Отчёт"]["B1"].value)
    print(wbv["Отчёт"]["B1"].value)

    d: docx.DocxDocument = docx.Document()
    d.add_heading("Title & Co", 1)
    p: docx.Paragraph = d.add_paragraph("")
    p.add_run("Hello ", True, False)
    p.add_run("World", False, True)
    t: docx.Table = d.add_table(1, 2)
    t.cell(0, 0).text = "Left"
    t.cell(0, 1).text = "Привет"
    d.save("{docx_out}")

    d2: docx.DocxDocument = docx.Document("{docx_out}")
    print(len(d2.paragraphs), d2.paragraphs[0].style_name, d2.paragraphs[0].text)
    print(d2.paragraphs[1].text, d2.paragraphs[1].runs[0].bold)
    print(len(d2.tables), d2.tables[0].cell(0, 0).text, d2.tables[0].cell(0, 1).text)

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s88_ooxml", src, compat=False)
    assert out == [
        "A AA 28",
        "2 Item =SUM(B2:B2)",
        "OK 3",
        "Отчёт Выручка =SUM(B2:B3)",
        "42",
        "2 Heading1 Title & Co",
        "Hello World True",
        "1 Left Привет",
    ]
