"""Measure a completed local extraction's text layer to decide whether it is sufficient.

Shared by :class:`SmartPDFExtractor` and :class:`SmartPowerPointExtractor`: both run a
local delegate to completion, measure the result, and fall back to OCR when the text
layer is too thin. The measurement reads only ``document.metadata.total_pages`` and
``chunk.content``, so it works for any paged document type.
"""

import re
from dataclasses import dataclass
from typing import Any, Protocol, Sequence

# Markdown image markup (``![alt](target)``) is not prose: it inflates the
# character count without adding indexable text. Stripped before measuring.
_IMAGE_MARKDOWN_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")


@dataclass(frozen=True)
class TextLayerVerdict:
    """What a completed local extraction found, as the routing decision sees it."""

    total_pages: int
    pages_with_text: int
    total_chars: int

    @property
    def chars_per_page(self) -> float:
        """Mean extractable characters per page. ``0.0`` for a document with no pages."""
        if self.total_pages == 0:
            return 0.0
        return self.total_chars / self.total_pages

    @property
    def page_coverage(self) -> float:
        """Fraction of pages that yielded any text at all. ``0.0`` for a document with no pages.

        Logged but not used to route: it separates a uniformly thin document from one where a few
        dense pages carry an otherwise empty scan, which the mean alone cannot.
        """
        if self.total_pages == 0:
            return 0.0
        return self.pages_with_text / self.total_pages


class _TextLayerAssessable(Protocol):
    """Structural type for a document whose text layer :func:`assess_text_layer` can measure.

    Satisfied by :class:`PyMuPDFDocument`, :class:`PptxXmlDocument`, and any other
    document whose metadata carries ``total_pages`` and whose chunks have ``content``.
    Members are read-only (properties) so frozen pydantic models satisfy the protocol.
    """

    @property
    def metadata(self) -> Any: ...

    @property
    def chunks(self) -> Sequence[Any]: ...


def assess_text_layer(document: _TextLayerAssessable) -> TextLayerVerdict:
    """Measure a completed document's text layer.

    ``pages_with_text`` is the chunk count rather than a separate scan. That is exact
    for extractors that emit one chunk per text-bearing page (the PyMuPDF path);
    :class:`PptxXmlDocument` also emits one ``IMAGE_ANNOTATION`` chunk per image and
    omits slides dropped by ``min_body_chars``, so for PowerPoint ``pages_with_text``
    can exceed ``total_pages`` and ``page_coverage`` can log above ``1.0``. Routing
    uses ``chars_per_page`` only, so the inflation is logged, never acted on.

    Markdown image markup (``![id](id)``) is stripped from chunk content before
    counting: it is a reference, not prose, and a deck of images would otherwise
    look text-rich.
    """
    return TextLayerVerdict(
        total_pages=document.metadata.total_pages,
        pages_with_text=len(document.chunks),
        total_chars=sum(len(_IMAGE_MARKDOWN_RE.sub("", chunk.content)) for chunk in document.chunks),
    )


__all__ = [
    "TextLayerVerdict",
    "assess_text_layer",
]
