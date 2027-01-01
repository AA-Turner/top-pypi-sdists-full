"""Local extractor for ``.pptx`` files that parses the OOXML directly.

Unlike :class:`PyMuPDFExtractor`, which flattens slides into a uniform text layer and
loses slide boundaries, this extractor reads the OOXML ZIP structure and produces one
chunk per slide, preserving the title/body hierarchy as markdown (``#`` headings).

Images are detected via ``a:blip`` references and emitted as markdown image tags.
When ``include_image_annotation`` is set, a separate :class:`ChunkType.IMAGE_ANNOTATION`
chunk is emitted for each image — mirroring :class:`MistralOCRExtractor`'s behaviour.
When ``include_image_base64`` is also set, the raw image bytes (base64-encoded) are
stored in the annotation chunk's metadata, not in the content that would be embedded.

Template slides with no meaningful content (placeholder text, title-only dividers)
can be filtered out via ``min_body_chars`` and ``placeholder_texts``.

Coverage: only shape text (``p:sp``), tables, and image references are collected.
Slides whose content lives in charts or SmartArt diagrams yield no text — their
data is in ``p:chart``/``p:diagram`` parts, which this extractor does not parse.

Only ``.pptx`` is supported — legacy ``.ppt`` is a binary format, not OOXML, and must
be handled by another extractor (e.g. :class:`LegacyOfficeExtractor` or OCR).
"""

import base64
import io
import posixpath
import zipfile
from pathlib import Path
from typing import override
from urllib.parse import unquote
from xml.etree.ElementTree import Element

import structlog
from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from mistralai.search.toolkit.common.text import markdown_cell, sanitize_text
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    ChunkType,
    Document,
    DocumentFileMetadata,
    ExtractorType,
    PagedDocumentChunk,
    PagedDocumentChunkMetadata,
    compute_id,
    compute_page_locator,
)
from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.errors import UnparseableDocumentError, UnsupportedContentError
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor, join_pages, next_page_start
from mistralai.search.toolkit.ingestion.extractors.mimetypes import PPTX_MIMETYPE
from mistralai.search.toolkit.ingestion.models import MIMETYPE_METADATA_KEY

logger = structlog.get_logger(__name__)

# OOXML namespaces
_NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
_NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
_NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

# Slide-number placeholder used in some templates (‹#›).
_SLIDE_NUMBER_PLACEHOLDER = "\u2039#\u203a"

# A .pptx is a ZIP archive whose central directory lists "ppt/presentation.xml".
# Sniffing these bytes lets us detect the real format when the mimetype is
# missing or wrong (e.g. a binary .ppt mislabelled as pptx, or a blob served
# as application/zip). The ZIP local-file header starts with PK\x03\x04.
_ZIP_MAGIC = b"PK\x03\x04"
_PPTX_MARKER = b"ppt/presentation.xml"

# Hyperlink targets with one of these schemes render as markdown links. Relative
# targets (e.g. internal slide jumps stored as relative URIs) would produce
# broken links, so the run text is kept bare for those.
_ABSOLUTE_URL_SCHEMES = ("http://", "https://", "mailto:")

# Default placeholder texts emitted by presentation templates.
_DEFAULT_PLACEHOLDER_TEXTS: frozenset[str] = frozenset(
    {
        "PRESENTATION TEMPLATE",
        "Title",
        "Body copy (paragraph)",
        "Title card",
        "INSERT TEXT HERE",
        "Insert Text Here",
    }
)


class PptxXmlDocumentMetadata(DocumentFileMetadata):
    extractor_type: ExtractorType = "pptx_xml"
    total_pages: int


class PptxXmlDocument(Document):
    metadata: PptxXmlDocumentMetadata
    chunks: list[PagedDocumentChunk]


class _ImageAnnotationChunkMetadata(PagedDocumentChunkMetadata):
    image_ref_id: str
    image_base64: str | None = None


class _SlideContent:
    """Text, tables, and image references collected from a single slide."""

    __slots__ = ("slide_number", "title", "body_lines", "images", "tables")

    def __init__(self, slide_number: int) -> None:
        self.slide_number = slide_number
        self.title: str | None = None
        self.body_lines: list[str] = []
        self.images: list[tuple[str, str | None]] = []
        # Each image is (image_id, base64_bytes or None)
        self.tables: list[str] = []


class PptxXmlExtractor(DocumentExtractor):
    """Extracts text and images from ``.pptx`` files by parsing the OOXML directly.

    Produces one :class:`PagedDocumentChunk` per slide with markdown-formatted content
    (``#`` heading for the title, body text below). Images are referenced as
    ``![image-id](image-id)`` in the chunk content.

    Args:
        include_image_annotation: When ``True``, emit a separate
            :class:`ChunkType.IMAGE_ANNOTATION` chunk for each detected image. The
            annotation chunk's ``content`` is the image filename (no text description
            is available without a vision model). When ``False``, only the markdown
            reference appears in the content chunk.
        include_image_base64: When ``True`` (requires ``include_image_annotation``),
            store the base64-encoded image bytes in the annotation chunk's metadata
            (``image_base64`` field), not in the content. The embedding never sees
            the raw image data.
        min_body_chars: Minimum non-placeholder body characters for a slide to be
            included. Slides below this threshold are silently dropped. Set to ``0``
            to keep all slides. Defaults to ``0``.
        placeholder_texts: Set of strings treated as template placeholder text and
            excluded from the body character count. Defaults to a built-in list of
            common template phrases.

    Recommended splitter: :class:`~mistralai.search.toolkit.ingestion.text_splitters.markdown.MarkdownTextSplitter`.
    The output is markdown with ``#`` headings marking each slide's title, so the
    splitter can group slides up to ``chunk_size`` while preserving the title/body
    structure. This keeps the number of embeddings low (multiple small slides per
    chunk) without losing the heading hierarchy that a page-based splitter would
    flatten. A token or character splitter would break slides mid-sentence; the
    markdown splitter splits on heading boundaries instead.
    """

    def __init__(
        self,
        *,
        include_image_annotation: bool = False,
        include_image_base64: bool = False,
        min_body_chars: int = 0,
        placeholder_texts: frozenset[str] | None = None,
    ) -> None:
        super().__init__()
        if include_image_base64 and not include_image_annotation:
            raise ValueError("include_image_base64 requires include_image_annotation to be True")
        self._include_image_annotation = include_image_annotation
        self._include_image_base64 = include_image_base64
        self._min_body_chars = min_body_chars
        self._placeholder_texts = placeholder_texts if placeholder_texts is not None else _DEFAULT_PLACEHOLDER_TEXTS

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> PptxXmlDocument:
        raw = file.raw
        if not raw:
            raise UnsupportedContentError(f"PptxXmlExtractor requires file.raw to be populated for '{file.name}'")

        mimetype: str | None = file.metadata.get(MIMETYPE_METADATA_KEY)
        extension = Path(file.name).suffix.lower().lstrip(".")
        if mimetype != PPTX_MIMETYPE and extension != "pptx" and not _looks_like_pptx(raw):
            raise UnsupportedContentError(
                f"PptxXmlExtractor only handles .pptx files, got '.{extension}'"
                + (f" ({mimetype})" if mimetype else "")
                + f" for '{file.name}'"
            )

        source_id = file.source_id
        try:
            slides = _parse_pptx(
                raw,
                self._placeholder_texts,
                self._min_body_chars,
                load_image_bytes=self._include_image_base64,
            )
        except (zipfile.BadZipFile, KeyError, ET.ParseError, DefusedXmlException) as exc:
            raise UnparseableDocumentError(f"Failed to parse .pptx file '{file.name}': {exc}") from exc

        chunks: list[PagedDocumentChunk] = []
        text_parts: list[str] = []
        offset = 0

        for slide in slides:
            # Sanitize per slide, before offsets are computed: sanitize_text is
            # length-preserving (1:1 U+FFFD replacement), so the offset invariant
            # document.content[start:end] == chunk.content holds, and the chunk
            # content that gets indexed never carries a Vespa-illegal code point.
            content = sanitize_text(_format_slide_markdown(slide))
            if not content:
                continue

            start_offset = offset
            end_offset = offset + len(content)
            text_parts.append(content)
            chunks.append(
                PagedDocumentChunk(
                    source_id=source_id,
                    locator=compute_page_locator(slide.slide_number, start_offset, end_offset),
                    start_offset=start_offset,
                    end_offset=end_offset,
                    parent_ref=compute_id(source_id),
                    content=content,
                    metadata=PagedDocumentChunkMetadata(page_number=slide.slide_number),
                )
            )
            offset = end_offset

            if self._include_image_annotation:
                for image_id, image_b64 in slide.images:
                    image_markdown = f"![{image_id}]({image_id})"
                    # The image markdown is already part of the slide's text content
                    # (added by _format_slide_markdown). Point the annotation chunk
                    # at its position within the slide content, not after it.
                    img_pos = content.find(image_markdown)
                    ann_start = start_offset + img_pos if img_pos >= 0 else start_offset
                    ann_end = ann_start + len(image_markdown)
                    chunks.append(
                        PagedDocumentChunk(
                            source_id=source_id,
                            locator=compute_page_locator(
                                slide.slide_number, ann_start, ann_end, ChunkType.IMAGE_ANNOTATION
                            ),
                            start_offset=ann_start,
                            end_offset=ann_end,
                            parent_ref=compute_id(source_id),
                            chunk_type=ChunkType.IMAGE_ANNOTATION,
                            content=image_markdown,
                            metadata=_ImageAnnotationChunkMetadata(
                                page_number=slide.slide_number,
                                image_ref_id=image_id,
                                image_base64=image_b64 if self._include_image_base64 else None,
                            ),
                        )
                    )
                    # Do not advance offset — the image markdown is already
                    # counted in the slide's text chunk.

            offset = next_page_start(offset)

        content = join_pages(text_parts)
        # total_pages is the real slide count, not the filtered chunk count:
        # slides dropped by min_body_chars still exist as pages, and dividing
        # text characters by them is what makes a mostly-empty deck route to OCR.
        total_pages = _count_slides(raw)

        return PptxXmlDocument(
            source_id=source_id,
            content=content,
            chunks=chunks,
            metadata=PptxXmlDocumentMetadata(
                filename=file.name,
                filepath=file.path,
                total_pages=total_pages,
            ),
        )


def _looks_like_pptx(raw: bytes) -> bool:
    """Whether *raw* starts like a ZIP archive that contains ``ppt/presentation.xml``.

    Used when neither the mimetype nor the extension identifies the file: a
    .pptx is always a ZIP, and its central directory always lists the marker
    entry, so both signatures together are conclusive. A legacy binary .ppt
    fails both checks.
    """
    return raw.startswith(_ZIP_MAGIC) and _PPTX_MARKER in raw


def _parse_pptx(
    raw: bytes,
    placeholder_texts: frozenset[str],
    min_body_chars: int,
    *,
    load_image_bytes: bool = False,
) -> list[_SlideContent]:
    """Parse a .pptx ZIP and return a list of slide contents in presentation order."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        # 1. Resolve slide order from presentation.xml + rels
        pres_xml = ET.fromstring(z.read("ppt/presentation.xml"))
        rels_xml = ET.fromstring(z.read("ppt/_rels/presentation.xml.rels"))

        rid_to_target: dict[str, str] = {}
        for rel in rels_xml:
            rel_type = rel.get("Type") or ""
            if "slide" in rel_type and "slideMaster" not in rel_type:
                rid = rel.get("Id")
                target = rel.get("Target")
                if rid and target:
                    rid_to_target[rid] = target

        slide_rids: list[str] = []
        sld_id_lst = pres_xml.find(f"{{{_NS_P}}}sldIdLst")
        if sld_id_lst is not None:
            for sld_id in sld_id_lst:
                rid = sld_id.get(f"{{{_NS_R}}}id")
                if rid:
                    slide_rids.append(rid)

        ordered_paths = [rid_to_target[rid] for rid in slide_rids if rid in rid_to_target]

        # 2. Parse each slide
        slides: list[_SlideContent] = []
        for idx, slide_path in enumerate(ordered_paths, 1):
            # Rels targets are relative to the source part (ppt/presentation.xml),
            # so they resolve against "ppt/". Targets are URIs: unquote decodes
            # percent-escapes, normpath collapses any ".." segments.
            full_path = posixpath.normpath(posixpath.join("ppt", unquote(slide_path)))
            slide_xml = ET.fromstring(z.read(full_path))
            # The rels part for ppt/slides/slideN.xml is ppt/slides/_rels/slideN.xml.rels.
            rels_full_path = posixpath.join(
                posixpath.dirname(full_path), "_rels", posixpath.basename(full_path) + ".rels"
            )

            # Build rId -> image target map and rId -> hyperlink target map for this slide
            rid_to_image: dict[str, str] = {}
            rid_to_hyperlink: dict[str, str] = {}
            try:
                slide_rels = ET.fromstring(z.read(rels_full_path))
                for rel in slide_rels:
                    rel_type = rel.get("Type") or ""
                    rid = rel.get("Id")
                    target = rel.get("Target")
                    if not (rid and target):
                        continue
                    if "image" in rel_type:
                        rid_to_image[rid] = target
                    elif "hyperlink" in rel_type:
                        rid_to_hyperlink[rid] = target
            except KeyError:
                pass

            slide_content = _parse_slide(
                slide_xml, z, rid_to_image, rid_to_hyperlink, idx, load_image_bytes=load_image_bytes
            )
            if _is_placeholder_slide(slide_content, placeholder_texts, min_body_chars):
                continue
            slides.append(slide_content)

    return slides


def _is_title_shape(sp: Element) -> bool:
    """Whether *sp* is a title placeholder (``p:ph type="title"`` or ``"ctrTitle"``)."""
    ph = sp.find(f"{{{_NS_P}}}nvSpPr/{{{_NS_P}}}nvPr/{{{_NS_P}}}ph")
    if ph is None:
        return False
    return ph.get("type") in ("title", "ctrTitle")


def _parse_slide(
    slide_xml: Element,
    z: zipfile.ZipFile,
    rid_to_image: dict[str, str],
    rid_to_hyperlink: dict[str, str],
    slide_number: int,
    *,
    load_image_bytes: bool = False,
) -> _SlideContent:
    """Extract text (grouped by shape), image references, and hyperlinks from a single slide."""
    content = _SlideContent(slide_number)

    shape_entries: list[tuple[str, bool]] = []  # (text, is_title_placeholder)
    for sp in slide_xml.iter(f"{{{_NS_P}}}sp"):
        runs: list[str] = []
        for r in sp.iter(f"{{{_NS_A}}}r"):
            # Collect text from a:t children
            text = "".join(t.text for t in r.iter(f"{{{_NS_A}}}t") if t.text)
            if not text:
                continue
            # Check if this run has a hyperlink (hlinkClick inside rPr)
            rPr = r.find(f"{{{_NS_A}}}rPr")
            if rPr is not None:
                hlink = rPr.find(f"{{{_NS_A}}}hlinkClick")
                if hlink is not None:
                    rid = hlink.get(f"{{{_NS_R}}}id")
                    target_url = rid_to_hyperlink.get(rid) if rid else None
                    # Only absolute URLs render as markdown links; a relative
                    # target would produce a broken link, so keep the bare text.
                    if target_url and target_url.startswith(_ABSOLUTE_URL_SCHEMES):
                        text = f"[{text}]({target_url})"
            runs.append(text)
        # Fallback: also catch a:t not inside a:r (rare but valid)
        if not runs:
            simple: list[str] = []
            for t in sp.iter(f"{{{_NS_A}}}t"):
                if t.text:
                    simple.append(t.text)
            if simple:
                runs = simple
        if runs:
            shape_entries.append((" ".join(runs), _is_title_shape(sp)))

    # Filter slide-number placeholders
    real_entries = [
        (text, is_title)
        for text, is_title in shape_entries
        if text.strip() and text.strip() != _SLIDE_NUMBER_PLACEHOLDER
    ]

    if real_entries:
        # Prefer an explicit title placeholder; fall back to the first text shape.
        title_idx = next((i for i, (_, is_title) in enumerate(real_entries) if is_title), 0)
        content.title = real_entries[title_idx][0]
        content.body_lines = [text for i, (text, _) in enumerate(real_entries) if i != title_idx]

    # Extract tables from graphicFrame elements (a:tbl inside p:graphicFrame)
    for tbl in slide_xml.iter(f"{{{_NS_A}}}tbl"):
        table_md = _parse_table(tbl)
        if table_md:
            content.tables.append(table_md)

    # Extract image references
    image_counter = 0
    for blip in slide_xml.iter(f"{{{_NS_A}}}blip"):
        embed = blip.get(f"{{{_NS_R}}}embed")
        if not embed:
            continue
        target = rid_to_image.get(embed)
        if not target:
            continue
        image_id = f"slide-{slide_number}-image-{image_counter}"
        image_counter += 1

        image_b64: str | None = None
        if load_image_bytes:
            try:
                # Slide rels targets resolve against the slide part's directory
                # (ppt/slides/). Targets are URIs: unquote decodes percent-escapes
                # (Google Slides / LibreOffice encode spaces in image names).
                image_path = posixpath.normpath(posixpath.join("ppt/slides", unquote(target)))
                image_bytes = z.read(image_path)
                image_b64 = base64.b64encode(image_bytes).decode("utf-8")
            except KeyError:
                logger.warning("Image not found in archive", image_path=target, slide=slide_number)

        content.images.append((image_id, image_b64))

    return content


def _is_placeholder_slide(
    slide: _SlideContent,
    placeholder_texts: frozenset[str],
    min_body_chars: int,
) -> bool:
    """Whether a slide contains only template placeholder text."""
    if min_body_chars <= 0:
        return False

    # A slide with images is never a placeholder, even if its text is thin.
    if slide.images:
        return False

    body = _slide_body_text(slide, placeholder_texts)
    return len(body) < min_body_chars


def _slide_body_text(slide: _SlideContent, placeholder_texts: frozenset[str]) -> str:
    """Body text with placeholder strings removed, including table cell text."""
    parts: list[str] = []
    for line in slide.body_lines:
        stripped = line.strip()
        if stripped and stripped not in placeholder_texts:
            parts.append(stripped)
    for table_md in slide.tables:
        # Strip markdown table syntax to get raw text content
        for line in table_md.splitlines():
            clean = line.strip().strip("|")
            if clean and not clean.startswith("---"):
                parts.append(" | ".join(c.strip() for c in clean.split("|")))
    return " ".join(parts)


def _parse_table(tbl: Element) -> str:
    """Parse an ``a:tbl`` element into a markdown table string.

    Each ``a:tr`` is a row; each ``a:tc`` is a cell containing an ``a:txBody``
    with paragraphs of text. Returns an empty string if the table has no rows.
    """
    rows: list[list[str]] = []
    for tr in tbl.iter(f"{{{_NS_A}}}tr"):
        cells: list[str] = []
        for tc in tr.iter(f"{{{_NS_A}}}tc"):
            cell_parts: list[str] = []
            for t in tc.iter(f"{{{_NS_A}}}t"):
                if t.text:
                    cell_parts.append(t.text)
            cells.append(markdown_cell(" ".join(cell_parts)))
        if cells:
            rows.append(cells)

    if not rows:
        return ""

    # Pad rows to equal width
    max_cols = max(len(r) for r in rows)
    for r in rows:
        while len(r) < max_cols:
            r.append("")

    lines: list[str] = []
    # Header row
    lines.append("| " + " | ".join(rows[0]) + " |")
    lines.append("| " + " | ".join("---" for _ in range(max_cols)) + " |")
    # Body rows
    for r in rows[1:]:
        lines.append("| " + " | ".join(r) + " |")

    return "\n".join(lines)


def _format_slide_markdown(slide: _SlideContent) -> str:
    """Format a slide's content as a markdown block."""
    lines: list[str] = []
    if slide.title:
        lines.append(f"# {slide.title}")
    if slide.body_lines:
        lines.append("")
        lines.append("\n".join(slide.body_lines))
    for table_md in slide.tables:
        lines.append("")
        lines.append(table_md)
    for image_id, _ in slide.images:
        lines.append(f"\n![{image_id}]({image_id})")
    return "\n".join(lines).strip()


def _count_slides(raw: bytes) -> int:
    """Count total slides in the archive without filtering."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        count = sum(1 for name in z.namelist() if name.startswith("ppt/slides/slide") and name.endswith(".xml"))
    return count


__all__ = [
    "PptxXmlExtractor",
    "PptxXmlDocument",
    "PptxXmlDocumentMetadata",
]
