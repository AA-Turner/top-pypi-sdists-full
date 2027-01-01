"""Pure-FASM compiled `docx.oxml` package."""

from __future__ import annotations

from .table import CT_Tbl
from .text.paragraph import CT_P

__all__ = ["CT_P", "CT_Tbl"]
