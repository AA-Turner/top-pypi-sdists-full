"""Pure-FASM `reportlab.pdfgen.canvas` minimal PDF canvas."""

from __future__ import annotations

from ..lib.colors import Color
from ..lib.pagesizes import A4


def _pdf_escape(text: str) -> str:
    out: str = ""
    for ch in text:
        if ch == "\\" or ch == "(" or ch == ")":
            out += "\\" + ch
        elif ord(ch) < 128 and ord(ch) >= 32:
            out += ch
        else:
            out += "?"
    return out


class Canvas:
    """Minimal pure-FASM PDF-1.4 drawing canvas."""

    filename: str
    pagesize: tuple[float, float]
    font_name: str
    font_size: float
    fill_color: Color
    page_number: int
    ops: list[str]
    pages: list[str]

    def __init__(self, filename: str, pagesize: tuple[float, float] = A4) -> None:
        self.filename = filename
        self.pagesize = pagesize
        self.font_name = "Helvetica"
        self.font_size = 10.0
        self.fill_color = Color(0.0, 0.0, 0.0, 1.0)
        self.page_number = 1
        self.ops = []
        self.pages = []

    def saveState(self) -> None:
        self.ops.append("q")

    def restoreState(self) -> None:
        self.ops.append("Q")

    def setFont(self, psfontname: str, size: float) -> None:
        self.font_name = psfontname
        self.font_size = size

    def setFillColor(self, color: Color) -> None:
        self.fill_color = color
        self.ops.append(f"{color.red} {color.green} {color.blue} rg")

    def drawString(self, x: float, y: float, text: str) -> None:
        esc: str = _pdf_escape(text)
        self.ops.append(f"BT /F1 {self.font_size} Tf {x} {y} Td ({esc}) Tj ET")

    def drawCentredString(self, x: float, y: float, text: str) -> None:
        approx_w: float = float(len(text)) * self.font_size * 0.5
        self.drawString(x - approx_w * 0.5, y, text)

    def drawRightString(self, x: float, y: float, text: str) -> None:
        approx_w: float = float(len(text)) * self.font_size * 0.5
        self.drawString(x - approx_w, y, text)

    def showPage(self) -> None:
        self.pages.append("\n".join(self.ops))
        self.ops = []
        self.page_number += 1

    def render_bytes(self) -> bytes:
        all_pages: list[str] = list(self.pages)
        if len(self.ops) > 0 or len(all_pages) == 0:
            all_pages.append("\n".join(self.ops))
        stream: str = all_pages[0]
        w: int = int(self.pagesize[0])
        h: int = int(self.pagesize[1])
        objs: list[str] = [
            "1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
            "2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
            (
                f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] "
                "/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
            ),
            "4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
            (
                f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n"
                f"{stream}\nendstream\nendobj\n"
            ),
        ]
        pdf: str = "%PDF-1.4\n"
        offsets: list[int] = [0]
        for obj in objs:
            offsets.append(len(pdf))
            pdf += obj
        xref_pos: int = len(pdf)
        pdf += f"xref\n0 {len(offsets)}\n0000000000 65535 f \n"
        i: int = 1
        while i < len(offsets):
            off_s: str = str(offsets[i])
            while len(off_s) < 10:
                off_s = "0" + off_s
            pdf += f"{off_s} 00000 n \n"
            i += 1
        pdf += f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n"
        return pdf.encode("ascii")

    def save(self) -> None:
        return
