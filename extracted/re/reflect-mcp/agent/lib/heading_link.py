# @scry.entry
# id: code.heading-link~972d38d4
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:lib", "lib", "topic:links", "links", "topic:headings", "headings",
#        "topic:question-registry", "question-registry"]
# summary: >
#   Dashboard links to one section of a document: /scry/<id>#<slug>, the slug
#   made as the file page's outlineOf (dashboard-ui/src/lib/outline.ts) makes
#   heading ids. Used by `reflect link <id> --section "..."` and by the
#   warning question mint gives when a context links a whole document but
#   names a section of it. Also: heading anchor, slugify, anchored link,
#   section link, #heading, reflect link, anchor_hint.
# rationale: >
#   A question's context linked a long design and named a section in words,
#   so the originator had to find the section by hand (ask cd67f747).
# applies: >
#   changing how heading ids are made (change outline.ts and slugify
#   together; tests share heading-slugs.json), linking a section of a
#   document, the mint warning about section links
# seeded_questions:
#   - "How do I link one section of a design?"
#   - "What is the anchor of a heading on the dashboard?"
#   - "reflect link --section"
# @scry.entry.end
"""Anchored dashboard links to a section of a marked document."""
from __future__ import annotations

import re
import sqlite3
import unicodedata
from pathlib import Path
from typing import NamedTuple, Optional
from urllib.parse import quote


class Heading(NamedTuple):
    level: int
    text: str
    anchor: str


def slugify(text: str) -> str:
    """outline.ts slugify: lower-case words joined by hyphens."""
    s = unicodedata.normalize("NFKD", text.lower())
    s = re.sub("[\u0300-\u036f]", "", s)
    s = "".join(c for c in s if c.isspace() or c in "_-" or unicodedata.category(c)[0] in "LN")
    s = re.sub(r"-+", "-", re.sub(r"[\s_]+", "-", s.strip()))
    return s or "section"


_FRONT = re.compile(r"\A\s*---[ \t]*\n.*?\n---[ \t]*(?:\n|\Z)", re.S)
_COMMENT = re.compile(r"<!--.*?-->", re.S)


def headings(markdown: str) -> list[Heading]:
    """Every heading of a Markdown document with its anchor, in order. A repeated
    slug takes -1, -2 and so on; the scry marker and frontmatter are not read."""
    from markdown_it import MarkdownIt  # noqa: PLC0415
    body = _FRONT.sub("", _COMMENT.sub("", markdown).lstrip())
    md = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
    tokens = md.parse(body)
    out: list[Heading] = []
    used: set[str] = set()
    for i, tok in enumerate(tokens):
        if tok.type != "heading_open":
            continue
        parts = []
        for child in tokens[i + 1].children or []:
            if child.type in ("text", "code_inline"):
                parts.append(child.content)
            elif child.type in ("softbreak", "hardbreak"):
                parts.append(" ")
        text = " ".join("".join(parts).split())
        if not text:
            continue
        base = anchor = slugify(text)
        n = 1
        while anchor in used:
            anchor, n = f"{base}-{n}", n + 1
        used.add(anchor)
        out.append(Heading(int(tok.tag[1]), text, anchor))
    return out


def find(found: list[Heading], section: str) -> Optional[Heading]:
    """The heading ``section`` names: its whole text, else the start of it, else
    its anchor; case and quotes aside. None when nothing matches."""
    want = " ".join(section.strip().strip("\"'“”‘’#").lower().split())
    if not want:
        return None
    for test in (lambda h: h.text.lower() == want, lambda h: h.text.lower().startswith(want),
                 lambda h: h.anchor == want):
        hit = next((h for h in found if test(h)), None)
        if hit:
            return hit
    return None


def doc_path(scry_id: str, root: Path) -> Optional[Path]:
    """The file the scry index holds for ``scry_id``; None when it holds none."""
    db = root / ".scry" / "data" / "project.db"
    if not db.is_file():
        return None
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            row = conn.execute("SELECT current_path FROM scry__doc WHERE id = ?", (scry_id,)).fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        return None
    if not row or not row[0]:
        return None
    path = Path(row[0])
    path = path if path.is_absolute() else root / path
    return path if path.is_file() else None


def url(scry_id: str, anchor: str, root: Optional[Path] = None) -> str:
    from agent.lib.dashboard_url import dashboard_url  # noqa: PLC0415
    return f"{dashboard_url(root)}/scry/{scry_id}#{quote(anchor)}"


# A /scry/<id> link with no anchor after it.
_BARE_LINK = re.compile(r"/scry/([a-z][\w.-]*~[0-9a-f]{6,12})(?![\w#~-]|\.\w|/)")
_QUOTED = re.compile(r"[\"“]([^\"“”\n]{3,200})[\"”]")


def anchor_hints(context: str, root: Path) -> list[str]:
    """A line for each link in ``context`` to a whole document whose section
    the context also names: a quoted heading, or a heading's text beside the
    word "section". Empty when there is nothing to suggest."""
    ids = list(dict.fromkeys(_BARE_LINK.findall(context or "")))
    if not ids:
        return []
    quoted = _QUOTED.findall(context)
    named = bool(re.search(r"\bsections?\b|§", context, re.I))
    plain = " ".join(re.sub(r"https?://\S+", " ", context).lower().split())
    hints = []
    for scry_id in ids:
        path = doc_path(scry_id, root)
        if path is None:
            continue
        found = [h for h in headings(path.read_text(errors="replace")) if h.level > 1]
        hit = next((h for q in quoted for h in [find(found, q)] if h and len(q) >= 5), None)
        if hit is None and named:
            # The heading's text, less a trailing "(...)" note.
            hit = next((h for h in found
                        if len(base := h.text.split(" (")[0].lower()) >= 8 and base in plain), None)
        if hit:
            hints.append(f"The context names the section \"{hit.text}\" but links the whole "
                         f"document. Link the section: {url(scry_id, hit.anchor, root)}")
    return hints
