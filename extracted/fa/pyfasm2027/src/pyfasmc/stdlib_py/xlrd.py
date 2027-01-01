"""Pure-FASM compiled `xlrd` module (BIFF8 .xls reader over compiled `olefile`)."""

from __future__ import annotations

import datetime

import olefile
from _pyfasmc_native import bits_to_float

XL_CELL_EMPTY: int = 0
XL_CELL_TEXT: int = 1
XL_CELL_NUMBER: int = 2
XL_CELL_DATE: int = 3
XL_CELL_BOOLEAN: int = 4
XL_CELL_ERROR: int = 5
XL_CELL_BLANK: int = 6

error_text_from_code: dict[int, str] = {
    0x00: "#NULL!",
    0x07: "#DIV/0!",
    0x0F: "#VALUE!",
    0x17: "#REF!",
    0x1D: "#NAME?",
    0x24: "#NUM!",
    0x2A: "#N/A",
}


def _u16(data: bytes, off: int) -> int:
    return data[off] | (data[off + 1] << 8)


def _u32(data: bytes, off: int) -> int:
    return (
        data[off]
        | (data[off + 1] << 8)
        | (data[off + 2] << 16)
        | (data[off + 3] << 24)
    )


def _u64(data: bytes, off: int) -> int:
    lo: int = _u32(data, off)
    hi: int = _u32(data, off + 4)
    return lo | (hi << 32)


def _f64(data: bytes, off: int) -> float:
    return bits_to_float(_u64(data, off))


def _decode_rk(rk: int) -> float:
    is_div100: bool = (rk & 1) != 0
    is_int: bool = (rk & 2) != 0
    val: float = 0.0
    if is_int:
        raw_i: int = rk >> 2
        if raw_i >= 0x20000000:
            raw_i = raw_i - 0x40000000
        val = float(raw_i)
    else:
        bits: int = (rk & 0xFFFFFFFC) << 32
        val = bits_to_float(bits)
    if is_div100:
        return val / 100.0
    return val


def _fmt_num(x: float) -> str:
    iv: int = int(x)
    if float(iv) == x:
        return str(iv)
    return str(x)


def _decode_biff_str(data: bytes, off: int, char_len: int, flags: int) -> tuple[str, int]:
    is_utf16: bool = (flags & 1) != 0
    has_ext: bool = (flags & 4) != 0
    has_rich: bool = (flags & 8) != 0
    pos: int = off
    rt_runs: int = 0
    ext_sz: int = 0
    if has_rich and pos + 2 <= len(data):
        rt_runs = _u16(data, pos)
        pos += 2
    if has_ext and pos + 4 <= len(data):
        ext_sz = _u32(data, pos)
        pos += 4
    chars: list[str] = []
    if is_utf16:
        i: int = 0
        while i < char_len and pos + 1 < len(data):
            cp: int = data[pos] | (data[pos + 1] << 8)
            chars.append(chr(cp))
            pos += 2
            i += 1
    else:
        j: int = 0
        while j < char_len and pos < len(data):
            chars.append(chr(data[pos]))
            pos += 1
            j += 1
    pos += rt_runs * 4 + ext_sz
    return ("".join(chars), pos)


def xldate_as_datetime(xldate: float, datemode: int) -> datetime.datetime:
    epoch: datetime.datetime = (
        datetime.datetime(1904, 1, 1, 0, 0, 0)
        if datemode == 1
        else datetime.datetime(1899, 12, 30, 0, 0, 0)
    )
    days: int = int(xldate)
    frac: float = xldate - float(days)
    secs: int = round(frac * 86400.0)
    return epoch + datetime.timedelta(days=days, seconds=secs)


class Cell:
    ctype: int
    value: str
    num_value: float

    def __init__(
        self, ctype: int = XL_CELL_EMPTY, value: str = "", num_value: float = 0.0
    ) -> None:
        self.ctype = ctype
        self.value = value
        self.num_value = num_value


class Sheet:
    name: str
    nrows: int
    ncols: int
    _cells: dict[tuple[int, int], Cell]

    def __init__(self, name: str) -> None:
        self.name = name
        self.nrows = 0
        self.ncols = 0
        self._cells = {}

    def _set_cell(
        self, rowx: int, colx: int, ctype: int, value: str, num_val: float = 0.0
    ) -> None:
        self._cells[(rowx, colx)] = Cell(ctype, value, num_val)
        if rowx + 1 > self.nrows:
            self.nrows = rowx + 1
        if colx + 1 > self.ncols:
            self.ncols = colx + 1

    def cell(self, rowx: int, colx: int) -> Cell:
        key: tuple[int, int] = (rowx, colx)
        if key in self._cells:
            return self._cells[key]
        return Cell(XL_CELL_EMPTY, "", 0.0)

    def cell_value(self, rowx: int, colx: int) -> str:
        return self.cell(rowx, colx).value

    def row_values(self, rowx: int) -> list[str]:
        out: list[str] = []
        c: int = 0
        while c < self.ncols:
            out.append(self.cell_value(rowx, c))
            c += 1
        return out


class Book:
    datemode: int
    nsheets: int
    _sheets: list[Sheet]
    _sheet_map: dict[str, Sheet]
    _sheet_names: list[str]

    def __init__(self) -> None:
        self.datemode = 0
        self.nsheets = 0
        self._sheets = []
        self._sheet_map = {}
        self._sheet_names = []

    def _add_sheet(self, sh: Sheet) -> None:
        self._sheets.append(sh)
        self._sheet_map[sh.name] = sh
        self._sheet_names.append(sh.name)
        self.nsheets = len(self._sheets)

    def sheet_names(self) -> list[str]:
        return list(self._sheet_names)

    def sheet_by_index(self, sheetx: int) -> Sheet:
        return self._sheets[sheetx]

    def sheet_by_name(self, sheet_name: str) -> Sheet:
        return self._sheet_map[sheet_name]


def _parse_sst(payload: bytes) -> list[str]:
    out: list[str] = []
    if len(payload) < 8:
        return out
    total_unique: int = _u32(payload, 4)
    pos: int = 8
    i: int = 0
    while i < total_unique and pos + 3 <= len(payload):
        char_len: int = _u16(payload, pos)
        flags: int = payload[pos + 2]
        s_val, nxt = _decode_biff_str(payload, pos + 3, char_len, flags)
        out.append(s_val)
        pos = nxt
        i += 1
    return out


def _parse_sheet_stream(
    wb: bytes, start_off: int, sh: Sheet, sst: list[str]
) -> None:
    pos: int = start_off
    n: int = len(wb)
    while pos + 4 <= n:
        op: int = _u16(wb, pos)
        rlen: int = _u16(wb, pos + 2)
        pay: int = pos + 4
        if pay + rlen > n:
            break
        if op == 0x000A:  # EOF
            break
        if op == 0x00FD and rlen >= 10:  # LABELSST
            r: int = _u16(wb, pay)
            c: int = _u16(wb, pay + 2)
            idx: int = _u32(wb, pay + 6)
            if 0 <= idx < len(sst):
                sh._set_cell(r, c, XL_CELL_TEXT, sst[idx], 0.0)
        elif op == 0x0204 and rlen >= 9:  # LABEL
            r2: int = _u16(wb, pay)
            c2: int = _u16(wb, pay + 2)
            slen: int = _u16(wb, pay + 6)
            sflags: int = wb[pay + 8]
            txt, _nxt = _decode_biff_str(wb, pay + 9, slen, sflags)
            sh._set_cell(r2, c2, XL_CELL_TEXT, txt, 0.0)
        elif op == 0x0203 and rlen >= 14:  # NUMBER
            r3: int = _u16(wb, pay)
            c3: int = _u16(wb, pay + 2)
            nv: float = _f64(wb, pay + 6)
            sh._set_cell(r3, c3, XL_CELL_NUMBER, _fmt_num(nv), nv)
        elif op == 0x027E and rlen >= 10:  # RK
            r4: int = _u16(wb, pay)
            c4: int = _u16(wb, pay + 2)
            rv: float = _decode_rk(_u32(wb, pay + 6))
            sh._set_cell(r4, c4, XL_CELL_NUMBER, _fmt_num(rv), rv)
        elif op == 0x00BD and rlen >= 10:  # MULRK
            r5: int = _u16(wb, pay)
            c_first: int = _u16(wb, pay + 2)
            c_last: int = _u16(wb, pay + rlen - 2)
            off5: int = pay + 4
            cc: int = c_first
            while cc <= c_last and off5 + 6 <= pay + rlen - 2:
                mv: float = _decode_rk(_u32(wb, off5 + 2))
                sh._set_cell(r5, cc, XL_CELL_NUMBER, _fmt_num(mv), mv)
                off5 += 6
                cc += 1
        elif op == 0x0205 and rlen >= 8:  # BOOLERR
            r6: int = _u16(wb, pay)
            c6: int = _u16(wb, pay + 2)
            val_b: int = wb[pay + 6]
            is_err: int = wb[pay + 7]
            if is_err != 0:
                et: str = error_text_from_code.get(val_b, "#ERROR!")
                sh._set_cell(r6, c6, XL_CELL_ERROR, et, float(val_b))
            else:
                bs: str = "True" if val_b != 0 else "False"
                sh._set_cell(r6, c6, XL_CELL_BOOLEAN, bs, float(val_b))
        elif op == 0x0006 and rlen >= 14:  # FORMULA cached result
            r7: int = _u16(wb, pay)
            c7: int = _u16(wb, pay + 2)
            b6: int = wb[pay + 12]
            b7: int = wb[pay + 13]
            if b6 == 0xFF and b7 == 0xFF:
                kind: int = wb[pay + 6]
                if kind == 1:
                    fb: int = wb[pay + 8]
                    sh._set_cell(
                        r7, c7, XL_CELL_BOOLEAN, "True" if fb != 0 else "False", float(fb)
                    )
                elif kind == 2:
                    fe: int = wb[pay + 8]
                    sh._set_cell(
                        r7,
                        c7,
                        XL_CELL_ERROR,
                        error_text_from_code.get(fe, "#ERROR!"),
                        float(fe),
                    )
            else:
                fv: float = _f64(wb, pay + 6)
                sh._set_cell(r7, c7, XL_CELL_NUMBER, _fmt_num(fv), fv)
        pos = pay + rlen


def open_workbook(filename: str, ignore_workbook_corruption: bool = False) -> Book:
    _ign: bool = ignore_workbook_corruption
    book: Book = Book()
    with olefile.OleFileIO(filename) as ole:
        stream_name: str = "Workbook" if ole.exists("Workbook") else "Book"
        if not ole.exists(stream_name):
            raise ValueError("xlrd: missing Workbook stream")
        wb: bytes = ole.openstream(stream_name).read()

    sst: list[str] = []
    sheet_offsets: list[int] = []
    sheet_titles: list[str] = []

    pos: int = 0
    n: int = len(wb)
    while pos + 4 <= n:
        op: int = _u16(wb, pos)
        rlen: int = _u16(wb, pos + 2)
        pay: int = pos + 4
        if pay + rlen > n:
            break
        if op == 0x000A:  # EOF for Workbook Globals
            break
        if op == 0x0022 and rlen >= 2:  # DATEMODE
            book.datemode = _u16(wb, pay)
        elif op == 0x0085 and rlen >= 8:  # BOUNDSHEET
            s_off: int = _u32(wb, pay)
            nm_len: int = wb[pay + 6]
            nm_flags: int = wb[pay + 7]
            s_name, _nxt = _decode_biff_str(wb, pay + 8, nm_len, nm_flags)
            sheet_offsets.append(s_off)
            sheet_titles.append(s_name)
        elif op == 0x00FC:  # SST (+ following CONTINUE records 0x003C)
            sst_buf: bytes = wb[pay : pay + rlen]
            scan: int = pay + rlen
            while scan + 4 <= n and _u16(wb, scan) == 0x003C:
                clen: int = _u16(wb, scan + 2)
                cpay: int = scan + 4
                if cpay + clen > n:
                    break
                sst_buf = sst_buf + wb[cpay : cpay + clen]
                scan = cpay + clen
            sst = _parse_sst(sst_buf)
            pos = scan
            continue
        pos = pay + rlen

    i: int = 0
    while i < len(sheet_titles):
        sh: Sheet = Sheet(sheet_titles[i])
        _parse_sheet_stream(wb, sheet_offsets[i], sh, sst)
        book._add_sheet(sh)
        i += 1
    return book


__all__ = [
    "XL_CELL_BLANK",
    "XL_CELL_BOOLEAN",
    "XL_CELL_DATE",
    "XL_CELL_EMPTY",
    "XL_CELL_ERROR",
    "XL_CELL_NUMBER",
    "XL_CELL_TEXT",
    "Book",
    "Cell",
    "Sheet",
    "error_text_from_code",
    "open_workbook",
    "xldate_as_datetime",
]
