"""Pure-FASM `reportlab.platypus` subset producing valid PDF-1.4 output."""

from __future__ import annotations

from io import BytesIO

from .lib.pagesizes import A4
from .lib.styles import ParagraphStyle
from .pdfgen.canvas import Canvas


class Flowable:
    """Base element in a `SimpleDocTemplate` story."""

    kind: str
    text: str
    height: float

    def __init__(self, kind: str, text: str = "", height: float = 14.0) -> None:
        self.kind = kind
        self.text = text
        self.height = height


class Paragraph(Flowable):
    style: ParagraphStyle | None

    def __init__(self, text: str, style: ParagraphStyle | None = None) -> None:
        line_h: float = style.leading if style is not None else 14.0
        super().__init__("paragraph", text, line_h)
        self.style = style


class Spacer(Flowable):
    width: float

    def __init__(self, width: float, height: float) -> None:
        super().__init__("spacer", "", height)
        self.width = width


class PageBreak(Flowable):
    def __init__(self) -> None:
        super().__init__("pagebreak", "", 0.0)


class Image(Flowable):
    width: float
    source: str
    hAlign: str

    def __init__(self, source: str, width: float = 0.0, height: float = 0.0) -> None:
        super().__init__("image", source, height)
        self.width = width
        self.source = source
        self.hAlign = "CENTER"


class TableStyle:
    commands: list[str]

    def __init__(self, cmds: list[str] | None = None) -> None:
        self.commands = list(cmds) if cmds is not None else []


class Table(Flowable):
    data: list[list[str]]
    colWidths: list[float]
    table_style: TableStyle | None

    def __init__(
        self,
        data: list[list[str]],
        colWidths: list[float] | None = None,
        style: TableStyle | None = None,
    ) -> None:
        row_h: float = float(len(data)) * 16.0 if len(data) > 0 else 16.0
        super().__init__("table", "", row_h)
        self.data = data
        self.colWidths = list(colWidths) if colWidths is not None else []
        self.table_style = style

    def setStyle(self, style: TableStyle) -> None:
        self.table_style = style


class SimpleDocTemplate:
    """Minimal pure-FASM PDF document builder writing a valid PDF-1.4 stream."""

    filename: str
    pagesize: tuple[float, float]
    leftMargin: float
    rightMargin: float
    topMargin: float
    bottomMargin: float
    title: str
    author: str
    last_pdf_bytes: bytes
    stream: BytesIO | None

    def __init__(
        self,
        filename: str = "",
        pagesize: tuple[float, float] = A4,
        leftMargin: float = 54.0,
        rightMargin: float = 54.0,
        topMargin: float = 54.0,
        bottomMargin: float = 54.0,
        title: str = "",
        author: str = "",
        stream: BytesIO | None = None,
    ) -> None:
        self.filename = filename
        self.pagesize = pagesize
        self.leftMargin = leftMargin
        self.rightMargin = rightMargin
        self.topMargin = topMargin
        self.bottomMargin = bottomMargin
        self.title = title
        self.author = author
        self.last_pdf_bytes = b""
        self.stream = stream

    def build(
        self,
        flowables: list[Flowable],
        header_text: str = "",
        footer_text: str = "",
        page_number_enabled: bool = False,
        page_number_format: str = "1, 2, 3...",
        page_number_start: int = 1,
        page_number_position: str = "bottom",
        page_number_alignment: str = "right",
        page_number_first_page: bool = True,
        has_title_page: bool = False,
        title_page_no_number: bool = True,
        page_number_display_start: int = 1,
    ) -> bytes:
        cv = Canvas(self.filename, self.pagesize)
        w: float = self.pagesize[0]
        h: float = self.pagesize[1]
        y: float = h - self.topMargin
        for fl in flowables:
            if fl.kind == "paragraph":
                cv.setFont("Helvetica", 10.0)
                cv.drawString(self.leftMargin, y, fl.text)
                y -= fl.height
            elif fl.kind == "spacer":
                y -= fl.height
            elif fl.kind == "pagebreak":
                cv.showPage()
                y = h - self.topMargin
            elif fl.kind == "table":
                y -= fl.height
        p_num: int = cv.page_number
        actual_num: int = p_num + page_number_start - 1
        num_str: str = str(actual_num)
        if page_number_format == "page_x_of_y" or page_number_format == "Стр. X из Y":
            num_str = f"Стр. {actual_num} из {actual_num}"
        elif page_number_format == "hyphen" or page_number_format == "- 1 -":
            num_str = f"- {actual_num} -"
        elif page_number_format == "page_x" or page_number_format == "Страница X":
            num_str = f"Страница {actual_num}"
        draw_num: bool = page_number_enabled and p_num >= page_number_display_start
        if p_num == 1 and (not page_number_first_page or (has_title_page and title_page_no_number)):
            draw_num = False
        if draw_num:
            ny: float = (h - 32.0) if page_number_position == "top" else 30.0
            cv.setFont("Helvetica", 9.0)
            if page_number_alignment == "left":
                cv.drawString(self.leftMargin, ny, num_str)
            elif page_number_alignment == "center":
                cv.drawCentredString(w * 0.5, ny, num_str)
            else:
                cv.drawRightString(w - self.rightMargin, ny, num_str)
        suppress_decor: bool = (
            p_num == 1 and ((has_title_page and title_page_no_number) or not page_number_first_page)
        )
        if not suppress_decor:
            cv.setFont("Helvetica", 9.0)
            if len(header_text) > 0 and page_number_position != "top":
                cv.drawString(self.leftMargin, h - 32.0, header_text)
            if len(footer_text) > 0 and page_number_position != "bottom":
                cv.drawString(self.leftMargin, 30.0, footer_text)
        self.last_pdf_bytes = cv.render_bytes()
        if self.stream is not None:
            self.stream.write(self.last_pdf_bytes)
        return self.last_pdf_bytes
