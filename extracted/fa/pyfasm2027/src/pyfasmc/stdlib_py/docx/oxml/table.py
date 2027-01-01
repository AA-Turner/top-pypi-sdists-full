"""Pure-FASM compiled `docx.oxml.table` marker type."""

from __future__ import annotations

import xml.etree.ElementTree as ET


class CT_Tbl(ET.Element):
    tblPr: ET.Element | None

    def __init__(self, tag: str = "tbl", text: str = "") -> None:
        super().__init__(tag)
        self.text = text
        self.tblPr = None
