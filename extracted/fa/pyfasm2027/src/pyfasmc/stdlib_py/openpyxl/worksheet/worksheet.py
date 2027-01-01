"""Pure-FASM compiled `openpyxl.worksheet.worksheet` (`Cell` and `Worksheet`)."""

from __future__ import annotations

from ..styles import Alignment, Font, PatternFill
from ..utils import coordinate_to_tuple, get_column_letter

_SS_NS: str = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def _xml_escape(text: str) -> str:
    out: str = ""
    i: int = 0
    n: int = len(text)
    while i < n:
        c: str = text[i]
        if c == "&":
            out = out + "&amp;"
        elif c == "<":
            out = out + "&lt;"
        elif c == ">":
            out = out + "&gt;"
        elif c == '"':
            out = out + "&quot;"
        else:
            out = out + c
        i += 1
    return out


def _is_number_str(s: str) -> bool:
    if len(s) == 0:
        return False
    i: int = 0
    if s[0] == "-" or s[0] == "+":
        i = 1
    if i >= len(s):
        return False
    digits: int = 0
    dots: int = 0
    while i < len(s):
        ch: str = s[i]
        code: int = ord(ch)
        if 48 <= code <= 57:
            digits += 1
        elif ch == "." and dots == 0:
            dots += 1
        else:
            return False
        i += 1
    return digits > 0


class ColumnDimension:
    width: float | None

    def __init__(self, width: float | None = None) -> None:
        self.width = width


class ColumnDimensionHolder:
    _dims: dict[str, ColumnDimension]

    def __init__(self) -> None:
        self._dims = {}

    def __getitem__(self, col_letter: str) -> ColumnDimension:
        if col_letter not in self._dims:
            self._dims[col_letter] = ColumnDimension()
        return self._dims[col_letter]

    def items(self) -> list[tuple[str, ColumnDimension]]:
        out: list[tuple[str, ColumnDimension]] = []
        for k, v in self._dims.items():
            out.append((k, v))
        return out


class CellRange:
    coord: str
    min_row: int
    min_col: int
    max_row: int
    max_col: int

    def __init__(
        self,
        coord: str = "A1:A1",
        min_row: int = 1,
        min_col: int = 1,
        max_row: int = 1,
        max_col: int = 1,
    ) -> None:
        self.coord = coord
        self.min_row = min_row
        self.min_col = min_col
        self.max_row = max_row
        self.max_col = max_col

    def __str__(self) -> str:
        return self.coord


class MergedCells:
    ranges: list[CellRange]

    def __init__(self) -> None:
        self.ranges = []

    def add(self, coord: str) -> None:
        self.ranges.append(CellRange(coord))


class SheetProperties:
    tabColor: str | None

    def __init__(self, tabColor: str | None = None) -> None:
        self.tabColor = tabColor


class Cell:
    row: int
    column: int
    value: str
    data_type: str
    coordinate: str
    number_format: str
    font: Font
    fill: PatternFill
    alignment: Alignment

    def __init__(
        self, row: int, column: int, value: str = "", data_type: str = "s"
    ) -> None:
        self.row = row
        self.column = column
        self.value = value
        self.data_type = data_type
        self.coordinate = get_column_letter(column) + str(row)
        self.number_format = "General"
        self.font = Font()
        self.fill = PatternFill()
        self.alignment = Alignment()


class Worksheet:
    title: str
    _cells: dict[tuple[int, int], Cell]
    max_row: int
    max_column: int
    column_dimensions: ColumnDimensionHolder
    merged_cells: MergedCells
    sheet_properties: SheetProperties

    def __init__(self, title: str = "Sheet") -> None:
        self.title = title
        self._cells = {}
        self.max_row = 0
        self.max_column = 0
        self.column_dimensions = ColumnDimensionHolder()
        self.merged_cells = MergedCells()
        self.sheet_properties = SheetProperties()

    def delete_rows(self, idx: int, amount: int = 1) -> None:
        if amount <= 0:
            return
        end_row: int = idx + amount
        new_cells: dict[tuple[int, int], Cell] = {}
        new_max_r: int = 0
        new_max_c: int = 0
        for key, cell in self._cells.items():
            r: int = key[0]
            c: int = key[1]
            if r < idx:
                new_cells[key] = cell
                if r > new_max_r:
                    new_max_r = r
                if c > new_max_c:
                    new_max_c = c
            elif r >= end_row:
                nr: int = r - amount
                cell.row = nr
                cell.coordinate = get_column_letter(c) + str(nr)
                new_cells[(nr, c)] = cell
                if nr > new_max_r:
                    new_max_r = nr
                if c > new_max_c:
                    new_max_c = c
        self._cells = new_cells
        self.max_row = new_max_r
        self.max_column = new_max_c

    def cell(self, row: int, column: int, value: str = "") -> Cell:
        if row < 1 or column < 1:
            raise ValueError("Cell row and column must be >= 1")
        key: tuple[int, int] = (row, column)
        if key in self._cells:
            c: Cell = self._cells[key]
            if value != "":
                c.value = value
                c.data_type = "f" if value.startswith("=") else (
                    "n" if _is_number_str(value) else "s"
                )
            return c
        dt: str = "f" if value.startswith("=") else (
            "n" if _is_number_str(value) else "s"
        )
        new_c: Cell = Cell(row, column, value, dt)
        self._cells[key] = new_c
        if row > self.max_row:
            self.max_row = row
        if column > self.max_column:
            self.max_column = column
        return new_c

    def __getitem__(self, coord: str) -> Cell:
        rc: tuple[int, int] = coordinate_to_tuple(coord)
        return self.cell(rc[0], rc[1])

    def append(self, values: list[str]) -> None:
        r: int = self.max_row + 1
        i: int = 0
        while i < len(values):
            self.cell(r, i + 1, values[i])
            i += 1

    def iter_rows(
        self,
        min_row: int = 1,
        max_row: int = 0,
        min_col: int = 1,
        max_col: int = 0,
        values_only: bool = False,
    ) -> list[list[Cell]]:
        _vo: bool = values_only
        rmax: int = max_row if max_row > 0 else self.max_row
        cmax: int = max_col if max_col > 0 else self.max_column
        rows: list[list[Cell]] = []
        r: int = min_row
        while r <= rmax:
            row_cells: list[Cell] = []
            c: int = min_col
            while c <= cmax:
                row_cells.append(self.cell(r, c))
                c += 1
            rows.append(row_cells)
            r += 1
        return rows

    def to_xml(self) -> str:
        out: str = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<worksheet xmlns="{_SS_NS}"><sheetData>'
        )
        r: int = 1
        while r <= self.max_row:
            row_xml: str = ""
            c: int = 1
            while c <= self.max_column:
                key: tuple[int, int] = (r, c)
                if key in self._cells:
                    cell: Cell = self._cells[key]
                    if cell.value != "":
                        ref: str = cell.coordinate
                        if cell.value.startswith("="):
                            f_body: str = _xml_escape(cell.value[1:])
                            row_xml = row_xml + f'<c r="{ref}"><f>{f_body}</f></c>'
                        elif _is_number_str(cell.value):
                            row_xml = row_xml + f'<c r="{ref}" t="n"><v>{cell.value}</v></c>'
                        else:
                            t_body: str = _xml_escape(cell.value)
                            row_xml = (
                                row_xml
                                + f'<c r="{ref}" t="inlineStr"><is><t>{t_body}</t></is></c>'
                            )
                c += 1
            if row_xml != "":
                out = out + f'<row r="{r}">' + row_xml + "</row>"
            r += 1
        return out + "</sheetData></worksheet>"
