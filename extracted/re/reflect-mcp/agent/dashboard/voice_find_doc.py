# @scry.entry
# id: code.voice-find-document~14efecbf
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer",
#        "topic:scry", "scry", "topic:page-actions", "page-actions",
#        "topic:file-explorer", "file-explorer", "find_document",
#        "voice-page-actions", "scope:dashboard", "dashboard"]
# summary: >
#   The Overseer's find_document tool (U21 of the page action language
#   build, originator 2026-12-22): it takes the words of "open the
#   document about <words>" and returns up to five candidate documents
#   from scry's index, each with scry ID, kind, a short title, and the
#   path the Files page opens. Search is plain SQLite full text on
#   scry__doc_fts (summary, rationale, applies, path, ID) and on the
#   seeded questions, no model: words that all match come first, then
#   documents that match any word, ranked by bm25. Only documents with
#   a file the Files page will serve are returned (the same check as the
#   explorer, so secrets never appear). The Overseer then opens one with
#   page_do verb open and the path as the words; the Files page takes
#   every document, from any page in view. Offered under weblab
#   voice-page-actions T1. Also: find document by meaning, open the
#   document about, scry full text candidates, far path open, bm25,
#   seeded questions search, document search voice, find_document.
# rationale: >
#   Nobody says a scry ID aloud, and the Overseer's scry_sql and query
#   tools are behind another weblab and write SQL or call a model. This
#   gives the page-actions weblab a fast search of its own whose result
#   is exactly what the Files page opens.
# applies: >
#   changing find_document, debugging "open the document about X"
#   finding the wrong file, adding a field to a candidate, changing
#   which documents voice may open
# seeded_questions:
#   - "How does voice open the document about some words?"
#   - "What does the find_document tool return?"
#   - "find_document weblab voice-page-actions"
#   - "Why does find_document return no candidates?"
# depends_on:
#   - "audit.dashboard-page-actions~458016a0"
# @scry.entry.end
"""The Overseer's find_document tool, offered with weblab voice-page-actions T1."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Optional

MAX_CANDIDATES = 5
TITLE_CHARS = 110
SCAN_ROWS = 40

TOOL: dict = {
    "name": "find_document",
    "description": (
        "Find documents in reflect's index (designs, specs, reports, "
        "audits, lessons, code) by the words the originator used for "
        "what it is about, e.g. \"page actions audit\". Use it only when "
        "your instructions have the Page-actions rule, for \"open the "
        "document about <words>\". Returns {status: ok, candidates: "
        "[{scry_id, kind, title, path}]} with up to five, best first, "
        "or {status: none}. To open one, call page_do with verb open "
        "and its path as rest."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "words": {
                "type": "string",
                "description": (
                    "The words that say what the document is about, "
                    "without \"open the document about\"."
                ),
            }
        },
        "required": ["words"],
    },
    "runs_on": "server",
}

_STOP = frozenset(
    "a an the of for to in on at and or about with from by is are was this that it its "
    "open show find go me my please document documents doc docs file files "
    "called named titled one".split())
_WORD = re.compile(r"[a-z0-9]+")


def terms(words: str) -> list[str]:
    """The search words of a phrase: lower case, stop words and one-letter
    words dropped, a plural s trimmed, at most eight, in order, once each."""
    out: list[str] = []
    for w in _WORD.findall(str(words or "").lower()):
        if w in _STOP or len(w) < 2:
            continue
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if w not in out:
            out.append(w)
    return out[:8]


KINDS = frozenset("design spec report audit lesson pattern research code milestone".split())


def split_kind(ts: list[str]) -> tuple[list[str], Optional[str]]:
    """A word that names a kind of document ("the spec for the land
    queue") prefers that kind; it is not a word the document must hold.
    When it is the only word it stays a search word."""
    kinds = [t for t in ts if t in KINDS]
    rest = [t for t in ts if t not in KINDS]
    return (rest, kinds[0]) if kinds and rest else (ts, None)


def _match(ts: list[str], op: str) -> str:
    """An FTS5 query: each word as itself or its plural, joined by op."""
    return f" {op} ".join(f'("{t}" OR "{t}s")' for t in ts)


def _title(summary: str) -> str:
    s = re.split(r"\s+Also:\s", str(summary or "").strip(), maxsplit=1)[0]
    s = re.split(r"(?<=[.!?])\s", s, maxsplit=1)[0].strip()
    return s if len(s) <= TITLE_CHARS else s[:TITLE_CHARS - 3].rstrip() + "..."


def _rows(conn: sqlite3.Connection, ts: list[str], op: str, kind: Optional[str]) -> list[tuple]:
    m = _match(ts, op)
    docs = conn.execute(
        "SELECT d.id, d.kind, d.summary, d.current_path FROM scry__doc_fts f "
        "JOIN scry__doc d ON d.id = f.id WHERE scry__doc_fts MATCH ? "
        "AND d.missing_since IS NULL AND d.current_path IS NOT NULL "
        "AND d.status NOT IN ('superseded', 'deprecated') "
        "ORDER BY d.kind = ? DESC, bm25(scry__doc_fts, 2, 3, 1, 2, 2) - d.weight LIMIT ?",
        (m, kind or "", SCAN_ROWS)).fetchall()
    asked = conn.execute(
        "SELECT d.id, d.kind, d.summary, d.current_path FROM "
        "scry__doc_seeded_question_fts q JOIN scry__doc d ON d.id = q.doc_id "
        "WHERE scry__doc_seeded_question_fts MATCH ? "
        "AND d.missing_since IS NULL AND d.current_path IS NOT NULL "
        "AND d.status NOT IN ('superseded', 'deprecated') "
        "ORDER BY d.kind = ? DESC, bm25(scry__doc_seeded_question_fts) LIMIT ?",
        (m, kind or "", SCAN_ROWS)).fetchall()
    return docs + asked


def run(words: str, db: Path, root: Path) -> dict:
    """Answer one find_document call. Never raises."""
    ts, kind = split_kind(terms(words))
    if not ts:
        return {"status": "none", "say": "Say what the document is about."}
    if not db.exists():
        return {"error": "The scry index was not found on this box."}
    from agent.dashboard.core import fs as core_fs  # noqa: PLC0415
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=1.0,
                               check_same_thread=False)
        conn.execute("PRAGMA query_only = ON")
    except sqlite3.Error as exc:
        return {"error": f"The scry index could not be opened: {exc}"}
    found: list[dict] = []
    seen: set[str] = set()
    try:
        for op in (("AND", "OR") if len(ts) > 1 else ("AND",)):
            try:
                rows = _rows(conn, ts, op, kind)
            except sqlite3.Error as exc:
                return {"error": f"SQLite error: {exc}"}
            for sid, kind, summary, path in rows:
                if path in seen or len(found) >= MAX_CANDIDATES:
                    continue
                if core_fs.resolve(root, path) is None:  # a secret, or gone
                    continue
                seen.add(path)
                found.append({"scry_id": sid, "kind": kind,
                              "title": _title(summary), "path": path})
            if len(found) >= MAX_CANDIDATES:
                break
    finally:
        conn.close()
    if not found:
        return {"status": "none", "say": "No document in the index matches those words."}
    return {"status": "ok", "candidates": found}


def enabled(root: Path, email: Optional[str]) -> bool:
    """Whether this user gets the tool: weblab voice-page-actions is T1."""
    from agent.dashboard import voice_goto  # noqa: PLC0415
    return voice_goto.actions_mode(root, email) == "T1"
