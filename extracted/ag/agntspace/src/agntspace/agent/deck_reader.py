"""Read a .pptx back into slides, so an EXISTING deck can be shown.

Owner, 2026-09-11: *"the model is not even capable to display a presentation on
the right side in the canvas module as many other softwares do."* Measured the
same hour: six .pptx files sat in the vault and nothing in the product could
open one. The deck preview shipped the day before only covers a deck the agent
creates in that moment — the HTML is built from the slide data it already has
in memory and pushed as a frame. A file on disk had no path to the canvas at
all.

This module closes that: python-pptx reads the file, the shapes become the
same ``{title, bullets, notes}`` dicts ``create_presentation`` writes from, and
the SAME renderer builds the HTML. One renderer, so a deck the agent made and a
deck it merely opened look alike.

Deliberately tolerant: a real deck holds pictures, charts, grouped shapes and
empty layouts. Anything this cannot turn into text is skipped rather than
guessed at — a slide reported with an invented bullet would be worse than a
slide reported as having no text (Rule 16).
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

# A deck is slides, not a document; past this, whatever is being opened is not
# something a side panel can usefully show, and reading it costs real time.
MAX_SLIDES = 200
MAX_BULLETS_PER_SLIDE = 40


class DeckReadError(Exception):
    """The file could not be read as a presentation. Carries a reason the user
    can act on (Rule 26) — never a bare exception string."""

    def __init__(self, reason: str, detail: str = "") -> None:
        self.reason = reason
        self.detail = detail
        super().__init__(detail or reason)


def _shape_lines(shape: Any) -> list[str]:
    """Non-empty text lines in a shape, in reading order. Tables included,
    because a table on a slide is content the viewer needs to see."""
    lines: list[str] = []
    try:
        if getattr(shape, "has_table", False):
            for row in shape.table.rows:
                cells = [str(c.text or "").strip() for c in row.cells]
                joined = " | ".join(c for c in cells if c)
                if joined:
                    lines.append(joined)
            return lines
    except Exception:
        log.debug("deck reader: table unreadable; skipped", exc_info=True)

    try:
        if not getattr(shape, "has_text_frame", False):
            return lines
        for para in shape.text_frame.paragraphs:
            text = "".join(getattr(run, "text", "") or "" for run in para.runs).strip()
            if not text:
                text = str(getattr(para, "text", "") or "").strip()
            if text:
                lines.append(text)
    except Exception:
        log.debug("deck reader: text frame unreadable; skipped", exc_info=True)
    return lines


def _slide_notes(slide: Any) -> str:
    try:
        if not getattr(slide, "has_notes_slide", False):
            return ""
        return str(slide.notes_slide.notes_text_frame.text or "").strip()
    except Exception:
        return ""


def read_deck(path: Path, *, limited: bool = True) -> dict[str, Any]:
    """``{title, subtitle, slides:[{title, bullets, notes}]}`` from a .pptx.

    Set ``limited=False`` for durable summaries, which must not inherit the
    preview's slide/text limits. Includes the complete title slide in that mode.
    Raises :class:`DeckReadError` with a reason the caller can render, rather
    than letting a zip/parse error reach the UI as a 500.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise DeckReadError("not_found", f"No file at {file_path.name}.")
    if file_path.suffix.lower() != ".pptx":
        raise DeckReadError(
            "unsupported_type",
            f"{file_path.suffix or 'That file'} cannot be opened as slides; only .pptx can "
            "(the legacy binary .ppt format is not readable — re-save it as .pptx).",
        )
    try:
        from pptx import Presentation  # type: ignore[import-untyped]
    except ImportError as exc:  # pragma: no cover - the extra is installed in this app
        raise DeckReadError(
            "reader_missing",
            "The PowerPoint reader (python-pptx) is not installed in this environment.",
        ) from exc

    try:
        prs = Presentation(str(file_path))
        raw_slides = list(prs.slides)
    except Exception as exc:
        raise DeckReadError(
            "unreadable",
            f"The file could not be opened as a presentation ({type(exc).__name__}). "
            "It may be corrupt, or not really a .pptx.",
        ) from exc

    slides: list[dict[str, Any]] = []
    for slide in (raw_slides[:MAX_SLIDES] if limited else raw_slides):
        # The layout's own title placeholder is the heading when there is one;
        # otherwise the first text shape stands in, which is what a reader's
        # eye does too.
        heading = ""
        title_id = None
        try:
            title_shape = slide.shapes.title
            if title_shape is not None:
                heading = str(title_shape.text or "").strip()
                # By shape_id, NOT identity: python-pptx builds a fresh wrapper
                # on every `.title` access, so `shape is slide.shapes.title` is
                # False even for the title itself — which put every slide's
                # heading back into its own bullets (measured on a real
                # 14-slide deck, 2026-09-11).
                title_id = getattr(title_shape, "shape_id", None)
        except Exception:
            heading = ""

        body: list[str] = []
        for shape in slide.shapes:
            if title_id is not None and getattr(shape, "shape_id", None) == title_id:
                continue
            body.extend(_shape_lines(shape))
        # Belt and braces for a deck that repeats its heading in a text box:
        # the reader must not show the same line twice in a row.
        if heading and body and body[0].strip() == heading.strip():
            body.pop(0)

        if not heading and body:
            heading = body.pop(0)

        slides.append({
            "title": heading,
            "bullets": body[:MAX_BULLETS_PER_SLIDE] if limited else body,
            "notes": _slide_notes(slide),
        })

    title = ""
    subtitle = ""
    title_slide = slides[0] if slides else None
    if slides:
        # The first slide is the title slide in every deck this app writes, and
        # in most decks generally. Its heading names the deck.
        title = slides[0]["title"] or file_path.stem
        first_bullets = slides[0]["bullets"]
        subtitle = first_bullets[0] if first_bullets else ""
        slides = slides[1:]
    else:
        title = file_path.stem

    result = {
        "title": title,
        "subtitle": subtitle,
        "slides": slides,
        "slide_count": len(raw_slides),
        "truncated": limited and len(raw_slides) > MAX_SLIDES,
    }
    if not limited:
        result["title_slide"] = title_slide
    return result
