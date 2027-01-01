"""Pure-FASM compiled `docx.oxml.text.paragraph` marker type."""

from __future__ import annotations

import xml.etree.ElementTree as ET


class CT_P(ET.Element):
    pPr: ET.Element | None

    def __init__(self, tag: str = "p", text: str = "") -> None:
        super().__init__(tag)
        self.text = text
        self.pPr = None
