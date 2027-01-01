"""Pure-FASM compiled `docx.table` (`Table`, `Row`, `Cell`)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from .text.paragraph import Paragraph


class _TableElement(ET.Element):
    tblPr: ET.Element | None

    def __init__(self, tag: str = "tbl") -> None:
        super().__init__(tag)
        self.tblPr = None


class Cell:
    text: str
    paragraphs: list[Paragraph]

    def __init__(self, text: str = "") -> None:
        self.text = text
        self.paragraphs = [Paragraph(text)] if text != "" else []


class Row:
    cells: list[Cell]
    _tr: ET.Element

    def __init__(self, cells: list[Cell]) -> None:
        self.cells = cells
        self._tr = ET.Element("tr")


class Table:
    rows: list[Row]
    _tbl: _TableElement

    def __init__(self, num_rows: int = 0, num_cols: int = 0) -> None:
        self.rows = []
        self._tbl = _TableElement("tbl")
        r: int = 0
        while r < num_rows:
            cs: list[Cell] = []
            c: int = 0
            while c < num_cols:
                cs.append(Cell(""))
                c += 1
            self.rows.append(Row(cs))
            r += 1

    def cell(self, row_idx: int, col_idx: int) -> Cell:
        return self.rows[row_idx].cells[col_idx]

    def _init_from_element(self, el: ET.Element) -> None:
        self._tbl.tag = el.tag
        self._tbl.attrib = dict(el.attrib)
        self._tbl.text = el.text
        self._tbl.tail = el.tail
        self._tbl.children = list(el.children)  # type: ignore[attr-defined]
        self._tbl.tblPr = None
        for tr in el.children:  # type: ignore[attr-defined]
            ttag: str = tr.tag
            tb: int = ttag.find("}")
            tl: str = ttag[tb + 1 :] if ttag.startswith("{") and tb > 0 else ttag
            if tl == "tblPr":
                self._tbl.tblPr = tr
                continue
            if tl != "tr":
                continue
            row_cells: list[Cell] = []
            for tc in tr.children:
                ctag: str = tc.tag
                cb: int = ctag.find("}")
                cl: str = ctag[cb + 1 :] if ctag.startswith("{") and cb > 0 else ctag
                if cl != "tc":
                    continue
                t_parts: list[str] = []
                for p in tc.children:
                    ptag: str = p.tag
                    pb: int = ptag.find("}")
                    pl: str = ptag[pb + 1 :] if ptag.startswith("{") and pb > 0 else ptag
                    if pl != "p":
                        continue
                    for r in p.children:
                        rtag: str = r.tag
                        rb: int = rtag.find("}")
                        rl: str = rtag[rb + 1 :] if rtag.startswith("{") and rb > 0 else rtag
                        if rl != "r":
                            continue
                        for tn in r.children:
                            ntag: str = tn.tag
                            nb: int = ntag.find("}")
                            nl: str = (
                                ntag[nb + 1 :] if ntag.startswith("{") and nb > 0 else ntag
                            )
                            if nl == "t":
                                t_parts.append(tn.text)
                row_cells.append(Cell("".join(t_parts)))
            row_obj: Row = Row(row_cells)
            row_obj._tr = tr
            self.rows.append(row_obj)
