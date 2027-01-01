"""Pure-FASM compiled `docx` package (OOXML .docx over zipfile + ElementTree)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime

from . import oxml as oxml
from . import table as table
from . import text as text
from .oxml.table import CT_Tbl
from .oxml.text.paragraph import CT_P
from .table import Cell, Row, Table
from .text.paragraph import Paragraph, Run

_W_NS: str = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _strip_ns(tag: str) -> str:
    if tag.startswith("{"):
        b: int = tag.find("}")
        if b > 0:
            return tag[b + 1 :]
    return tag


def _xml_escape(text_val: str) -> str:
    out: str = ""
    i: int = 0
    n: int = len(text_val)
    while i < n:
        c: str = text_val[i]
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


def _child_local(el: ET.Element, name: str) -> ET.Element | None:
    for ch in el.children:  # type: ignore[attr-defined]
        if _strip_ns(ch.tag) == name:
            return ch  # type: ignore[no-any-return]
    return None


def _parse_paragraph(p_el: ET.Element) -> Paragraph:
    style_name: str = "Normal"
    p_pr: ET.Element | None = _child_local(p_el, "pPr")
    if p_pr is not None:
        ps: ET.Element | None = _child_local(p_pr, "pStyle")
        if ps is not None:
            sv: str = ps.get(f"{{{_W_NS}}}val", "")
            if sv == "":
                sv = ps.get("val", "")
            if sv != "":
                style_name = sv
    p: Paragraph = Paragraph("", style_name)
    full_parts: list[str] = []
    for ch in p_el.children:  # type: ignore[attr-defined]
        if _strip_ns(ch.tag) == "r":
            is_b: bool = False
            is_i: bool = False
            is_u: bool = False
            r_pr: ET.Element | None = _child_local(ch, "rPr")
            if r_pr is not None:
                if _child_local(r_pr, "b") is not None:
                    is_b = True
                if _child_local(r_pr, "i") is not None:
                    is_i = True
                if _child_local(r_pr, "u") is not None:
                    is_u = True
            r_parts: list[str] = []
            for rch in ch.children:
                lname: str = _strip_ns(rch.tag)
                if lname == "t":
                    r_parts.append(rch.text)
                elif lname == "tab":
                    r_parts.append("\t")
                elif lname == "br":
                    r_parts.append("\n")
            rt: str = "".join(r_parts)
            if rt != "":
                p.runs.append(Run(rt, is_b, is_i, is_u))
                full_parts.append(rt)
    p.text = "".join(full_parts)
    return p


def _parse_table(t_el: ET.Element) -> Table:
    tbl: Table = Table(0, 0)
    for tr in t_el.children:  # type: ignore[attr-defined]
        if _strip_ns(tr.tag) != "tr":
            continue
        cells: list[Cell] = []
        for tc in tr.children:
            if _strip_ns(tc.tag) != "tc":
                continue
            ps: list[Paragraph] = []
            texts: list[str] = []
            for p_el in tc.children:
                if _strip_ns(p_el.tag) == "p":
                    p_obj: Paragraph = _parse_paragraph(p_el)
                    ps.append(p_obj)
                    texts.append(p_obj.text)
            c_obj: Cell = Cell("\n".join(texts))
            c_obj.paragraphs = ps
            cells.append(c_obj)
        tbl.rows.append(Row(cells))
    return tbl


class CoreProperties:
    title: str
    author: str
    subject: str
    keywords: str
    created: datetime | None
    modified: datetime | None

    def __init__(self) -> None:
        self.title = ""
        self.author = ""
        self.subject = ""
        self.keywords = ""
        self.created = None
        self.modified = None


class HeaderFooter:
    text: str

    def __init__(self, text_val: str = "") -> None:
        self.text = text_val


class Section:
    header: HeaderFooter
    footer: HeaderFooter

    def __init__(self) -> None:
        self.header = HeaderFooter("")
        self.footer = HeaderFooter("")


class _DocxBody:
    _children: list[ET.Element]

    def __init__(self) -> None:
        self._children = []

    def iterchildren(self) -> list[ET.Element]:
        return list(self._children)


class _DocxTargetPart:
    blob: bytes
    partname: str

    def __init__(self, blob: bytes = b"", partname: str = "") -> None:
        self.blob = blob
        self.partname = partname


class _DocxRel:
    target_ref: str
    target_part: _DocxTargetPart

    def __init__(self, target_ref: str = "") -> None:
        self.target_ref = target_ref
        self.target_part = _DocxTargetPart(b"")


class _DocxPart:
    rels: dict[str, _DocxRel]

    def __init__(self) -> None:
        self.rels = {}


class _DocxElement:
    body: _DocxBody

    def __init__(self) -> None:
        self.body = _DocxBody()


class DocxDocument:
    paragraphs: list[Paragraph]
    tables: list[Table]
    core_properties: CoreProperties
    sections: list[Section]
    element: _DocxElement
    part: _DocxPart

    def __init__(self, path: str = "") -> None:
        self.paragraphs = []
        self.tables = []
        self.core_properties = CoreProperties()
        self.sections = [Section()]
        self.element = _DocxElement()
        self.part = _DocxPart()
        if path != "":
            self._load(path)

    def _load(self, path: str) -> None:
        with zipfile.ZipFile(path, "r") as zf:
            if "word/document.xml" not in zf.namelist():
                return
            doc_xml: str = zf.read("word/document.xml").decode()
        root: ET.Element = ET.fromstring(doc_xml)
        body: ET.Element | None = _child_local(root, "body")
        if body is None:
            return
        for ch in body.children:  # type: ignore[attr-defined]
            lname: str = _strip_ns(ch.tag)
            if lname == "p":
                cp: CT_P = CT_P(ch.tag, ch.text)
                cp.attrib = dict(ch.attrib)
                cp.tail = ch.tail
                cp.children = list(ch.children)  # type: ignore[attr-defined]
                cp.pPr = _child_local(ch, "pPr")
                self.element.body._children.append(cp)
                self.paragraphs.append(_parse_paragraph(ch))
            elif lname == "tbl":
                ct: CT_Tbl = CT_Tbl(ch.tag, ch.text)
                ct.attrib = dict(ch.attrib)
                ct.tail = ch.tail
                ct.children = list(ch.children)  # type: ignore[attr-defined]
                ct.tblPr = _child_local(ch, "tblPr")
                self.element.body._children.append(ct)
                self.tables.append(_parse_table(ch))
            else:
                self.element.body._children.append(ch)

    def add_paragraph(self, text_val: str = "", style: str = "Normal") -> Paragraph:
        p: Paragraph = Paragraph(text_val, style)
        self.paragraphs.append(p)
        return p

    def add_heading(self, text_val: str = "", level: int = 1) -> Paragraph:
        return self.add_paragraph(text_val, "Heading" + str(level))

    def add_table(self, rows: int, cols: int) -> Table:
        t: Table = Table(rows, cols)
        self.tables.append(t)
        return t

    def save(self, filename: str) -> None:
        parts: list[str] = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<w:document xmlns:w="{_W_NS}"><w:body>',
        ]
        for p in self.paragraphs:
            parts.append("<w:p>")
            if p.style_name != "" and p.style_name != "Normal":
                sn: str = _xml_escape(p.style_name)
                parts.append(f'<w:pPr><w:pStyle w:val="{sn}"/></w:pPr>')
            if len(p.runs) > 0:
                for r in p.runs:
                    parts.append("<w:r>")
                    if r.bold or r.italic or r.underline:
                        parts.append("<w:rPr>")
                        if r.bold:
                            parts.append("<w:b/>")
                        if r.italic:
                            parts.append("<w:i/>")
                        if r.underline:
                            parts.append("<w:u/>")
                        parts.append("</w:rPr>")
                    escaped: str = _xml_escape(r.text)
                    parts.append(f'<w:t xml:space="preserve">{escaped}</w:t></w:r>')
            elif p.text != "":
                escaped2: str = _xml_escape(p.text)
                parts.append(f'<w:r><w:t xml:space="preserve">{escaped2}</w:t></w:r>')
            parts.append("</w:p>")
        for tbl in self.tables:
            parts.append("<w:tbl>")
            for row in tbl.rows:
                parts.append("<w:tr>")
                for cell in row.cells:
                    ct: str = _xml_escape(cell.text)
                    parts.append(
                        f'<w:tc><w:p><w:r><w:t xml:space="preserve">{ct}</w:t></w:r></w:p></w:tc>'
                    )
                parts.append("</w:tr>")
            parts.append("</w:tbl>")
        parts.append("</w:body></w:document>")
        ct_xml: str = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType='
            '"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>"
        )
        rels_xml: str = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type='
            '"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"'
            ' Target="word/document.xml"/></Relationships>'
        )
        with zipfile.ZipFile(filename, "w") as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", rels_xml)
            zf.writestr("word/document.xml", "".join(parts))


def Document(path: str = "") -> DocxDocument:
    return DocxDocument(path)


__all__ = [
    "Cell",
    "CoreProperties",
    "Document",
    "DocxDocument",
    "HeaderFooter",
    "Paragraph",
    "Row",
    "Run",
    "Section",
    "Table",
    "oxml",
    "table",
    "text",
]
