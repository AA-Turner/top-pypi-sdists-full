"""Stage 89 tests: pure-FASM olefile (CFBF/OLE2) and xlrd (BIFF8 .xls) readers."""

from __future__ import annotations

import os
import struct
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
FASM_EXE = SDK_DIR / "bin" / "fasm.exe"
HAS_WIN64_FASM = os.name == "nt" and FASM_EXE.is_file()


def _build_ole2(stream_name: str, payload: bytes) -> bytes:
    """Build a valid single-stream OLE2 CFBF container (512-byte sectors, FAT storage)."""
    sect_size = 512
    # Pad payload to >= 4096 bytes? Or test regular FAT stream directly by using >= 4096 bytes
    # OR setting mini_cutoff = 0? Set mini_cutoff = 0 so any payload uses standard FAT cleanly.
    data_sects = max(1, (len(payload) + sect_size - 1) // sect_size)
    padded_data = payload.ljust(data_sects * sect_size, b"\x00")

    # Layout: sector 0 = FAT, sector 1 = Directory, sectors 2..2+data_sects-1 = stream data
    fat = [0xFFFFFFFF] * 128
    fat[0] = 0xFFFFFFFD  # FATSECT
    fat[1] = 0xFFFFFFFE  # Directory end
    for i in range(data_sects):
        fat[2 + i] = (2 + i + 1) if i + 1 < data_sects else 0xFFFFFFFE
    fat_bytes = struct.pack("<128I", *fat)

    def _dir_entry(name: str, etype: int, start: int, size: int, child: int = 0xFFFFFFFF) -> bytes:
        nm_bytes = (name + "\x00").encode("utf-16le")
        nm_field = nm_bytes.ljust(64, b"\x00")
        return (
            nm_field
            + struct.pack("<HBBIII", len(nm_bytes), etype, 1, 0xFFFFFFFF, 0xFFFFFFFF, child)
            + b"\x00" * 36
            + struct.pack("<III", start, size, 0)
        )

    dir_bytes = (
        _dir_entry("Root Entry", 5, 0xFFFFFFFE, 0, child=1)
        + _dir_entry(stream_name, 2, 2, len(payload))
        + b"\x00" * 256
    )

    difat = [0] + [0xFFFFFFFF] * 108
    hdr = (
        b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
        + b"\x00" * 16
        + struct.pack("<HHHHHH", 0x003E, 0x0003, 0xFFFE, 9, 6, 0)
        + b"\x00" * 4
        + struct.pack(
            "<IIIIIIII",
            0,  # num dir sectors (v3)
            1,  # num FAT sectors
            1,  # first dir sector
            0,  # transaction sig
            0,  # mini stream cutoff (0 -> regular FAT for test)
            0xFFFFFFFE,  # first minifat
            0,  # num minifat
            0xFFFFFFFE,  # first difat
        )
        + struct.pack("<I", 0)  # num difat
        + struct.pack("<109I", *difat)
    )
    assert len(hdr) == 512
    assert len(fat_bytes) == 512
    assert len(dir_bytes) == 512
    return hdr + fat_bytes + dir_bytes + padded_data


def _biff_rec(opcode: int, payload: bytes) -> bytes:
    return struct.pack("<HH", opcode, len(payload)) + payload


def _build_biff8_xls() -> bytes:
    # Build Workbook Globals: BOF, DATEMODE(0), BOUNDSHEET(placeholder), SST, EOF
    sst_s1 = "Выручка".encode("utf-16le")
    sst_s2 = b"OK"
    sst_payload = (
        struct.pack("<II", 2, 2)
        + struct.pack("<HB", 7, 1)
        + sst_s1
        + struct.pack("<HB", 2, 0)
        + sst_s2
    )
    sheet_title = b"Plan"
    bs_prefix = struct.pack("<IHBB", 0, 0, len(sheet_title), 0) + sheet_title

    globals_head = (
        _biff_rec(0x0809, struct.pack("<HHHHHHHH", 0x0600, 0x0005, 0, 0, 0, 0, 0, 0))
        + _biff_rec(0x0022, struct.pack("<H", 0))
    )
    globals_tail = _biff_rec(0x00FC, sst_payload) + _biff_rec(0x000A, b"")
    sheet_offset = len(globals_head) + 4 + len(bs_prefix) + len(globals_tail)
    bs_real = struct.pack("<IHBB", sheet_offset, 0, len(sheet_title), 0) + sheet_title
    globals_bytes = globals_head + _biff_rec(0x0085, bs_real) + globals_tail

    # Build Sheet1: BOF, LABELSST(0,0,0), RK(0,1, int 42), NUMBER(1,0, 3.5), BOOLERR(1,1, True),
    # BOOLERR(1,2, #N/A=0x2A), LABELSST(0,2,1), EOF
    rk_42 = (42 << 2) | 2  # integer RK
    sheet_bytes = (
        _biff_rec(0x0809, struct.pack("<HHHHHHHH", 0x0600, 0x0010, 0, 0, 0, 0, 0, 0))
        + _biff_rec(0x00FD, struct.pack("<HHHI", 0, 0, 0, 0))
        + _biff_rec(0x027E, struct.pack("<HHHI", 0, 1, 0, rk_42))
        + _biff_rec(0x00FD, struct.pack("<HHHI", 0, 2, 0, 1))
        + _biff_rec(0x0203, struct.pack("<HHHd", 1, 0, 0, 3.5))
        + _biff_rec(0x0205, struct.pack("<HHHBB", 1, 1, 0, 1, 0))
        + _biff_rec(0x0205, struct.pack("<HHHBB", 1, 2, 0, 0x2A, 1))
        + _biff_rec(0x000A, b"")
    )
    return _build_ole2("Workbook", globals_bytes + sheet_bytes)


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


def test_stage89_linux64_cross_asm_olefile_xlrd() -> None:
    src = """
import olefile
import xlrd

def main() -> None:
    print(olefile.isOleFile("a.doc"))
    b: xlrd.Book = xlrd.open_workbook("a.xls")
    print(b.nsheets, xlrd.xldate_as_datetime(45000.0, 0).strftime("%Y-%m-%d"))

if __name__ == "__main__":
    main()
"""
    _ir, emit_res = compile_to_asm(
        src, filename="s89_linux.py", target="linux64", sdk_path=SDK_DIR, compat=False
    )
    assert "pyfn_main:" in emit_res.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage89_olefile_and_xlrd_win64(tmp_path: Path) -> None:
    doc_path = tmp_path / "sample.doc"
    xls_path = tmp_path / "sample.xls"
    csv_path = tmp_path / "sample.csv"
    non_ole = tmp_path / "plain.txt"
    doc_path.write_bytes(_build_ole2("WordDocument", b"OLE2-DOC-STREAM-HELLO!"))
    xls_path.write_bytes(_build_biff8_xls())
    csv_path.write_text('a,b\n"x,1",2\n', encoding="utf-8")
    non_ole.write_text("not ole", encoding="utf-8")

    src = f"""
import csv
import olefile
import xlrd

def main() -> None:
    print(olefile.isOleFile("{doc_path.as_posix()}"), olefile.isOleFile("{non_ole.as_posix()}"))
    with olefile.OleFileIO("{doc_path.as_posix()}") as ole:
        names: list[str] = ole.listdir()
        print(len(names), names[0], ole.exists("WordDocument"), ole.exists("Missing"))
        data: bytes = ole.openstream("WordDocument").read()
        print(data.decode())

    bk: xlrd.Book = xlrd.open_workbook("{xls_path.as_posix()}", ignore_workbook_corruption=True)
    sn: list[str] = bk.sheet_names()
    sh: xlrd.Sheet = bk.sheet_by_name(sn[0])
    print(bk.nsheets, sn[0], sh.nrows, sh.ncols)
    print(sh.cell_value(0, 0), sh.cell_value(0, 1), sh.cell_value(0, 2))
    print(sh.cell_value(1, 0), sh.cell_value(1, 1), sh.cell_value(1, 2))
    print(xlrd.xldate_as_datetime(45000.0, 0).strftime("%Y-%m-%d"))

    with open("{csv_path.as_posix()}", "r", encoding="utf-8") as cf:
        rows: list[list[str]] = csv.reader(cf)
        print(len(rows), rows[1][0], rows[1][1])

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s89_ole_xls", src, compat=False)
    assert out == [
        "True False",
        "1 WordDocument True False",
        "OLE2-DOC-STREAM-HELLO!",
        "1 Plan 2 3",
        "Выручка 42 OK",
        "3.5 True #N/A",
        "2023-03-15",
        "2 x,1 2",
    ]
