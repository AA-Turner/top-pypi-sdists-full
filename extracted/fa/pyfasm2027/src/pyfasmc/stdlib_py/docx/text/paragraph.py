"""Pure-FASM compiled `docx.text.paragraph` (`Paragraph`, `Run`)."""

from __future__ import annotations

import xml.etree.ElementTree as ET


class _ParagraphElement(ET.Element):
    pPr: ET.Element | None

    def __init__(self, tag: str = "p") -> None:
        super().__init__(tag)
        self.pPr = None


class Run:
    text: str
    bold: bool
    italic: bool
    underline: bool

    def __init__(
        self,
        text: str = "",
        bold: bool = False,
        italic: bool = False,
        underline: bool = False,
    ) -> None:
        self.text = text
        self.bold = bold
        self.italic = italic
        self.underline = underline


class ParagraphStyle:
    name: str

    def __init__(self, name: str = "Normal") -> None:
        self.name = name


class Paragraph:
    text: str
    style_name: str
    style: ParagraphStyle | None
    alignment: int | None
    _element: _ParagraphElement
    runs: list[Run]

    def __init__(
        self,
        text: str = "",
        style_name: str = "Normal",
    ) -> None:
        self.text = text
        self.style_name = style_name
        self.style = ParagraphStyle(style_name)
        self.alignment = None
        self._element = _ParagraphElement("p")
        self.runs = [Run(text)] if text != "" else []

    def add_run(
        self,
        text: str = "",
        bold: bool = False,
        italic: bool = False,
    ) -> Run:
        r: Run = Run(text, bold, italic, False)
        self.runs.append(r)
        self.text = self.text + text
        return r

    def _init_from_element(self, el: ET.Element) -> None:
        self._element.tag = el.tag
        self._element.attrib = dict(el.attrib)
        self._element.text = el.text
        self._element.tail = el.tail
        self._element.children = list(el.children)  # type: ignore[attr-defined]
        self._element.pPr = None
        style_name: str = "Normal"
        for ch in el.children:  # type: ignore[attr-defined]
            tag_l: str = ch.tag
            b_idx: int = tag_l.find("}")
            lname: str = tag_l[b_idx + 1 :] if tag_l.startswith("{") and b_idx > 0 else tag_l
            if lname == "pPr":
                self._element.pPr = ch
                for pch in ch.children:
                    ptag: str = pch.tag
                    pb: int = ptag.find("}")
                    pl: str = ptag[pb + 1 :] if ptag.startswith("{") and pb > 0 else ptag
                    if pl == "pStyle":
                        sv: str = ""
                        for ak, av in pch.attrib.items():
                            ab: int = ak.find("}")
                            al: str = ak[ab + 1 :] if ak.startswith("{") and ab > 0 else ak
                            if al == "val":
                                sv = av
                                break
                        if sv != "":
                            style_name = _normalize_style_name(sv)
            elif lname == "r":
                is_b: bool = False
                is_i: bool = False
                is_u: bool = False
                r_parts: list[str] = []
                for rch in ch.children:
                    rtag: str = rch.tag
                    rb: int = rtag.find("}")
                    rl: str = rtag[rb + 1 :] if rtag.startswith("{") and rb > 0 else rtag
                    if rl == "rPr":
                        for rpr in rch.children:
                            rpt: str = rpr.tag
                            rpb: int = rpt.find("}")
                            rpl: str = (
                                rpt[rpb + 1 :] if rpt.startswith("{") and rpb > 0 else rpt
                            )
                            if rpl == "b":
                                is_b = True
                            elif rpl == "i":
                                is_i = True
                            elif rpl == "u":
                                is_u = True
                    elif rl == "t":
                        r_parts.append(rch.text)
                    elif rl == "tab":
                        r_parts.append("\t")
                    elif rl == "br":
                        r_parts.append("\n")
                rt: str = "".join(r_parts)
                if rt != "":
                    self.runs.append(Run(rt, is_b, is_i, is_u))
                    self.text = self.text + rt
        self.style_name = style_name
        self.style = ParagraphStyle(style_name)


def _normalize_style_name(raw: str) -> str:
    if raw == "Heading1":
        return "Heading 1"
    if raw == "Heading2":
        return "Heading 2"
    if raw == "Heading3":
        return "Heading 3"
    if raw == "Heading4":
        return "Heading 4"
    if raw == "Heading5":
        return "Heading 5"
    if raw == "Heading6":
        return "Heading 6"
    return raw
