"""The plain-text excerpt an article list shows under or beside a title.

Both producers of the article list (the file cache in ``api/routes/wiki.py``
and ``infra/articles_db.py``) used to cut the first 200 raw characters of the
body. On the owner's vault that put ``# Title`` (the title again),
``## Summary`` and ``[[slug|label]]`` markup into the list, because most
compiled articles open with a heading. This module is the one place the excerpt
is made, so the two producers cannot disagree.

Deterministic markdown-to-text formatting only (Rule 12 allows it): skip
paragraphs that are only headings, rules, images or table rows, take the first
prose paragraph, and reduce inline markup to its visible text.
"""

from __future__ import annotations

import re

EXCERPT_LIMIT = 200

_WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_EMPHASIS = re.compile(r"(\*\*|__|\*|_|`)(?=\S)(.+?)(?<=\S)\1")
_LEADING_MARK = re.compile(r"^\s*(?:#{1,6}\s+|>\s?|[-*+]\s+|\d+[.)]\s+)")
_RULE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
_SPACE = re.compile(r"\s+")


def _inline_text(text: str) -> str:
    text = _IMAGE.sub("", text)
    text = _WIKILINK.sub(lambda m: (m.group(2) or m.group(1)).strip(), text)
    text = _LINK.sub(r"\1", text)
    text = _EMPHASIS.sub(r"\2", text)
    return _SPACE.sub(" ", text).strip()


def _is_structure(paragraph: str) -> bool:
    """A paragraph with nothing to read: headings, rules, images, table rows."""
    lines = [ln for ln in paragraph.splitlines() if ln.strip()]
    if not lines:
        return True
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("|") or _RULE.match(stripped):
            continue
        if not _inline_text(_IMAGE.sub("", stripped)):
            continue
        return False
    return True


def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:")
    return f"{cut or text[:limit]}…"


def article_excerpt(body: str, limit: int = EXCERPT_LIMIT) -> str:
    """The first readable paragraph of an article body, as plain text.

    Falls back to the first heading's text when the body has no prose at all,
    so a stub still shows something, and to "" for an empty body.
    """
    text = (body or "").strip()
    if not text:
        return ""
    paragraphs = re.split(r"\n\s*\n", text)
    for paragraph in paragraphs:
        if _is_structure(paragraph):
            continue
        lines = [_LEADING_MARK.sub("", ln) for ln in paragraph.splitlines() if ln.strip()]
        plain = _inline_text(" ".join(lines))
        if plain:
            return _clip(plain, limit)
    for line in text.splitlines():
        if line.strip().startswith("#"):
            plain = _inline_text(_LEADING_MARK.sub("", line))
            if plain:
                return _clip(plain, limit)
    return ""
