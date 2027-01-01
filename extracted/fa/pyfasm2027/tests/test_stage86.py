"""Stage 86 tests: SDK zlib_fast/zip_ooxml/xml_fast + stdlib zlib/zipfile/ElementTree/re/cal."""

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
    tmp_path: Path, name: str, src: str, *, compat: bool = False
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
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip().splitlines()


def test_stage86_linux64_cross_asm_zlib_zip_xml_re_calendar() -> None:
    src = """
import calendar
import locale
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib

def main() -> None:
    print(zlib.crc32(b"123456789"), zlib.adler32(b"Wikipedia"))
    p: re.Pattern = re.compile("ab.*cd", re.IGNORECASE | re.DOTALL)
    print(p.search("AB\\nxxCD").matched)
    print(calendar.monthrange(2024, 2)[1], locale.getpreferredencoding())
    el: ET.Element = ET.fromstring('<r xmlns="urn:t"><x>A &amp; B</x></r>')
    child: ET.Element | None = el.find("{urn:t}x")
    if child is not None:
        print(child.text)
    with zipfile.ZipFile("demo.zip", "r") as z:
        print(len(z.namelist()))

if __name__ == "__main__":
    main()
"""
    _ir, emit_res = compile_to_asm(
        src, filename="s86_linux.py", target="linux64", sdk_path=SDK_DIR, compat=False
    )
    assert "pyfn_main:" in emit_res.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage86_sdk_zlib_zip_xml_win64_asm(tmp_path: Path) -> None:
    # Build a real DEFLATE-compressed .docx-like ZIP fixture (no external file dependency).
    sample_zip = tmp_path / "sample.docx"
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body><w:p><w:r><w:t id="p1">Hello &amp; &lt;ok&gt; &#x41; &#1040; &#x2713;!</w:t>'
        "</w:r></w:p></w:body>"
        "</w:document>"
    )
    with zipfile.ZipFile(sample_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", doc_xml)

    asm_path = tmp_path / "sdk_ooxml_test.asm"
    exe_path = tmp_path / "sdk_ooxml_test.exe"
    asm_path.write_text(
        f"""
format PE64 console
entry start
include 'win64a.inc'
section '.code' code readable executable
include 'zlib_fast.inc'
include 'zip_ooxml.inc'
include 'xml_fast.inc'
start:
        sub     rsp, 28h
        lea     rcx, [crc_s]
        mov     edx, 9
        xor     r8d, r8d
        call    FasmZlibCrc32
        cmp     eax, 0CBF43926h
        jne     .fail1

        lea     rcx, [adl_s]
        mov     edx, 9
        mov     r8d, 1
        call    FasmZlibAdler32
        cmp     eax, 011E60398h
        jne     .fail2

        sub     rsp, 20h
        lea     rcx, [zip_p]
        mov     edx, 80000000h
        mov     r8d, 1
        xor     r9d, r9d
        mov     qword [rsp+20h], 3
        mov     qword [rsp+28h], 80h
        mov     qword [rsp+30h], 0
        call    [CreateFileA]
        add     rsp, 20h
        mov     [hFile], rax
        mov     rcx, rax
        xor     edx, edx
        call    [GetFileSize]
        mov     [zipLen], rax
        mov     rcx, [hFile]
        lea     rdx, [zipBuf]
        mov     r8d, eax
        lea     r9, [nRead]
        sub     rsp, 10h
        mov     qword [rsp+20h], 0
        call    [ReadFile]
        add     rsp, 10h
        mov     rcx, [hFile]
        call    [CloseHandle]

        lea     rax, [outLen]
        sub     rsp, 20h
        mov     qword [rsp+20h], xmlBuf
        mov     qword [rsp+28h], 65536
        mov     qword [rsp+30h], rax
        lea     rcx, [zipBuf]
        mov     rdx, [zipLen]
        lea     r8, [ent_doc]
        mov     r9, 17
        call    FasmZipExtractEntry
        add     rsp, 20h
        test    eax, eax
        jnz     .fail3

        lea     rcx, [xmlBuf]
        mov     rdx, [outLen]
        lea     r8, [txtBuf]
        mov     r9, 65536
        call    FasmDocxXmlToText
        mov     [txtLen], rax

        mov     ecx, -11
        call    [GetStdHandle]
        mov     rcx, rax
        lea     rdx, [txtBuf]
        mov     r8d, dword [txtLen]
        lea     r9, [nRead]
        sub     rsp, 10h
        mov     qword [rsp+20h], 0
        call    [WriteFile]
        add     rsp, 10h

        xor     ecx, ecx
        call    [ExitProcess]
.fail1:
        mov ecx, 1
        call [ExitProcess]
.fail2:
        mov ecx, 2
        call [ExitProcess]
.fail3:
        add eax, 10
        mov ecx, eax
        call [ExitProcess]
section '.data' data readable writeable
        crc_s   db '123456789'
        adl_s   db 'Wikipedia'
        zip_p   db '{sample_zip.as_posix()}', 0
        ent_doc db 'word/document.xml', 0
        hFile   dq 0
        zipLen  dq 0
        outLen  dq 0
        txtLen  dq 0
        nRead   dd 0
        zipBuf  rb 65536
        xmlBuf  rb 65536
        txtBuf  rb 65536
section '.idata' import data readable writeable
        library kernel32, 'KERNEL32.DLL'
        import kernel32, CreateFileA,'CreateFileA', GetFileSize,'GetFileSize', \\
               ReadFile,'ReadFile', CloseHandle,'CloseHandle', \\
               GetStdHandle,'GetStdHandle', WriteFile,'WriteFile', ExitProcess,'ExitProcess'
""",
        encoding="ascii",
    )
    env = os.environ.copy()
    env["INCLUDE"] = f"{SDK_DIR / 'include' / 'core'};{SDK_DIR / 'include'}"
    fasm_proc = subprocess.run(
        [str(FASM_EXE), str(asm_path), str(exe_path)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert fasm_proc.returncode == 0, fasm_proc.stdout + fasm_proc.stderr
    run_proc = subprocess.run(
        [str(exe_path)],
        capture_output=True,
        check=False,
    )
    assert run_proc.returncode == 0
    assert run_proc.stdout.decode("utf-8") == "Hello & <ok> A \u0410 \u2713!\r\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage86_stdlib_zlib_zipfile_xml_re_calendar_win64(tmp_path: Path) -> None:
    deflated_zip = (tmp_path / "sheet.xlsx").as_posix()
    stored_zip = (tmp_path / "out.zip").as_posix()
    with zipfile.ZipFile(deflated_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0"?>'
            '<workbook xmlns="urn:ss"><sheets>'
            '<sheet sheetId="1" name="Сводка"/>'
            '<sheet sheetId="2" name="Данные"/>'
            "</sheets></workbook>",
        )

    src = f"""
import calendar
import locale
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib

class Config:
    PALETTES = {{
        "classic": ["#4472C4", "#ED7D31"],
    }}

def main() -> None:
    print(zlib.crc32(b"123456789"), zlib.adler32(b"Wikipedia"))
    raw: bytes = b"pyfasm-deflate-check-" * 10
    zbuf: bytes = zlib.compress(raw)
    print(zlib.decompress(zbuf) == raw)

    with zipfile.ZipFile("{deflated_zip}", "r") as zr:
        wb_xml: str = zr.read("xl/workbook.xml").decode()
        root: ET.Element = ET.fromstring(wb_xml)
        sheets: list[ET.Element] = root.iter("{{urn:ss}}sheet")
        print(len(sheets), sheets[0].get("name"), sheets[1].get("name"))

    with zipfile.ZipFile("{stored_zip}", "w") as zw:
        zw.writestr("t/a.txt", "Привет!")
        zw.writestr(
            "t/b.xml",
            '<r><!--cmt--><![CDATA[<raw>]]><t k="1">A &amp; &#x42; &#67;</t></r>',
        )
    with zipfile.ZipFile("{stored_zip}", "r") as zr2:
        r2: ET.Element = ET.fromstring(zr2.read("t/b.xml").decode())
        t_el: ET.Element | None = r2.find("t")
        tk: str = t_el.get("k") if t_el is not None else ""
        tt: str = t_el.text if t_el is not None else ""
        print(zr2.read("t/a.txt").decode(), r2.text, tk, tt)

    pat: re.Pattern = re.compile("foo.*bar", re.IGNORECASE | re.DOTALL)
    m: re.Match = pat.search("xxFOO\\nmidBARyy")
    print(m.matched, m.group(0).replace("\\n", "|"))
    ml: re.Pattern = re.compile("^item", re.MULTILINE)
    print(len(ml.findall("a\\nitem1\\nb\\nitem2")))

    s: str = "abcabcabc"
    print(s.find("bc", 2), s.find("bc", 2, 5), s.find("bc", 6))
    mr_w, mr_d = calendar.monthrange(2024, 2)
    print(calendar.isleap(2024), calendar.isleap(1900), mr_w, mr_d)
    print(locale.getpreferredencoding(), Config.PALETTES["classic"][0])

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s86_stdlib", src, compat=False)
    assert out == [
        "3421780262 300286872",
        "True",
        "2 Сводка Данные",
        "Привет! <raw> 1 A & B C",
        "True FOO|midBAR",
        "2",
        "4 -1 7",
        "True False 3 29",
        "utf-8 #4472C4",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage86_sdk_xlsx_ooxml_win64_asm(tmp_path: Path) -> None:
    sample_xlsx = tmp_path / "mini.xlsx"
    with zipfile.ZipFile(sample_xlsx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0"?><workbook><sheets>'
            '<sheet name="Sheet One" sheetId="1" r:id="rId1"/>'
            "</sheets></workbook>",
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0"?><Relationships>'
            '<Relationship Id="rId1" Target="/xl/worksheets/sheet1.xml"/>'
            "</Relationships>",
        )
        zf.writestr(
            "xl/sharedStrings.xml",
            '<?xml version="1.0"?><sst><si><t>Alpha &amp; Beta</t></si></sst>',
        )
        zf.writestr(
            "xl/worksheets/sheet1.xml",
            '<?xml version="1.0"?><worksheet>'
            '<cols><col min="1" max="2" width="18.0"/></cols>'
            "<sheetData>"
            '<row r="1">'
            '<c r="A1" t="s"><v>0</v></c>'
            '<c r="B1"><f>SUM(A2:A3)</f><v>42</v></c>'
            "</row>"
            "</sheetData>"
            '<mergeCells><mergeCell ref="A1:B1"/></mergeCells>'
            "</worksheet>",
        )

    asm_path = tmp_path / "sdk_xlsx_test.asm"
    exe_path = tmp_path / "sdk_xlsx_test.exe"
    asm_path.write_text(
        f"""
format PE64 console
entry start
include 'win64a.inc'
section '.code' code readable executable
include 'zlib_fast.inc'
include 'zip_ooxml.inc'
include 'xml_fast.inc'
include 'xlsx_ooxml.inc'
OnCell:
        inc     qword [rcx]
        mov     eax, [rdx + 12]
        test    eax, 2
        jz      .done
        inc     qword [rcx + 8]
.done:
        ret
start:
        sub     rsp, 48h
        lea     rcx, [attrTag]
        mov     edx, attrTagEnd - attrTag
        lea     r8, [attrName]
        mov     r9d, 2
        mov     qword [rsp+20h], attrOut
        mov     qword [rsp+28h], 32
        call    FasmXmlGetAttr
        cmp     rax, 2
        jne     .f1
        cmp     word [attrOut], '42'
        jne     .f1

        lea     rcx, [xlsxPath]
        mov     edx, 80000000h
        mov     r8d, 1
        xor     r9d, r9d
        mov     qword [rsp+20h], 3
        mov     qword [rsp+28h], 80h
        mov     qword [rsp+30h], 0
        call    [CreateFileA]
        mov     [hFile], rax
        mov     rcx, rax
        xor     edx, edx
        call    [GetFileSize]
        mov     [zipLen], rax
        mov     rcx, [hFile]
        lea     rdx, [zipBuf]
        mov     r8d, eax
        lea     r9, [nRead]
        mov     qword [rsp+20h], 0
        call    [ReadFile]
        mov     rcx, [hFile]
        call    [CloseHandle]

        lea     rax, [wbLen]
        mov     qword [rsp+20h], wbBuf
        mov     qword [rsp+28h], 16384
        mov     qword [rsp+30h], rax
        lea     rcx, [zipBuf]
        mov     rdx, [zipLen]
        lea     r8, [eWb]
        mov     r9d, 15
        call    FasmZipExtractEntry
        test    eax, eax
        jnz     .f2

        lea     rax, [relsLen]
        mov     qword [rsp+20h], relsBuf
        mov     qword [rsp+28h], 16384
        mov     qword [rsp+30h], rax
        lea     rcx, [zipBuf]
        mov     rdx, [zipLen]
        lea     r8, [eRels]
        mov     r9d, 26
        call    FasmZipExtractEntry
        test    eax, eax
        jnz     .f3

        mov     qword [rsp+20h], names
        mov     qword [rsp+28h], paths
        mov     qword [rsp+30h], 4
        lea     rcx, [wbBuf]
        mov     rdx, [wbLen]
        lea     r8, [relsBuf]
        mov     r9, [relsLen]
        call    FasmXlsxParseWorkbookSheets
        cmp     rax, 1
        jne     .f4

        lea     rax, [ssLen]
        mov     qword [rsp+20h], ssXml
        mov     qword [rsp+28h], 16384
        mov     qword [rsp+30h], rax
        lea     rcx, [zipBuf]
        mov     rdx, [zipLen]
        lea     r8, [eSs]
        mov     r9d, 20
        call    FasmZipExtractEntry
        test    eax, eax
        jnz     .f5

        mov     qword [rsp+20h], ssOffs
        mov     qword [rsp+28h], 16
        lea     rcx, [ssXml]
        mov     rdx, [ssLen]
        lea     r8, [ssTxt]
        mov     r9d, 4096
        call    FasmXlsxParseSharedStrings
        cmp     rax, 1
        jne     .f6

        lea     rax, [sLen]
        mov     qword [rsp+20h], sXml
        mov     qword [rsp+28h], 16384
        mov     qword [rsp+30h], rax
        lea     rcx, [zipBuf]
        mov     rdx, [zipLen]
        lea     r8, [eS1]
        mov     r9d, 24
        call    FasmZipExtractEntry
        test    eax, eax
        jnz     .f7

        mov     qword [rsp+20h], 1
        lea     rax, [OnCell]
        mov     qword [rsp+28h], rax
        lea     rax, [cnt]
        mov     qword [rsp+30h], rax
        lea     rcx, [sXml]
        mov     rdx, [sLen]
        lea     r8, [ssTxt]
        lea     r9, [ssOffs]
        call    FasmXlsxParseSheetCells
        cmp     qword [cnt], 2
        jne     .f8
        cmp     qword [cnt+8], 1
        jne     .f9

        lea     rcx, [sXml]
        mov     rdx, [sLen]
        lea     r8, [merges]
        mov     r9d, 8
        call    FasmXlsxParseMerges
        cmp     rax, 1
        jne     .f10

        lea     rcx, [sXml]
        mov     rdx, [sLen]
        lea     r8, [widths]
        mov     r9d, 8
        call    FasmXlsxParseCols
        cmp     rax, 2
        jne     .f11

        xor     ecx, ecx
        call    [ExitProcess]
.f1: mov ecx, 1
     call [ExitProcess]
.f2: mov ecx, 2
     call [ExitProcess]
.f3: mov ecx, 3
     call [ExitProcess]
.f4: mov ecx, 4
     call [ExitProcess]
.f5: mov ecx, 5
     call [ExitProcess]
.f6: mov ecx, 6
     call [ExitProcess]
.f7: mov ecx, 7
     call [ExitProcess]
.f8: mov ecx, 8
     call [ExitProcess]
.f9: mov ecx, 9
     call [ExitProcess]
.f10: mov ecx, 10
      call [ExitProcess]
.f11: mov ecx, 11
      call [ExitProcess]
section '.data' data readable writeable
        attrTag  db '<sheet name="foo id=99" id="42"/>'
        attrTagEnd:
        attrName db 'id', 0
        attrOut  rb 32
        xlsxPath db '{sample_xlsx.as_posix()}', 0
        eWb      db 'xl/workbook.xml', 0
        eRels    db 'xl/_rels/workbook.xml.rels', 0
        eSs      db 'xl/sharedStrings.xml', 0
        eS1      db 'xl/worksheets/sheet1.xml', 0
        hFile    dq 0
        zipLen   dq 0
        wbLen    dq 0
        relsLen  dq 0
        ssLen    dq 0
        sLen     dq 0
        nRead    dd 0
        cnt      dq 0, 0
        names    rb 4 * 128
        paths    rb 4 * 128
        ssOffs   rd 16
        ssTxt    rb 4096
        merges   rq 8
        widths   rd 8
        zipBuf   rb 16384
        wbBuf    rb 16384
        relsBuf  rb 16384
        ssXml    rb 16384
        sXml     rb 16384
section '.idata' import data readable writeable
        library kernel32, 'KERNEL32.DLL'
        import kernel32, CreateFileA,'CreateFileA', GetFileSize,'GetFileSize', \\
               ReadFile,'ReadFile', CloseHandle,'CloseHandle', ExitProcess,'ExitProcess'
""",
        encoding="ascii",
    )
    env = os.environ.copy()
    env["INCLUDE"] = f"{SDK_DIR / 'include' / 'core'};{SDK_DIR / 'include'}"
    fasm_proc = subprocess.run(
        [str(FASM_EXE), str(asm_path), str(exe_path)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert fasm_proc.returncode == 0, fasm_proc.stdout + fasm_proc.stderr
    run_proc = subprocess.run([str(exe_path)], capture_output=True, check=False)
    assert run_proc.returncode == 0, f"exit={run_proc.returncode}"
